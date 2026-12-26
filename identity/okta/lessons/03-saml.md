# 03. SAML — 로그인 설정에 XML 파일이 필요한 이유

[← 02 OAuth 2.0·OIDC](02-oauth-oidc.md) · [학습 순서](../learning-path.md) · [다음: 04 SSO 세션·MFA →](04-sso-session-mfa.md)

새로 도입한 업무 앱의 로그인 설정을 열었더니 XML 파일을 올리라고 합니다. 다른 앱에 로그인할 때처럼 회사 계정을 쓸 텐데 갑자기 이 파일은 왜 필요할까요?

이번 앱은 **SAML**이라는 방식으로 로그인 결과를 주고받습니다. 양쪽은 어느 주소로 요청을 보내고 어떤 인증서로 서명을 확인할지 미리 알려 줍니다. 이 설정을 담은 파일이 메타데이터입니다. 설정을 읽은 뒤 실제 로그인에서 오가는 문서를 열어, 그 안의 사용자 정보가 어느 앱을 위해 발급됐는지 확인합니다.

[용어 사전](../glossary.md#03-saml-20) · [공식 문서: SAML 개념](https://developer.okta.com/docs/concepts/saml/) · [SAML 앱 마법사 필드](https://help.okta.com/oie/en-us/content/topics/apps/aiw-saml-reference.htm) · [OASIS SAML 2.0 핵심 명세](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- IdP 메타데이터에서 엔티티 ID·SSO 주소·서명 인증서를 찾습니다.
- SP 시작 로그인을 진행하고, 받은 어설션의 NameID·Audience·유효 구간·속성을 읽습니다.
- 서명 검사를 직접 하고, 속성 하나를 바꾼 변조·다른 SP·시계 오차가 각각 어디서 걸리는지 확인합니다.
- OIDC로 로그인한 세션이 SAML 앱에도 그대로 SSO 되는 것을 봅니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SP(서비스 공급자) | 사원증을 확인하는 건물 | SAML 로그인 결과를 받아 사용자를 확인하는 앱입니다. 고유 이름과 응답을 받을 주소(ACS)가 있습니다. |
| 엔티티 ID(entity ID) | 건물 등록 번호 | 인증 서버와 앱을 각각 구분하는 고유한 이름(URI)입니다. Okta 앱 설정의 Audience URI에는 앱의 엔티티 ID를 씁니다. |
| 메타데이터(metadata) | 상대에게 주는 명함 | 두 서비스가 로그인 설정을 공유하는 XML 문서입니다. 엔티티 ID, SSO 주소, 서명 인증서 등이 들어갑니다. |
| AuthnRequest | 출입 확인 요청서 | SP가 IdP에 보내는 "이 사람 인증해 주세요" XML. 고유 `ID`를 가짐 |
| 어설션(assertion) | 확인 도장이 찍힌 증명서 | IdP가 발급하는 XML. 누구(NameID), 어디에 쓸지(Audience), 언제까지(NotOnOrAfter), 속성 |
| NameID | 증명서의 이름 칸 | 사용자 식별값. 형식은 emailAddress·persistent·transient·unspecified |
| ACS(Assertion Consumer Service) | 증명서 받는 창구 | 어설션을 POST로 받는 SP 주소. Okta의 Single sign-on URL |
| 바인딩(binding) | 서류 전달 방법 | Redirect(주소창 쿼리, 압축), POST(자동 제출 폼), Artifact |
| RelayState | 원래 가려던 방 번호 | 로그인 뒤 SP가 돌려보낼 페이지. IdP는 그대로 돌려줌 |
| SP 시작·IdP 시작 | 건물에서 시작 vs 창구에서 시작 | SP가 AuthnRequest를 보내 시작하거나, Okta 대시보드 타일에서 바로 어설션을 보냄(InResponseTo 없음) |

## 2. 구조

| 구성 요소 | Okta | LAB | 하는 일 |
| --- | --- | --- | --- |
| IdP 엔티티 ID | `http://www.okta.com/exk…`(앱마다) | `http://127.0.0.1:18080/realms/efl` | 어설션의 `Issuer` |
| IdP SSO 주소 | `https://{org}/app/{앱이름}/{exk…}/sso/saml` | `…/realms/efl/protocol/saml` | AuthnRequest를 받는 곳 |
| IdP 메타데이터 | `https://{org}/app/{exk…}/sso/saml/metadata` | `…/protocol/saml/descriptor` | 인증서·주소 공개 |
| SP 엔티티 ID(Audience URI) | 앱 설정에 입력 | `http://127.0.0.1:18092/saml/metadata` | 어설션의 `Audience` |
| ACS(Single sign-on URL) | 앱 설정에 입력 | `http://127.0.0.1:18092/saml/acs` | 어설션 수신 |
| 속성 문(attribute statements) | 앱 설정에서 이름·값 식 | 매퍼 `email`·`department`·`groups` | 앱이 받을 속성 |

**그림 3-1. 물리 구조: 어설션이 브라우저를 거쳐 가는 길**

```mermaid
flowchart TB
    subgraph PC["사용자 PC"]
        BR["브라우저<br/>자동 POST 폼 실행"]
    end
    subgraph SPHOST["SP 서버 (사내 위키)"]
        ACS["ACS<br/>:18092/saml/acs"]
        CERT[("IdP 인증서<br/>메타데이터에서 복사")]
    end
    subgraph IDPHOST["Okta (LAB: Keycloak :18080)"]
        SSO["SAML SSO 엔드포인트"]
        KEY[("서명 개인 키")]
    end
    BR -->|"1 GET SAMLRequest (Redirect 바인딩)"| SSO
    SSO -->|"서명"| KEY
    SSO -->|"2 HTML 폼 SAMLResponse"| BR
    BR -->|"3 POST SAMLResponse (POST 바인딩)"| ACS
    ACS -->|"서명 검사"| CERT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ACS,SSO proc
    class CERT,KEY store
    class BR ext
```

IdP와 SP는 서로 직접 통신하지 않습니다. 모든 메시지가 브라우저를 지나가므로 SP 서버가 IdP에 닿지 않아도 되지만, 그만큼 **SP는 브라우저가 가져온 XML을 서명으로만** 믿어야 합니다.

**그림 3-2. 논리 구조: SAML 응답 XML의 구성**

```mermaid
flowchart LR
    RESP["samlp:Response<br/>Destination · InResponseTo · Status"] -->|"포함"| ASSERT["saml:Assertion<br/>ID · IssueInstant · Issuer"]
    ASSERT -->|"포함"| SIG["ds:Signature<br/>Reference URI=#Assertion ID"]
    ASSERT -->|"포함"| SUBJ["Subject<br/>NameID · SubjectConfirmationData(Recipient · NotOnOrAfter)"]
    ASSERT -->|"포함"| COND["Conditions<br/>NotBefore · NotOnOrAfter · Audience"]
    ASSERT -->|"포함"| AUTHN["AuthnStatement<br/>AuthnInstant · SessionIndex"]
    ASSERT -->|"포함"| ATTR["AttributeStatement<br/>email · department · groups"]
    SIG -.->|"서명 범위"| ASSERT
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SIG ctrl
```

## 3. 동작 흐름

**그림 3-3a. 동작 흐름: 서비스가 인증 요청을 보내는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저
    participant SP as SP (사내 위키)
    participant IDP as IdP (Okta)
    B->>SP: /wiki/home 요청 (세션 없음)
    SP->>SP: AuthnRequest ID 저장
    SP-->>B: 302 IdP SSO?SAMLRequest=압축·base64&RelayState=/wiki/home
    B->>IDP: GET SAMLRequest
```

브라우저가 인증 요청을 전달했습니다. 이제 사용자 신원을 확인하고 서명된 응답을 검증합니다.

**그림 3-3b. 동작 흐름: 사용자 확인과 서명 검증 후 복귀**

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저
    participant SP as SP (사내 위키)
    participant IDP as IdP (Okta)
    IDP->>IDP: Issuer가 등록된 SP인지, ACS가 등록값인지 확인
    IDP-->>B: 로그인 화면 (세션 있으면 생략)
    B->>IDP: 비밀번호
    IDP-->>B: HTML 폼 (SAMLResponse, RelayState) 자동 제출
    B->>SP: POST ACS SAMLResponse
    SP->>SP: 서명 → Audience → 시간 → Recipient → InResponseTo
    SP-->>B: 302 /wiki/home (SP 세션 시작)
```

- 6번에서 IdP는 **등록되지 않은 SP**(엔티티 ID)나 **등록되지 않은 ACS**로 보내 달라는 요청을 거부합니다. 어설션이 엉뚱한 곳으로 가는 것을 막습니다.
- 10번의 InResponseTo 검사는 SP 시작 로그인에서만 가능합니다. IdP 시작(Okta 대시보드 타일)은 요청이 없었으므로 이 칸이 비어 있고, 그래서 재전송 공격에 더 약합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Okta | LAB 명령 |
| --- | --- | --- |
| IdP 메타데이터 받기 | 앱 Sign On 탭 › Metadata URL, `GET /api/v1/apps/{id}/sso/saml/metadata` | `jcurl $IDP/protocol/saml/descriptor` |
| SP 시작 로그인 | SP가 생성 | `oidp saml --user bob --out r.xml` |
| IdP 시작 로그인 | 대시보드 타일, `https://{org}/home/{앱}/{id}/{…}` | (LAB 생략) |
| 어설션 요약 | SAML-tracer 같은 브라우저 확장 | `oidp saml` 출력 |
| 서명·조건 검사 | SP 라이브러리 | `oidp saml-verify r.xml` |
| 속성 보내기 | Attribute Statements(`user.department`), Group Attribute Statements(정규식) | 매퍼(`realm/efl-realm.json`) |
| 인증서 교체 | 앱 Sign On 탭 › SAML Signing Certificates(새 인증서 생성 → 활성화) | [07 강의](07-operations-incidents.md) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스 제공자와 인증 제공자의 설정 → 응답의 대상과 로그인 처리 결과

1. **Skydive에 요청** “이 실습에서 ‘서비스 제공자와 인증 제공자의 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. IdP 메타데이터 읽기’입니다.
3. **결과 확인** **응답의 대상과 로그인 처리 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SP가 IdP 서버와 직접 통신하지 않는데 어설션을 믿을 수 있는 근거는 무엇입니까?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
T=$OKTA_LAB_RUN
rm -f $T/l03.jar
```

### LAB 3-1. IdP 메타데이터 읽기

SP 관리자는 이 문서 하나로 IdP를 등록합니다.

```bash
jcurl "$IDP/protocol/saml/descriptor" \
  | grep -oE 'entityID="[^"]*"|SingleSignOnService Binding="[^"]*:bindings:[^"]*"|NameIDFormat>[^<]*' \
  | sed -E 's/urn:oasis:names:tc:SAML:(1.1|2.0)://g'
echo "서명 인증서 $(jcurl "$IDP/protocol/saml/descriptor" | grep -c 'X509Certificate>')개"
```

<!-- lab: expect -->
```text
entityID="http://127.0.0.1:18080/realms/efl"
NameIDFormat>nameid-format:persistent
NameIDFormat>
NameIDFormat>nameid-format:transient
NameIDFormat>
NameIDFormat>nameid-format:unspecified
NameIDFormat>
NameIDFormat>nameid-format:emailAddress
NameIDFormat>
SingleSignOnService Binding="bindings:HTTP-POST"
SingleSignOnService Binding="bindings:HTTP-Redirect"
SingleSignOnService Binding="bindings:SOAP"
SingleSignOnService Binding="bindings:HTTP-Artifact"
서명 인증서 1개
```

### LAB 3-2. SP 시작 로그인과 어설션 요약

`oidp saml`이 SP 대신 AuthnRequest를 만들어 Redirect 바인딩으로 보내고, 로그인 뒤 받은 자동 POST 폼에서 SAMLResponse를 꺼내 풉니다.

```bash
oidp saml --user bob --jar $T/l03.jar --out $T/l03.xml
```

<!-- lab: expect -->
```text
1. GET /protocol/saml (AuthnRequest ID=<REQ_ID>, Issuer=http://127.0.0.1:18092/saml/metadata, Redirect 바인딩)
2. 로그인 폼 → bob 비밀번호 제출
3. 200 SAML 자동 POST 폼 (SAMLResponse → ACS)
POST 대상(ACS): http://127.0.0.1:18092/saml/acs, RelayState=/wiki/home
저장: SAMLResponse(base64 해제) → l03.xml
Status: Success
Issuer: http://127.0.0.1:18080/realms/efl
NameID: bob@example.com (Format=emailAddress)
Recipient: http://127.0.0.1:18092/saml/acs, InResponseTo 있음: 예
Audience: http://127.0.0.1:18092/saml/metadata
유효 구간: NotBefore ~ NotOnOrAfter = 60초
속성 department = Sales
속성 email = bob@example.com
속성 groups = sales
Assertion 서명: 있음, Response 서명: 없음
```

- NameID 형식을 emailAddress로 정했으므로 NameID가 이메일입니다. Okta 앱 설정의 **Name ID format**·**Application username**(기본 Okta username)이 이 값을 정합니다.
- 유효 구간이 60초로 짧습니다. 어설션은 "지금 바로 쓰는 증명서"이고, 로그인 뒤의 유지는 SP 세션이 맡습니다.
- 서명은 Assertion에만 있습니다. Okta는 Response 서명과 Assertion 서명을 각각 고를 수 있고, SP가 어느 쪽을 검사하는지 맞춰야 합니다.

XML 원문에서 검사할 칸을 직접 봅니다.

```bash
grep -oE '<saml:(Audience|NameID)[^>]*>[^<]*|NotOnOrAfter="[^"]*"|Recipient="[^"]*"|<ds:(SignatureMethod|DigestMethod) Algorithm="[^"]*"' $T/l03.xml \
  | sed -E 's/[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z/<TIME>/' | sort -u
```

<!-- lab: expect -->
```text
<saml:Audience>http://127.0.0.1:18092/saml/metadata
<saml:AudienceRestriction>
<saml:NameID Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress">bob@example.com
NotOnOrAfter="<TIME>"
Recipient="http://127.0.0.1:18092/saml/acs"
```

### LAB 3-3. 서명 검사와 실패 세 가지

```bash
oidp saml-verify $T/l03.xml
```

<!-- lab: expect -->
```text
서명: OK (IdP 메타데이터 인증서)
Audience = 우리 엔티티 ID: OK
시간 NotBefore ≤ 지금 < NotOnOrAfter: OK
Recipient = 우리 ACS: OK
InResponseTo = 보낸 요청 ID: OK
```

속성 값 하나를 `admins`로 바꾸면(그룹으로 권한을 주는 앱에서 권한 상승을 노리는 변조) 서명 안의 다이제스트가 맞지 않습니다.

```bash
oidp saml-verify $T/l03.xml --tamper || true
```

<!-- lab: expect -->
```text
변조: 첫 AttributeValue를 'admins'로 바꿈
FAIL: 서명 검증 실패 (InvalidDigest)
```

서명이 맞아도 **다른 SP를 위한 어설션**이거나 **유효 시간이 지난 어설션**은 거부해야 합니다. 다른 SP 엔티티 ID로 검사하고, 검사하는 서버 시계를 2분 앞당겨 봅니다.

```bash
oidp saml-verify $T/l03.xml --sp http://other-app.example/saml/metadata | grep -E '^서명|Audience' || true
oidp saml-verify $T/l03.xml --clock-skew 120 | grep -E '^시간' | sed -E 's/[+][0-9]+초/+N초/' || true
```

<!-- lab: expect -->
```text
서명: OK (IdP 메타데이터 인증서)
Audience = 우리 엔티티 ID: FAIL (http://127.0.0.1:18092/saml/metadata)
시간 NotBefore ≤ 지금 < NotOnOrAfter: FAIL (지금-NotOnOrAfter=+N초)
```

### LAB 3-4. 등록 안 된 SP의 요청

```bash
oidp saml --user bob --issuer http://unknown-sp.example/metadata | tail -2
```

<!-- lab: expect -->
```text
2. HTTP 400 Invalid Request
결과: 실패 (HTTP 400)
```

Okta도 앱에 등록된 값과 다른 ACS로 보내 달라는 요청은 받아들이지 않습니다. 앱 설정의 **Allow this app to request other SSO URLs**를 켜지 않으면 등록된 ACS로만 보냅니다.

### LAB 3-5. OIDC 세션이 SAML 앱에도 SSO

같은 브라우저(쿠키 파일 하나)에서 OIDC 앱에 로그인한 뒤 SAML 앱으로 가면 로그인 화면 없이 어설션이 나옵니다. IdP 세션은 프로토콜과 상관없이 하나입니다.

```bash
rm -f $T/l03-sso.jar
oidp authorize --client web-app --user alice --jar $T/l03-sso.jar >/dev/null
oidp saml --jar $T/l03-sso.jar --out $T/l03-sso.xml | grep -E '^[0-9]\.|^NameID'
```

<!-- lab: expect -->
```text
1. GET /protocol/saml (AuthnRequest ID=<REQ_ID>, Issuer=http://127.0.0.1:18092/saml/metadata, Redirect 바인딩)
2. 200 SAML 자동 POST 폼 (SAMLResponse → ACS)
NameID: alice@example.com (Format=emailAddress)
```

### LAB 3-6. Okta에서 SAML 앱 만들기 (선택)

<!-- lab: skip reason="Okta Integrator 무료 org와 API 토큰 필요" -->
```bash
APP=$(okta POST /api/v1/apps '{"label":"efl-wiki","signOnMode":"SAML_2_0","settings":{"signOn":{
  "ssoAcsUrl":"http://127.0.0.1:18092/saml/acs","audience":"http://127.0.0.1:18092/saml/metadata",
  "recipient":"http://127.0.0.1:18092/saml/acs","destination":"http://127.0.0.1:18092/saml/acs",
  "subjectNameIdTemplate":"${user.userName}","subjectNameIdFormat":"urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
  "responseSigned":true,"assertionSigned":true,"signatureAlgorithm":"RSA_SHA256","digestAlgorithm":"SHA256",
  "honorForceAuthn":true,"authnContextClassRef":"urn:oasis:names:tc:SAML:2.0:ac:classes:PasswordProtectedTransport",
  "attributeStatements":[{"type":"EXPRESSION","name":"department","namespace":"urn:oasis:names:tc:SAML:2.0:attrname-format:basic","values":["user.department"]},
                         {"type":"GROUP","name":"groups","namespace":"urn:oasis:names:tc:SAML:2.0:attrname-format:basic","filterType":"REGEX","filterValue":".*"}]}}}')
APPID=$(echo "$APP" | jq -r .id)
curl -s -H "Authorization: SSWS $OKTA_API_TOKEN" -H 'Accept: application/xml' \
  "$OKTA_ORG_URL/api/v1/apps/$APPID/sso/saml/metadata" | grep -oE 'entityID="[^"]*"|Location="[^"]*"'
```

**출력 예시**

```text
entityID="http://www.okta.com/exk1a2b3c4d5e6f7g8h9"
Location="https://integrator-1234567.okta.com/app/integrator-1234567_eflwiki_1/exk1a2b3c4d5e6f7g8h9/sso/saml"
Location="https://integrator-1234567.okta.com/app/integrator-1234567_eflwiki_1/exk1a2b3c4d5e6f7g8h9/sso/saml"
```

이 메타데이터를 SP(위키·SaaS)의 SAML 설정에 넣으면 연결됩니다. 브라우저 개발자 도구나 SAML-tracer로 실제 SAMLResponse를 받아 `base64 -d > r.xml` 후 위 LAB의 `oidp saml-verify`와 같은 항목을 눈으로 확인할 수 있습니다(`saml-verify`의 인증서는 LAB IdP 것이므로 Okta 응답 검사에는 쓰지 않습니다).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 서명 검사는 **서명된 요소**만 믿음 | XML 서명 감싸기(XSW) 공격: 서명된 원본은 두고 서명 밖에 가짜 Assertion을 끼움 | 검증된 요소를 라이브러리에서 돌려받아 그것만 읽음. 문서 전체를 XPath로 다시 찾지 않음 |
| 어설션 유효 구간은 짧음(LAB 60초, Okta 기본 수 분) | 재전송 방지 | SP·IdP 시계를 NTP로 맞춤. 허용 오차는 1~3분 이내 |
| IdP 시작 로그인은 InResponseTo가 없음 | SP가 요청을 보내지 않음 | 어설션 `ID`를 유효 시간 동안 저장해 재사용 거부 |
| 서명 인증서는 만료됨(Okta 기본 10년, 직접 교체 가능) | 인증서 교체 시 SP의 인증서도 바꿔야 함 | 새 인증서를 SP에 먼저 넣고 Okta에서 활성화. SP가 인증서 두 개를 받을 수 있는지 확인 |
| SHA-1 서명 | 충돌 공격 | `RSA_SHA256`·`SHA256` 고정 |
| 그룹 속성은 정규식 필터로 내보냄 | 그룹이 수백 개면 어설션이 커지고 헤더 한도를 넘음 | 앱에 필요한 그룹만 필터(`^app-wiki-.*`) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| SP "Invalid signature" | SP에 넣은 인증서가 옛것, 또는 SP가 Response 서명을 기대하는데 Assertion만 서명 | 메타데이터 인증서와 SP 설정 비교, Okta 앱 Response·Assertion Signature 설정 |
| SP "Audience mismatch" | Okta Audience URI와 SP 엔티티 ID가 다름(끝 `/` 하나 차이 포함) | 어설션의 `<saml:Audience>` 값 확인(LAB 3-2 grep) |
| SP "Assertion expired" | 시계 차이, 브라우저가 오래 멈춘 뒤 제출 | `NotOnOrAfter`와 SP 서버 `date -u` 비교 |
| SP "InResponseTo mismatch" | 여러 탭에서 로그인, SP가 요청 ID를 잃음(세션 저장소 재시작) | SP 로그의 요청 ID와 어설션 `InResponseTo` |
| IdP 오류 화면 | 등록 안 된 SP 엔티티 ID 또는 ACS | LAB 3-4처럼 Issuer·ACS를 앱 설정과 비교 |
| 사용자는 맞는데 SP에서 다른 계정 | NameID 형식·값이 SP 계정 키와 다름(이메일 변경 등) | Okta Application username 설정, SP 계정 매칭 키 |

## 확인 문제

1. SP가 IdP 서버와 직접 통신하지 않는데 어설션을 믿을 수 있는 근거는 무엇입니까?
2. LAB 3-3의 다른 SP 검사에서 서명은 OK인데 왜 거부해야 합니까?
3. IdP 시작 로그인이 SP 시작보다 재전송 공격에 약한 이유는 무엇입니까?
4. 서명 검증에 성공한 뒤에도 문서 전체에서 `//Assertion`을 다시 찾아 읽으면 안 되는 이유는 무엇입니까?

<details>
<summary>답</summary>

1. 메타데이터로 미리 받아 둔 IdP 인증서로 어설션 서명을 검사합니다. 브라우저가 내용을 바꾸면 다이제스트가 맞지 않습니다.
2. 서명은 "IdP가 만들었다"만 보장합니다. Audience가 다른 SP라면 그 SP용 어설션을 공격자가 가져와 우리 SP에 내미는 것이므로 거부합니다.
3. SP가 보낸 요청이 없어 InResponseTo로 "내가 요청한 응답인가"를 확인할 수 없기 때문입니다.
4. XML 서명 감싸기 공격으로 서명 밖에 가짜 Assertion을 넣을 수 있어서, 검증된 요소가 아닌 다른 요소를 읽게 됩니다.

</details>
