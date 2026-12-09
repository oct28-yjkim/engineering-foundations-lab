#!/usr/bin/env python3
"""Okta 코스 LAB 도구 — 브라우저 대신 로그인하고, 토큰·SAML 응답을 풀어 보고, 검증합니다.

로컬 IdP(Keycloak, realm efl)를 Okta 대신 씁니다. 표준 라이브러리 + cryptography(서명 검증),
SAML 서명 검증만 signxml을 씁니다(labs/requirements.txt, lab_up이 venv에 설치).

  idp.py authorize --client web-app --user alice --out flow.json   # OIDC 인가 코드 + PKCE
  idp.py jwt TOKEN                                                  # 헤더·클레임 보기
  idp.py tamper TOKEN preferred_username=admin                      # 서명은 두고 클레임만 바꿈
  idp.py verify TOKEN --aud reports-api --scope reports:read        # 서명·iss·aud·exp·scope 검사
  idp.py saml --user alice --out resp.xml                           # SP 시작 SAML 로그인
  idp.py saml-verify resp.xml                                       # 서명·대상·시간 검사
  idp.py totp SECRET                                                # 지금 시각의 TOTP 6자리
"""
import argparse
import base64
import hashlib
import hmac
import html
import http.cookiejar
import json
import os
import re
import secrets
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

BASE = os.environ.get("OKTA_LAB_IDP", "http://127.0.0.1:18080/realms/efl")
CLIENTS = {
    # client_id: (redirect_uri, client_secret)
    "web-app": ("http://127.0.0.1:18090/callback", "web-app-secret"),
    "admin-console": ("http://127.0.0.1:18091/callback", None),
}
PASSWORD = os.environ.get("OKTA_LAB_PASSWORD", "Passw0rd!")
OTP_SECRETS = {"carol": "efl-okta-lab-totp-secret"}
SAML_SP = "http://127.0.0.1:18092/saml/metadata"
SAML_ACS = "http://127.0.0.1:18092/saml/acs"


# ---------------------------------------------------------------- HTTP 도우미
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LabCookiePolicy(http.cookiejar.DefaultCookiePolicy):
    """Keycloak은 http에서도 Secure 쿠키를 줌. 로컬 LAB(127.0.0.1)에서는 브라우저처럼 보냅니다."""
    def return_ok_secure(self, cookie, request):
        return True


def opener(jar_path):
    policy = LabCookiePolicy()
    jar = (http.cookiejar.MozillaCookieJar(jar_path, policy=policy) if jar_path
           else http.cookiejar.CookieJar(policy=policy))
    if jar_path and os.path.exists(jar_path):
        jar.load(ignore_discard=True, ignore_expires=True)
    op = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar), NoRedirect)
    return op, jar


def fetch(op, url, data=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body)
    try:
        r = op.open(req, timeout=15)
        return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")


def save_jar(jar, jar_path):
    if jar_path:
        jar.save(ignore_discard=True, ignore_expires=True)


def form_action(page, form_id):
    m = re.search(r'<form[^>]*id="%s"[^>]*action="([^"]+)"' % re.escape(form_id), page, re.S)
    if not m:
        m = re.search(r'<form[^>]*action="([^"]+)"[^>]*id="%s"' % re.escape(form_id), page, re.S)
    return html.unescape(m.group(1)) if m else None


