# OpenSearch 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 역색인으로 두 단어가 모두 든 문서 찾기

문서마다 중복 단어를 제거하고 각 단어가 등장한 문서 번호를 모읍니다.

```bash
python3 - <<'PY'
index = {}
for n,body in enumerate(["red apple","green apple","red red berry"],1):
    for term in set(body.split()):
        index.setdefault(term,set()).add(n)
print(sorted(index["red"] & index["apple"]))
print(sorted(index["red"] | index["apple"]))
PY
```

<!-- lab: expect match=exact -->
```text
[1]
[1, 2, 3]
```

공백 분리와 실제 분석기의 토큰이 다르면 같은 검색어도 결과가 바뀝니다. 대문자 Red로 실험하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-search.md)
