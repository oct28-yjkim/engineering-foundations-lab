# POSIX·Linux 운영체제 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-06"></a>

## 서비스 종료 코드를 직접 수집하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 서비스 종료 코드를 직접 수집하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[1, 1, 0] retries 2`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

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