def page_error(page):
    for pat in (r'kc-feedback-text[^"]*">\s*([^<]+?)\s*<', r'id="input-error[^"]*"[^>]*>\s*([^<]+)<',
                r'id="kc-error-message">\s*<p[^>]*>([^<]+)<', r'<p class="instruction">([^<]+)<'):
        m = re.search(pat, page)
        if m:
            return html.unescape(m.group(1)).strip()
    return None


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def totp(secret, at=None, step=30, digits=6):
    counter = int((at if at is not None else time.time()) // step)
    mac = hmac.new(secret.encode(), struct.pack(">Q", counter), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    code = (struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


def short(url):
    """출력용: 호스트를 떼고 긴 값은 줄임."""
    p = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qsl(p.query)
    keep = []
    for k, v in q:
        if k in ("code", "session_state", "state", "session_code", "tab_id", "execution", "SAMLRequest", "SAMLResponse"):
            v = "<%s>" % k.upper()
        keep.append("%s=%s" % (k, v))
    return p.path + ("?" + "&".join(keep) if keep else "")


# ---------------------------------------------------------------- 로그인 단계 공통
def drive_login(op, url, user, password, otp_secret, log, otp=None):
    """IdP 화면을 따라가다 IdP 밖(리디렉션 URI 또는 SAML 자동 POST 폼)으로 나가면 반환."""
    status, headers, page = fetch(op, url)
    for _ in range(8):
        if status in (302, 303):
            loc = headers.get("Location")
            if not loc.startswith(BASE.split("/realms/")[0]):
                log("302 → %s" % short(loc))
                return {"redirect": loc}
            status, headers, page = fetch(op, loc)
            continue
        if status != 200:
            log("HTTP %s %s" % (status, page_error(page) or ""))
            return {"error": "HTTP %s" % status, "page": page}
        if 'name="SAMLResponse"' in page:
            log("200 SAML 자동 POST 폼 (SAMLResponse → ACS)")
            return {"saml_page": page}
        action = form_action(page, "kc-form-login")
        if action:
            err = page_error(page)
            if err and user is None:
                log("로그인 폼: %s" % err)
                return {"error": err}
            if user is None:
                log("로그인 폼 표시 (세션 없음)")
                return {"error": "login required"}
            log("로그인 폼 → %s 비밀번호 제출" % user)
            status, headers, page = fetch(op, action, {"username": user, "password": password, "credentialId": ""})
            if status == 200 and form_action(page, "kc-form-login"):
                err = page_error(page) or "로그인 실패"
                log("로그인 폼 다시 표시: %s" % err)
                return {"error": err}
            user = None  # 한 번만 제출
            continue
        action = form_action(page, "kc-otp-login-form")
        if action:
            err = page_error(page)
            if err and otp_secret is None and otp is None:
                log("OTP 폼: %s" % err)
                return {"error": err}
            if otp_secret is None and otp is None:
                log("OTP 폼 표시 (두 번째 요소 필요)")
                return {"error": "otp required"}
            code = otp if otp is not None else totp(otp_secret)
            log("OTP 폼 → TOTP %s 제출" % ("(지정값)" if otp is not None else "(계산값)"))
            status, headers, page = fetch(op, action, {"otp": code, "login": "Sign In"})
            if status == 200 and form_action(page, "kc-otp-login-form"):
                err = page_error(page) or "OTP 실패"
                log("OTP 폼 다시 표시: %s" % err)
                return {"error": err}
            otp_secret = None
            otp = None
            continue
        if form_action(page, "kc-passwd-update-form"):
            log("비밀번호 변경 화면 (임시 비밀번호 → 사용자가 새 비밀번호를 정해야 함)")
            return {"error": "password update required"}
        if form_action(page, "kc-totp-settings-form") or "CONFIGURE_TOTP" in page:
            log("OTP 등록 화면 (등록된 두 번째 요소가 없어 등록부터 요구)")
            return {"error": "otp enrollment required"}
        err = page_error(page)
        log("알 수 없는 화면%s" % (": " + err if err else ""))
        return {"error": err or "unknown page", "page": page}
    return {"error": "too many steps"}


# ---------------------------------------------------------------- 명령: authorize
def cmd_authorize(a):
    redirect, _secret = CLIENTS.get(a.client, (a.redirect_uri, None))
    redirect = a.redirect_uri or redirect
    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode()).digest())
    state, nonce = b64url(secrets.token_bytes(9)), b64url(secrets.token_bytes(9))
    q = {"client_id": a.client, "response_type": "code", "redirect_uri": redirect,
         "scope": a.scope, "state": state, "nonce": nonce}
    if not a.no_pkce:
        q.update(code_challenge=challenge, code_challenge_method="S256")
    if a.acr:
        q["acr_values"] = a.acr
    if a.prompt:
        q["prompt"] = a.prompt
    if a.max_age is not None:
        q["max_age"] = str(a.max_age)
    url = BASE + "/protocol/openid-connect/auth?" + urllib.parse.urlencode(q)
    op, jar = opener(a.jar)
    step = [0]

    def log(msg):
        step[0] += 1
        print("%d. %s" % (step[0], msg))

    log("GET /auth (client_id=%s, scope=%s%s%s)" % (
        a.client, a.scope, "" if a.no_pkce else ", PKCE S256", ", acr_values=" + a.acr if a.acr else ""))
    secret = OTP_SECRETS.get(a.user) if a.mfa else None
    res = drive_login(op, url, a.user, a.password, secret, log, otp=a.otp)
    save_jar(jar, a.jar)
    if "redirect" not in res:
        print("결과: 실패 (%s)" % res.get("error"))
        return 1
    loc = res["redirect"]
    qs = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(loc).query))
    if "error" in qs:
        print("결과: 오류 error=%s (%s)" % (qs["error"], qs.get("error_description", "")))
        return 1
    ok = qs.get("state") == state
    print("state 일치: %s" % ("예" if ok else "아니오"))
    if a.out:
        with open(a.out, "w") as fh:
            json.dump({"client_id": a.client, "redirect_uri": redirect, "code": qs.get("code"),
                       "code_verifier": verifier, "code_challenge": challenge,
                       "state": state, "nonce": nonce}, fh)
        print("저장: code·code_verifier·nonce → %s" % os.path.basename(a.out))
    return 0 if ok else 1


