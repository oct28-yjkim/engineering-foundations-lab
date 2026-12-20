# AgentCore Browser · Python으로 먼저 확인하는 8가지 조건

- **목적** · 강의에서 사용하는 판단 조건을 작은 입력으로 먼저 확인합니다.
- **관련 강의** · [전체 목차](../README.md)
- **구조** · Bash에서 Python 표준 라이브러리만 사용합니다.
- **제약** · 고정된 예시를 계산하며 실제 브라우저와 AWS를 호출하지 않습니다.

<a id="local-01"></a>

## 01. 주문과 규정 맞추기

주문 번호가 달라지면 같은 규정 버전에서도 기한이 달라집니다. [01강으로 이동](../lessons/01-first-lookup.md)

```bash
python3 - <<'PY'
orders = {"B-101": ("P1-v2", 7), "B-102": ("P2-v2", 3)}
for order, (policy, days) in orders.items():
    print(order, policy, days)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
B-101 P1-v2 7
B-102 P2-v2 3
```

<a id="local-02"></a>

## 02. 같은 브라우저에서 이번 세션 찾기

브라우저 이름만으로는 어떤 세션을 닫을지 알 수 없습니다. [02강으로 이동](../lessons/02-remote-session.md)

```bash
python3 - <<'PY'
sessions = [("aws.browser.v1", "A"), ("aws.browser.v1", "B")]
print([s for browser, s in sessions if browser == "aws.browser.v1"])
print([s for browser, s in sessions if (browser, s) == ("aws.browser.v1", "B")])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
['A', 'B']
['B']
```

<a id="local-03"></a>

## 03. 늦은 응답 버리기

두 번째 요청이 끝난 뒤 첫 번째 요청 결과가 도착합니다. [03강으로 이동](../lessons/03-stale-order.md)

```bash
python3 - <<'PY'
current = 2
for request, value in [(2, "missing"), (1, "16000")]:
    print(request, value if request == current else "ignored")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2 missing
1 ignored
```

<a id="local-04"></a>

## 04. 표식을 보관한 위치

두 세션을 별도의 사전으로 표현합니다. 쿠키가 실제로 분리되는지는 본 실습에서 확인합니다. [04강으로 이동](../lessons/04-isolation.md)

```bash
python3 - <<'PY'
jars = {"A": {}, "B": {}}
jars["A"]["lab"] = "demo"
print("A", "lab" in jars["A"])
print("B", "lab" in jars["B"])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
A True
B False
```

<a id="local-05"></a>

## 05. 승인 뒤 금액 변경

동일한 주문이라도 금액이 달라지면 다시 검토합니다. [05강으로 이동](../lessons/05-live-view.md)

```bash
python3 - <<'PY'
approved = ("B-102", 16000)
for amount in (16000, 17000):
    print(amount, approved == ("B-102", amount))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
16000 True
17000 False
```

<a id="local-06"></a>

## 06. 누락된 단계 찾기

승인 이벤트가 빠진 사본을 원래 순서와 대조합니다. [06강으로 이동](../lessons/06-replay.md)

```bash
python3 - <<'PY'
expected = "lookup ready approved saved".split()
actual = "lookup ready saved".split()
print([step for step in expected if step not in actual])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
['approved']
```

<a id="local-07"></a>

## 07. 요소 대기와 전체 수명

한 동작을 기다리는 시간과 세션 수명을 밀리초 단위로 비교합니다. [07강으로 이동](../lessons/07-cleanup.md)

```bash
python3 - <<'PY'
wait_ms, ttl_seconds = 500, 180
print("wait_ms", wait_ms)
print("ttl_ms", ttl_seconds * 1000)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
wait_ms 500
ttl_ms 180000
```

<a id="local-08"></a>

## 08. 두 번 저장한 초안의 수

같은 내용을 두 번 저장해도 같은 키가 하나만 남습니다. [08강으로 이동](../lessons/08-return-draft.md)

```bash
python3 - <<'PY'
drafts = set()
for attempt in (1, 2):
    drafts.add(("B-102", "P2-v2", 16000))
    print(attempt, len(drafts))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 1
2 1
```
