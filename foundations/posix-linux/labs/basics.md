# POSIX·Linux 운영체제 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-06"></a>

## 서비스 종료 코드를 직접 수집하기

세 하위 프로세스가 성공하거나 실패하도록 하고 실패한 횟수를 셉니다.

```bash
python3 - <<'PY'
import subprocess, sys
codes = []
for code in [1,1,0]:
    result = subprocess.run([sys.executable, "-c", f"raise SystemExit({code})"])
    codes.append(result.returncode)
    if result.returncode == 0:
        break
print(codes, "retries", len(codes)-1)
PY
```

<!-- lab: expect match=exact -->
```text
[1, 1, 0] retries 2
```

첫 코드를 0으로 바꾸면 재시도가 없습니다. 실제 unit의 재시작 정책과 종료 상태는 systemctl에서 따로 확인합니다.

[06강에서 이어서 실습하기](../lessons/06-systemd.md)