# ---------------------------------------------------------------- 명령: jwt
def decode_jwt(token):
    parts = token.split(".")
    if len(parts) != 3:
        raise SystemExit("FAIL: JWT가 아님 (점으로 나눈 조각 %d개)" % len(parts))
    return json.loads(b64url_decode(parts[0])), json.loads(b64url_decode(parts[1])), parts


def cmd_jwt(a):
    token = a.token if a.token != "-" else sys.stdin.read().strip()
    header, claims, _ = decode_jwt(token)
    show = a.claims.split(",") if a.claims else None
    print("header: " + json.dumps({k: header[k] for k in ("alg", "typ", "kid") if k in header}, ensure_ascii=False))
    if show:
        claims = {k: claims.get(k) for k in show}
    else:
        claims = dict(claims)
    if "exp" in claims and "iat" in claims and claims["exp"] and claims["iat"]:
        claims["(exp-iat)"] = "%d초" % (claims["exp"] - claims["iat"])
    for k in ("exp", "iat", "auth_time", "nbf"):
        if isinstance(claims.get(k), int):
            claims[k] = "<%s>" % k.upper()
    if isinstance(claims.get("scope"), str):
        # scope는 공백으로 나눈 집합(RFC 6749 3.3)이라 순서에 뜻이 없음 → 정렬해 보여 줌
        claims["scope"] = " ".join(sorted(claims["scope"].split()))
    for k, v in claims.items():
        print("%s: %s" % (k, json.dumps(v, ensure_ascii=False)))
    return 0


def cmd_tamper(a):
    """서명은 그대로 두고 클레임만 바꾼 토큰을 출력(위조 실습)."""
    header, claims, parts = decode_jwt(a.token)
    for kv in a.set:
        k, v = kv.split("=", 1)
        try:
            claims[k] = json.loads(v)
        except ValueError:
            claims[k] = v
    body = b64url(json.dumps(claims, separators=(",", ":")).encode())
    print(parts[0] + "." + body + "." + parts[2])
    return 0


# ---------------------------------------------------------------- 명령: verify
def get_jwks(url, cache, refresh=False):
    if cache and os.path.exists(cache) and not refresh:
        with open(cache) as fh:
            return json.load(fh), "캐시"
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=10) as r:
        jwks = json.load(r)
    if cache:
        with open(cache, "w") as fh:
            json.dump(jwks, fh)
    return jwks, "다운로드"


def rsa_verify(jwk, signing_input, sig):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.exceptions import InvalidSignature
    n = int.from_bytes(b64url_decode(jwk["n"]), "big")
    e = int.from_bytes(b64url_decode(jwk["e"]), "big")
    try:
        rsa.RSAPublicNumbers(e, n).public_key().verify(sig, signing_input, padding.PKCS1v15(), hashes.SHA256())
        return True
    except InvalidSignature:
        return False


