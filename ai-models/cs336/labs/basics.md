# CS336 LLM 밑바닥부터 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 가장 자주 나오는 바이트 쌍 한 번 병합하기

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
