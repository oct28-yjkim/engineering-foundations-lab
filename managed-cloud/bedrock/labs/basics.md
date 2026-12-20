# Bedrock 입문 · 서점 질문으로 확인하는 8가지 조건

- **목적** · 강의에서 사용하는 판단 조건을 작은 입력으로 먼저 확인합니다.
- **관련 강의** · [전체 목차](../README.md)
- **구조** · Bash에서 Python 표준 라이브러리만 사용합니다.
- **제약** · 고정된 예시를 계산하며 실제 브라우저와 AWS를 호출하지 않습니다.

<a id="local-05"></a>

## 05. 형식과 정답 비교

정수만 허용하면 문자열은 거를 수 있습니다. 숫자 7은 여전히 통과합니다. [05강으로 이동](../lessons/05-schema.md)

```bash
python3 - <<'PY'
for days in (3, 7, "3"):
    print(repr(days), type(days) is int, days == 3)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
3 True True
7 True False
'3' False False
```

<a id="local-09"></a>

## 09. 상품 종류와 버전

버전 2만 선택하면 일반 도서도 남습니다. [09강으로 이동](../lessons/09-filter.md)

```bash
python3 - <<'PY'
docs = [("sale", 1), ("general", 2), ("sale", 2)]
print(sum(v == 2 for kind, v in docs))
print(sum(kind == "sale" and v == 2 for kind, v in docs))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2
1
```

<a id="local-10"></a>

## 10. 후보 수

정답 문서가 두 번째인 상황입니다. [10강으로 이동](../lessons/10-retrieve.md)

```bash
python3 - <<'PY'
ids = ["P2-v1", "P2-v2"]
print(["P2-v2" in ids[:k] for k in (1, 2)])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[False, True]
```

<a id="local-11"></a>

## 11. 답과 출처

기한을 맞혀도 근거 문서를 놓칠 수 있습니다. [11강으로 이동](../lessons/11-citations.md)

```bash
python3 - <<'PY'
for source in ("P3", "P2-v2"):
    print(source, (3, source) == (3, "P2-v2"))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
P3 False
P2-v2 True
```

<a id="local-20"></a>

## 20. 정책 판정 누락

응답이 오지 않은 경우까지 비교합니다. [20강으로 이동](../lessons/20-apply.md)

```bash
python3 - <<'PY'
for action in ("NONE", "GUARDRAIL_INTERVENED", None):
    print("continue" if action == "NONE" else "hold")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
continue
hold
hold
```

<a id="local-21"></a>

## 21. 문서와 주문

옛 문서에는 맞는 7일이 현재 주문에는 맞지 않습니다. [21강으로 이동](../lessons/21-grounding.md)

```bash
python3 - <<'PY'
document, order = (1, 7), (2, 3)
print("supports", document[1] == 7)
print("applies", document[0] == order[0])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
supports True
applies False
```

<a id="local-25"></a>

## 25. 입력 단위 비용

1,000토큰을 쓸 때 일반 10점, 캐시 쓰기 15점, 캐시 읽기 2점을 가정합니다. [25강으로 이동](../lessons/25-cache.md)

```bash
python3 - <<'PY'
for hits in (0, 1):
    print("saved", (1 + hits) * 10 - (15 + hits * 2))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
saved -5
saved 3
```

<a id="local-37"></a>

## 37. 허용된 조합

도구 이름과 주문 번호를 함께 대조합니다. [37강으로 이동](../lessons/37-tools.md)

```bash
python3 - <<'PY'
allowed = ("lookup_order", "B-102")
for pair in [allowed, ("lookup_order", "B-101"), ("refund", "B-102")]:
    print(pair == allowed)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
True
False
False
```
