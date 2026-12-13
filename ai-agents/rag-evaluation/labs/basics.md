# RAG 평가 · 종이에 적은 답 확인하기

- **목적** · 본 실습에 앞서 작은 입력으로 계산을 검산합니다.
- **관련 강의** · [과정과 강의 목록](../README.md)
- **구조** · Bash에서 Python 한 번으로 실행합니다. 전체 실험은 각 강의의 구조 그림을 보세요.
- **제약** · 표준 라이브러리만 사용합니다. AWS 서비스에는 연결하지 않습니다.

<a id="local-00"></a>

## 00. 맞힌 숫자와 찾은 근거

기한을 맞혔지만 상품의 반품 규정을 가져오지 못한 경우입니다. [강의로 이동](../lessons/00-retrieval-and-answer.md)

```bash
python3 - <<'PY'
retrieved = {"P1", "P3"}
answer = 3
print("correct", answer == 3)
print("has_rule", "P2" in retrieved)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
correct True
has_rule False
```

<a id="local-01"></a>

## 01. 상품과 버전으로 후보 좁히기

[01강에서 이어서 실습하기](../lessons/01-metadata.md)

```bash
python3 - <<'PY'
docs = [('sale', 1), ('general', 2), ('sale', 2)]
print([x for x in docs if x == ('sale', 2)])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[('sale', 2)]
```
