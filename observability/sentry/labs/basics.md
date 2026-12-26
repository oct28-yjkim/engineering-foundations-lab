# Sentry 실습

[과정 목차](../README.md) · [실습 환경](local-lab.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 같은 오류를 서로 다른 요청에서 묶기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 같은 오류를 서로 다른 요청에서 묶기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[(('ValueError', 'parse'), 2), (('ValueError', 'save'), 1)]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

가변 요청 번호를 제외하고 예외 종류와 발생 위치로 그룹을 만듭니다.

```bash
python3 - <<'PY'
from collections import Counter
events = [("ValueError","parse",1),("ValueError","parse",2),("ValueError","save",3)]
print(sorted(Counter((kind,loc) for kind,loc,_ in events).items()))
PY
```

<!-- lab: expect match=exact -->
```text
[(('ValueError', 'parse'), 2), (('ValueError', 'save'), 1)]
```

위치를 빼면 다른 원인이 한 그룹으로 합쳐집니다. 예시 그룹 키와 실제 SDK의 그룹화 결과를 구분합니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-event.md)
