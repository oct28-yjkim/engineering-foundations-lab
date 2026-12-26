# CS336 LLM 밑바닥부터 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 가장 자주 나오는 바이트 쌍 한 번 병합하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 가장 자주 나오는 바이트 쌍 한 번 병합하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `b'an' 2 b'b__a'`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

바이트 토큰에서 인접 쌍의 빈도를 구하고 중복되지 않는 위치만 병합합니다.

```bash
python3 - <<'PY'
from collections import Counter
s = b"banana"
pairs = Counter(s[i:i+2] for i in range(len(s)-1))
pair, count = pairs.most_common(1)[0]
print(pair, count, s.replace(pair,b"_"))
PY
```

<!-- lab: expect match=exact -->
```text
b'an' 2 b'b__a'
```

입력을 aaaa로 바꾸면 쌍의 등장 횟수와 실제 병합 횟수가 달라집니다. 두 쌍이 같은 바이트를 공유하기 때문입니다.

[01강에서 이어서 실습하기](../lessons/01-overview-tokenization.md)
