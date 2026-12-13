# AI 엔지니어링 실습 · 한 가지 조건만 바꿔 보기

- **목적** · 본 실습에 앞서 손으로 예상한 값을 확인합니다.
- **관련 강의** · [서점 예제 9강](../README.md)
- **구조** · Bash에서 Python 한 번으로 실행합니다. 각 강의의 두 번째 절에 구성도가 있습니다.
- **제약** · 작은 계산으로 원리를 확인합니다. 실제 예약 기록을 대조하는 코드는 07~08강에서 실행합니다.

<a id="local-01"></a>

## 01. 수량 칸에 true가 오면

정수와 참·거짓을 구별합니다. [강의로 이동](../lessons/01-structured-output.md)

```bash
python3 - <<'PY'
for value in [2, True, "2"]:
    print(type(value).__name__, type(value) is int)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
int True
bool False
str False
```

<a id="local-02"></a>

## 02. 질문과 근거가 모두 들어갈까

질문 2칸, 규정 3칸, 오늘 재고 2칸을 더합니다. [강의로 이동](../lessons/02-context.md)

```bash
python3 - <<'PY'
for budget in [6, 8]:
    print(budget, sum([2, 3, 2]) <= budget)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
6 False
8 True
```

<a id="local-03"></a>

## 03. 조각 경계에서 조건이 사라질까

가상의 두 조각에 필요한 말이 함께 남았는지 확인합니다. [강의로 이동](../lessons/03-chunking.md)

```bash
python3 - <<'PY'
for line in ["기한 7일 행사 상품", "행사 상품 반품 기한 3일"]:
    print({"행사", "3일"}.issubset(line.split()))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
False
True
```

<a id="local-04"></a>

## 04. 후보가 하나라면

정답 문서 P2를 다시 정렬할 기회가 있는지 봅니다. [강의로 이동](../lessons/04-reranking.md)

```bash
python3 - <<'PY'
for k in [1, 2]:
    print(k, "P2" in ["P1", "P2"][:k])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 False
2 True
```

<a id="local-05"></a>

## 05. 정답을 처음 만나는 위치

정답이 있으면 첫 위치의 역수를 구합니다. [강의로 이동](../lessons/05-evaluation.md)

```bash
python3 - <<'PY'
for ids in [["P1"], ["P1","P2"], ["P2","P1"]]:
    print(1 / (1 + ids.index("P2")) if "P2" in ids else 0)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
0
0.5
1.0
```

<a id="local-06"></a>

## 06. 두 단계와 도구 호출 수

종료 판단은 조회 횟수에서 뺍니다. [강의로 이동](../lessons/06-agent-loop.md)

```bash
python3 - <<'PY'
actions = ["lookup", "finish"]
print(len(actions), actions.count("lookup"))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2 1
```

<a id="local-07"></a>

## 07. 무엇에 동의했나요

같은 지점의 수량을 바꿔 승인 내용과 대조합니다. [강의로 이동](../lessons/07-approval.md)

```bash
python3 - <<'PY'
approved = ("seoul", 5)
for qty in [5, 6]:
    print(qty, ("seoul", qty) == approved)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
5 True
6 False
```

<a id="local-08"></a>

## 08. 다시 누른 주문의 번호

서로 다른 요청 수만큼 재고가 두 개씩 줄어든다고 가정합니다. [강의로 이동](../lessons/08-recovery.md)

```bash
python3 - <<'PY'
for keys in [["R42","R42"], ["R42","R43"]]:
    print(len(set(keys)), 7 - 2 * len(set(keys)))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 5
2 3
```

<a id="local-09"></a>

## 09. 영수증의 세 칸 비교하기

[09강에서 이어서 실습하기](../lessons/09-receipt.md)

```bash
python3 - <<'PY'
for total in [2400, 24000]:
    print(12000 * 2 == total)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
False
True
```