def verify_token(token, aud=None, scope=None, iss=None, leeway=0, jwks_cache=None, refetch=True, now=None):
    """(ok, 이유, claims). 순서: 형식 → kid로 키 찾기 → 서명 → iss → exp/nbf → aud → scope."""
    try:
        header, claims, parts = decode_jwt(token)
    except SystemExit as e:
        return False, str(e).replace("FAIL: ", ""), {}
    if header.get("alg") != "RS256":
        return False, "허용하지 않는 alg=%s" % header.get("alg"), claims
    jwks_url = BASE + "/protocol/openid-connect/certs"
    jwks, src = get_jwks(jwks_url, jwks_cache)
    keys = {k.get("kid"): k for k in jwks.get("keys", []) if k.get("use", "sig") == "sig"}
    kid = header.get("kid")
    if kid not in keys:
        if not refetch:
            return False, "모르는 kid (JWKS %s에 없음, 다시 받지 않음)" % src, claims
        jwks, src = get_jwks(jwks_url, jwks_cache, refresh=True)
        keys = {k.get("kid"): k for k in jwks.get("keys", []) if k.get("use", "sig") == "sig"}
        if kid not in keys:
            return False, "모르는 kid (JWKS를 다시 받아도 없음)", claims
    signing_input = (parts[0] + "." + parts[1]).encode()
    if not rsa_verify(keys[kid], signing_input, b64url_decode(parts[2])):
        return False, "서명 불일치", claims
    want_iss = iss or BASE
    if claims.get("iss") != want_iss:
        return False, "iss 불일치 (%s)" % claims.get("iss"), claims
    t = time.time() if now is None else now
    if "exp" in claims and t > claims["exp"] + leeway:
        return False, "만료됨 (exp가 %d초 지남, 허용 오차 %d초)" % (t - claims["exp"], leeway), claims
    if "nbf" in claims and t + leeway < claims["nbf"]:
        return False, "아직 유효하지 않음 (nbf)", claims
    if aud:
        got = claims.get("aud")
        got = got if isinstance(got, list) else [got]
        if aud not in got:
            return False, "aud 불일치 (토큰 aud=%s, 기대 %s)" % (",".join(str(x) for x in got if x) or "없음", aud), claims
    if scope:
        have = set((claims.get("scope") or "").split())
        need = set(scope.split())
        if not need <= have:
            return False, "scope 부족 (필요 %s, 토큰 %s)" % (" ".join(sorted(need)), " ".join(sorted(have)) or "-"), claims
    return True, "kid=%s… JWKS %s" % (kid[:8], src), claims


def cmd_verify(a):
    token = a.token if a.token != "-" else sys.stdin.read().strip()
    now = time.time() + a.clock_skew
    ok, why, claims = verify_token(token, a.aud, a.scope, a.iss, a.leeway, a.jwks_cache, not a.no_refetch, now)
    if ok:
        print("OK: 서명·iss·exp%s%s 통과 (%s)" % (", aud" if a.aud else "", ", scope" if a.scope else "", why))
        return 0
    print("FAIL: " + why)
    return 1


# ---------------------------------------------------------------- 명령: totp
def cmd_totp(a):
    secret = OTP_SECRETS.get(a.secret, a.secret)
    print(totp(secret, time.time() + a.offset))
    return 0


# ---------------------------------------------------------------- 명령: saml
def cmd_saml(a):
    req_id = "_" + secrets.token_hex(16)
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    authn = ('<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" '
             'xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="%s" Version="2.0" IssueInstant="%s" '
             'Destination="%s/protocol/saml" AssertionConsumerServiceURL="%s" '
             'ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST">'
             '<saml:Issuer>%s</saml:Issuer></samlp:AuthnRequest>') % (req_id, now, BASE, a.acs or SAML_ACS, a.issuer or SAML_SP)
    deflated = zlib.compress(authn.encode())[2:-4]  # raw DEFLATE (Redirect 바인딩)
    q = {"SAMLRequest": base64.b64encode(deflated).decode(), "RelayState": "/wiki/home"}
    url = BASE + "/protocol/saml?" + urllib.parse.urlencode(q)
    op, jar = opener(a.jar)
    step = [0]

    def log(msg):
        step[0] += 1
        print("%d. %s" % (step[0], msg))

    log("GET /protocol/saml (AuthnRequest ID=<REQ_ID>, Issuer=%s, Redirect 바인딩)" % (a.issuer or SAML_SP))
    res = drive_login(op, url, a.user, a.password, None, log)
    save_jar(jar, a.jar)
    if "saml_page" not in res:
        print("결과: 실패 (%s)" % res.get("error"))
        return 1
    page = res["saml_page"]
    action = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', page).group(1))
    resp = html.unescape(re.search(r'name="SAMLResponse" value="([^"]+)"', page).group(1))
    relay = re.search(r'name="RelayState" value="([^"]*)"', page)
    xml = base64.b64decode(resp).decode()
    print("POST 대상(ACS): %s, RelayState=%s" % (action, html.unescape(relay.group(1)) if relay else "-"))
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(xml)
        with open(a.out + ".req", "w") as fh:
            fh.write(req_id)
        print("저장: SAMLResponse(base64 해제) → %s" % os.path.basename(a.out))
    summarize_saml(xml)
    return 0


