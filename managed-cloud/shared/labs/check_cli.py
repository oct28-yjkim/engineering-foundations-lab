#!/usr/bin/env python3
"""매니지드 클라우드 강의의 aws·gcloud·az 명령을 클라우드 계정 없이 문법 검사합니다.

강의 Markdown의 ```bash 블록을 순서대로 bash로 실행하되, aws·gcloud·az는 "검사용 래퍼"로 바꿉니다.
래퍼는 진짜 CLI를 가짜 자격 증명(또는 로그인 안 된 상태)으로 실행합니다. CLI는 인자를 먼저 해석하고
그다음 네트워크·인증 단계에서 실패하므로, 인증 오류가 나면 "서비스·하위 명령·옵션 이름은 맞다"는 뜻입니다.
eksctl·kubectl·psql·curl·sleep 등은 아무 일도 하지 않는 가짜 명령으로 바꿉니다.

검사하는 것: 서비스·하위 명령 이름, 옵션 이름, 필수 옵션 누락, 일부 값 형식(CLI가 클라이언트에서 검사하는 것).
검사하지 않는 것: 실제 API 동작, 리소스 상태, 권한, 응답 형식(--query 결과), 리전별 지원 여부.

사용법 (저장소 루트):
  python3 managed-cloud/shared/labs/check_cli.py                 # 세 클라우드 전부
  python3 managed-cloud/shared/labs/check_cli.py managed-cloud/aws/lessons/03-eks.md
필요한 CLI: aws(v1 또는 v2), gcloud, az. 없는 CLI의 명령은 SKIP으로 표시합니다.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_GLOBS = ["managed-cloud/aws/lessons", "managed-cloud/gcp/lessons", "managed-cloud/azure/lessons"]

# 인자 해석 단계에서 나는 오류(= 강의 명령이 틀림)를 나타내는 문구.
# 값 길이 오류(Invalid length)는 래퍼가 $(...) 자리에 넣은 가짜 값 때문이므로 오류로 보지 않습니다.
BAD = {
    "aws": re.compile(r"Invalid choice|Unknown options|usage: aws|the following arguments are required|"
                      r"Error parsing parameter|argument .*: expected|"
                      r"invalid choice|Invalid type for parameter|Missing required parameter|Unknown parameter"),
    "gcloud": re.compile(r"unrecognized arguments|Invalid choice|invalid choice|argument [^ ]+: |"
                         r"must be specified|is not a valid|Bad value|Usage: gcloud|"
                         r"Exactly one of .* must be specified|At most one of|Invalid value for"),
    "az": re.compile(r"unrecognized arguments|is misspelled or not recognized|the following arguments are required|"
                     r"invalid choice|not in the|is not a valid value|usage error|Invalid value|"
                     r"argument [^ ]+: |'[^']+' is not an? .*command"),
}
# 검사에서 제외할 명령 (앞부분 일치): 대화형 명령, 확장 설치가 필요한 명령
SKIP = ["aws configure sso", "aws sso login", "gcloud auth login", "gcloud init", "az login",
        "az monitor log-analytics query", "az extension add",
        "az network vwan", "az network vhub",   # virtual-wan 확장 필요
        "az dns-resolver", "az ml ", "az afd",  # dns-resolver·ml·cdn 확장 필요
        "aws cloudfront update-distribution"]  # 앞 단계의 가짜 응답으로는 설정 JSON을 만들 수 없음

WRAPPER = r'''#!/usr/bin/env bash
# check_cli 래퍼: $1=cli 이름, 나머지=인자
cli="$1"; shift
printf '%s\x1f' "$cli" "$@" >> "$CHECK_LOG"; printf '\x1e' >> "$CHECK_LOG"
case "$cli" in
  aws)    out=$(AWS_ACCESS_KEY_ID=AKIAFAKE AWS_SECRET_ACCESS_KEY=fake \
            AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-1}" AWS_MAX_ATTEMPTS=1 AWS_RETRY_MODE=standard AWS_EC2_METADATA_DISABLED=true \
            timeout 40 env -u AWS_PROFILE -u AWS_SESSION_TOKEN "$REAL_AWS" "$@" --endpoint-url http://127.0.0.1:9 --cli-connect-timeout 1 2>&1 </dev/null) ;;
  gcloud) out=$(CLOUDSDK_CORE_DISABLE_PROMPTS=1 timeout 40 "$REAL_GCLOUD" "$@" 2>&1 </dev/null) ;;
  az)     out=$(timeout 60 "$REAL_AZ" "$@" --only-show-errors 2>&1 </dev/null) ;;
esac
printf '%s' "$out" | head -c 1500 >> "$CHECK_LOG"; printf '\x1d\n' >> "$CHECK_LOG"
# $(...) 자리에 들어갈 가짜 값. az는 --resource 등이 리소스 ID 형식을 요구하므로 ID 모양으로 출력
# --query가 버전 번호(정수)를 고르면 정수를 출력 (Prefix List --current-version 등)
if [ "$cli" = az ]; then echo "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg/providers/Microsoft.Fake/items/dummy"
elif printf '%s\n' "$@" | grep -q 'Version$'; then echo 1
else echo dummy; fi
'''
STUB = "#!/usr/bin/env bash\necho dummy\n"
STUBS = ["eksctl", "kubectl", "psql", "pg_dump", "curl", "sleep", "helm", "jq", "column",
         "gunzip", "base64", "ssh", "sudo", "apt-get", "dnf", "xdg-open", "bq", "gsutil", "watch"]


def bash_blocks(path):
    text = open(path, encoding="utf-8").read()
    return re.findall(r"```bash\n(.*?)```", text, re.S)


def main(argv):
    targets = argv[1:] or DEFAULT_GLOBS
    files = []
    for t in targets:
        p = os.path.join(ROOT, t)
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.endswith(".md"))
        else:
            files.append(p)

    real = {c: shutil.which(c) for c in ("aws", "gcloud", "az")}
    work = tempfile.mkdtemp(prefix="check-cli-")
    bindir = os.path.join(work, "bin"); os.makedirs(bindir)
    home = os.path.join(work, "home"); os.makedirs(home)
    wrapper = os.path.join(bindir, "_wrap")
    open(wrapper, "w").write(WRAPPER); os.chmod(wrapper, 0o755)
    for c in ("aws", "gcloud", "az"):
        p = os.path.join(bindir, c)
        open(p, "w").write(STUB if not real[c] else f'#!/usr/bin/env bash\nexec "{wrapper}" {c} "$@"\n')
        os.chmod(p, 0o755)
    for s in STUBS:
        p = os.path.join(bindir, s); open(p, "w").write(STUB); os.chmod(p, 0o755)
    # myip() 결과가 IP 형식이어야 하는 옵션(--authorized-networks 등)을 위해 curl은 문서용 IP를 출력
    open(os.path.join(bindir, "curl"), "w").write("#!/usr/bin/env bash\necho 203.0.113.10\n")

    total = bad = skipped = 0
    for f in files:
        log = os.path.join(work, "log")
        open(log, "w").close()
        script = "set +e\ncd " + ROOT + "\n" + "\n".join(
            "{\n" + b + "\n} </dev/null >/dev/null 2>&1" for b in bash_blocks(f))
        env = dict(os.environ, PATH=bindir + ":" + os.environ["PATH"], HOME=home, CHECK_LOG=log,
                   REAL_AWS=real["aws"] or "", LAB_CONFIRM="yes",  # 되돌리기 어려운 블록도 문법 검사
                   REAL_GCLOUD=real["gcloud"] or "", REAL_AZ=real["az"] or "",
                   CLOUDSDK_CONFIG=os.path.join(home, "gcloud"), AZURE_CONFIG_DIR=os.path.join(home, "azure"),
                   AWS_CONFIG_FILE=os.path.join(home, "aws-config"),
                   AWS_SHARED_CREDENTIALS_FILE=os.path.join(home, "aws-cred"))
        subprocess.run(["bash", "-c", script], env=env, timeout=3600)
        raw = open(log, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(f, ROOT)
        fbad = 0
        for rec in filter(None, raw.split("\x1d\n")):
            argpart, _, out = rec.partition("\x1e")
            args = [a for a in argpart.split("\x1f") if a]
            cmd = " ".join(args)
            if any(cmd.startswith(s) for s in SKIP):
                skipped += 1
                continue
            total += 1
            if BAD[args[0]].search(out):
                bad += 1; fbad += 1
                first = next((l for l in out.splitlines() if BAD[args[0]].search(l)), out.strip()[:200])
                print(f"FAIL {rel}: {cmd[:160]}\n     → {first.strip()[:300]}")
        print(f"{'ok  ' if fbad == 0 else 'FAIL'} {rel}: 명령 검사 완료")
    missing = [c for c, p in real.items() if not p]
    print(f"\n검사한 CLI 호출 {total}개, 문법 오류 {bad}개, 검사 제외 {skipped}개"
          + (f", 설치 안 된 CLI(검사 생략): {', '.join(missing)}" if missing else ""))
    shutil.rmtree(work, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
