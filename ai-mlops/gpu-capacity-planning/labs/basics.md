# GPU 용량 계획 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 피크와 예비 용량을 반영해 GPU 수 정하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 피크와 예비 용량을 반영해 GPU 수 정하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `30 2 3`부터 마지막 줄 `60 4 5`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

GPU당 초당 20건을 처리하고 운영 목표 사용률을 75%로 잡습니다. 한 장이 빠져도 버틸 수 있게 계산합니다.

```bash
python3 - <<'PY'
from math import ceil
for peak in (30, 31, 60):
    serving = ceil(peak/(20*.75))
    print(peak, serving, serving+1)
PY
```

<!-- lab: expect match=exact -->
```text
30 2 3
31 3 4
60 4 5
```

30에서 31로 늘 때 필요한 장수가 바뀝니다. 목표 사용률을 80%로 바꾸고 다시 계산하세요.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