def summarize_saml(xml):
    import xml.etree.ElementTree as ET
    ns = {"p": "urn:oasis:names:tc:SAML:2.0:protocol", "a": "urn:oasis:names:tc:SAML:2.0:assertion",
          "ds": "http://www.w3.org/2000/09/xmldsig#"}
    root = ET.fromstring(xml)
    st = root.find("p:Status/p:StatusCode", ns)
    print("Status: %s" % st.get("Value").rsplit(":", 1)[-1])
    asr = root.find("a:Assertion", ns)
    if asr is None:
        print("Assertion 없음")
        return
    print("Issuer: %s" % asr.find("a:Issuer", ns).text)
    nid = asr.find("a:Subject/a:NameID", ns)
    print("NameID: %s (Format=%s)" % (nid.text, nid.get("Format").rsplit(":", 1)[-1]))
    scd = asr.find("a:Subject/a:SubjectConfirmation/a:SubjectConfirmationData", ns)
    print("Recipient: %s, InResponseTo 있음: %s" % (scd.get("Recipient"), "예" if scd.get("InResponseTo") else "아니오"))
    cond = asr.find("a:Conditions", ns)
    from datetime import datetime
    nb = datetime.strptime(cond.get("NotBefore")[:19], "%Y-%m-%dT%H:%M:%S")
    na = datetime.strptime(cond.get("NotOnOrAfter")[:19], "%Y-%m-%dT%H:%M:%S")
    print("Audience: %s" % cond.find("a:AudienceRestriction/a:Audience", ns).text)
    print("유효 구간: NotBefore ~ NotOnOrAfter = %d초" % (na - nb).total_seconds())
    attrs = {}
    for at in asr.findall("a:AttributeStatement/a:Attribute", ns):
        attrs[at.get("Name")] = [v.text for v in at.findall("a:AttributeValue", ns)]
    for k in sorted(attrs):
        print("속성 %s = %s" % (k, ", ".join(sorted(attrs[k]))))
    print("Assertion 서명: %s, Response 서명: %s" % (
        "있음" if asr.find("ds:Signature", ns) is not None else "없음",
        "있음" if root.find("ds:Signature", ns) is not None else "없음"))


def idp_cert():
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE + "/protocol/saml/descriptor", timeout=10) as r:
        meta = r.read().decode()
    m = re.search(r"<(?:ds:|dsig:)?X509Certificate>([^<]+)</", meta)
    return "-----BEGIN CERTIFICATE-----\n%s\n-----END CERTIFICATE-----\n" % m.group(1).strip()


