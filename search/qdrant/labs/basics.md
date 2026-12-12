# Qdrant 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 벡터 검색에 메타데이터 조건 적용하기

질의 벡터와의 코사인 유사도로 정렬하되 언어 조건을 먼저 적용합니다.

```bash
python3 - <<'PY'
from math import hypot
vectors = [("a","en",1,0),("b","ko",3,4),("c","ko",4,3)]
for lang in (None,"ko"):
    hits = [(x/hypot(x,y),key) for key,l,x,y in vectors if not lang or l==lang]
    print(max(hits))
PY
```

<!-- lab: expect match=exact -->
```text
(1.0, 'a')
(0.8, 'c')
```

질의가 [1,0]이므로 첫 성분만 내적에 기여합니다. 상위 한 개를 고른 뒤 언어를 거르는 방식과 비교하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-search.md)
