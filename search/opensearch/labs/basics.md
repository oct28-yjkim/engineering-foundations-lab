# OpenSearch 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 역색인으로 두 단어가 모두 든 문서 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 역색인으로 두 단어가 모두 든 문서 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `[1]`부터 마지막 줄 `[1, 2, 3]`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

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