def cmd_saml_verify(a):
    with open(a.file) as fh:
        xml = fh.read()
    if a.tamper:
        new = re.sub(r"(<saml:AttributeValue[^>]*>)([^<]*)(</saml:AttributeValue>)", r"\1admins\3", xml, count=1)
        print("변조: 첫 AttributeValue를 'admins'로 바꿈")
        xml = new
    req_id = None
    if os.path.exists(a.file + ".req"):
        req_id = open(a.file + ".req").read().strip()
    from signxml import XMLVerifier
    from signxml.exceptions import InvalidSignature, InvalidDigest
    from lxml import etree
    ns = {"a": "urn:oasis:names:tc:SAML:2.0:assertion"}
    try:
        root = etree.fromstring(xml.encode())
        asr = root.find("a:Assertion", ns)
        XMLVerifier().verify(etree.tostring(asr), x509_cert=idp_cert())
    except (InvalidSignature, InvalidDigest) as e:
        print("FAIL: 서명 검증 실패 (%s)" % type(e).__name__)
        return 1
    checks = []
    aud = asr.find("a:Conditions/a:AudienceRestriction/a:Audience", ns).text
    checks.append(("Audience = 우리 엔티티 ID", aud == (a.sp or SAML_SP), aud))
    cond = asr.find("a:Conditions", ns)
    from datetime import datetime, timezone
    na = datetime.strptime(cond.get("NotOnOrAfter")[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    nb = datetime.strptime(cond.get("NotBefore")[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    t = time.time() + a.clock_skew
    checks.append(("시간 NotBefore ≤ 지금 < NotOnOrAfter", nb - a.leeway <= t < na + a.leeway,
                   "지금-NotOnOrAfter=%+d초" % (t - na)))
    scd = asr.find("a:Subject/a:SubjectConfirmation/a:SubjectConfirmationData", ns)
    checks.append(("Recipient = 우리 ACS", scd.get("Recipient") == SAML_ACS, scd.get("Recipient")))
    if req_id:
        checks.append(("InResponseTo = 보낸 요청 ID", scd.get("InResponseTo") == req_id, "일치" if scd.get("InResponseTo") == req_id else "다름"))
    print("서명: OK (IdP 메타데이터 인증서)")
    bad = 0
    for name, ok, detail in checks:
        print("%s: %s" % (name, "OK" if ok else "FAIL (%s)" % detail))
        bad += 0 if ok else 1
    return 1 if bad else 0


# ---------------------------------------------------------------- main
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("authorize", help="OIDC 인가 코드 흐름(+PKCE)을 브라우저 대신 진행")
    s.add_argument("--client", default="web-app")
    s.add_argument("--user", default=None, help="로그인 폼이 나오면 넣을 사용자(없으면 세션만으로 시도)")
    s.add_argument("--password", default=PASSWORD)
    s.add_argument("--mfa", action="store_true", help="OTP 폼이 나오면 사용자의 TOTP를 계산해 제출")
    s.add_argument("--otp", default=None, help="OTP 폼에 이 값을 제출(틀린 코드 실습)")
    s.add_argument("--scope", default="openid profile email")
    s.add_argument("--acr", default=None)
    s.add_argument("--prompt", default=None)
    s.add_argument("--max-age", type=int, default=None)
    s.add_argument("--redirect-uri", default=None)
    s.add_argument("--no-pkce", action="store_true")
    s.add_argument("--jar", default=None, help="IdP 세션 쿠키 파일(브라우저 하나에 해당)")
    s.add_argument("--out", default=None)
    s = sub.add_parser("jwt", help="JWT 헤더·클레임 보기(검증 안 함)")
    s.add_argument("token")
    s.add_argument("--claims", default=None)
    s = sub.add_parser("tamper", help="서명은 두고 클레임만 바꾼 토큰 만들기(위조 실습)")
    s.add_argument("token")
    s.add_argument("set", nargs="+", help="클레임=값")
    s = sub.add_parser("verify", help="JWT 서명·iss·exp·aud·scope 검사")
    s.add_argument("token")
    s.add_argument("--aud")
    s.add_argument("--scope")
    s.add_argument("--iss")
    s.add_argument("--leeway", type=int, default=0)
    s.add_argument("--clock-skew", type=int, default=0, help="검사하는 서버 시계를 N초 앞당김(음수는 늦춤)")
    s.add_argument("--jwks-cache")
    s.add_argument("--no-refetch", action="store_true", help="모르는 kid여도 JWKS를 다시 받지 않음")
    s = sub.add_parser("totp", help="TOTP 6자리 계산")
    s.add_argument("secret", help="원문 비밀값 또는 LAB 사용자 이름(carol)")
    s.add_argument("--offset", type=int, default=0, help="시각을 N초 옮겨 계산")
    s = sub.add_parser("saml", help="SP 시작 SAML 로그인(Redirect 바인딩 요청, POST 바인딩 응답)")
    s.add_argument("--user", default=None)
    s.add_argument("--password", default=PASSWORD)
    s.add_argument("--issuer", default=None, help="SP 엔티티 ID(등록 안 된 값으로 오류 실습)")
    s.add_argument("--acs", default=None)
    s.add_argument("--jar", default=None)
    s.add_argument("--out", default=None)
    s = sub.add_parser("saml-verify", help="SAML 응답의 Assertion 서명·Audience·시간·Recipient 검사")
    s.add_argument("file")
    s.add_argument("--sp", default=None, help="우리(SP) 엔티티 ID")
    s.add_argument("--tamper", action="store_true", help="속성 값을 바꾼 뒤 검사")
    s.add_argument("--clock-skew", type=int, default=0)
    s.add_argument("--leeway", type=int, default=0)
    a = p.parse_args(argv)
    return {"authorize": cmd_authorize, "jwt": cmd_jwt, "tamper": cmd_tamper, "verify": cmd_verify, "totp": cmd_totp,
            "saml": cmd_saml, "saml-verify": cmd_saml_verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
