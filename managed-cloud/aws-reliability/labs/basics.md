# AWS 운영 심화 · 종이에 적은 답 확인하기

- **목적** · 본 실습에 앞서 작은 입력으로 계산을 검산합니다.
- **관련 강의** · [과정과 강의 목록](../README.md)
- **구조** · Bash에서 Python 한 번으로 실행합니다. 전체 실험은 각 강의의 구조 그림을 보세요.
- **제약** · 표준 라이브러리만 사용합니다. AWS 서비스에는 연결하지 않습니다.

<a id="local-23"></a>

## 23. 처음에 동시에 네 사람이 찾으면

한 앱에 네 명이 왔습니다. 먼저 네 번을 각각 조회한 경우와 같은 책끼리 묶은 경우를 비교합니다. [강의로 이동](../lessons/23-cache.md)

```bash
python3 - <<'PY'
requests = ["book", "book", "pen", "book"]
print("requests", len(requests), "keys", len(set(requests)))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
requests 4 keys 2
```

<a id="local-24"></a>

## 24. 한 초 뒤 남은 주문

매초 100건이 들어오고 120건이 나가는 과정을 세 번 반복합니다. [강의로 이동](../lessons/24-backlog.md)

```bash
python3 - <<'PY'
depth = 6000
for second in range(1, 4):
    depth = max(0, depth + 100 - 120)
    print(second, depth)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 5980
2 5960
3 5940
```

<a id="local-25"></a>

## 25. 어제와 오늘의 합계

한 파일에서 바뀐 마지막 줄이 합계에 미친 영향을 봅니다. [강의로 이동](../lessons/25-s3-versions.md)

```bash
python3 - <<'PY'
for version, last in [("v1", 10000), ("v2", 13000)]:
    print(version, sum([3000, 5000, last]))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
v1 18000
v2 21000
```

<a id="local-26"></a>

## 26. 한 주문에 생긴 두 사건

전달 기록과 이벤트의 수를 구분합니다. [강의로 이동](../lessons/26-outbox.md)

```bash
python3 - <<'PY'
deliveries = [(42,"E1"), (42,"E1"), (42,"E2")]
print("deliveries", len(deliveries))
print("events", len(set(deliveries)))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
deliveries 3
events 2
```

<a id="local-27"></a>

## 27. 겹치는 구간 빼기

접수 응답 시각인 80 대신 전송 시각인 60을 합산에 씁니다. [강의로 이동](../lessons/27-async-traces.md)

```bash
python3 - <<'PY'
send, receive, finish = 60, 4860, 5000
print(send, receive - send, finish - receive)
print("total", send + (receive - send) + (finish - receive))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
60 4800 140
total 5000
```

<a id="local-28"></a>

## 28. 순번과 대기 시간

한 건당 10밀리초가 걸리면 첫 세 건은 각각 언제 시작할까요? [강의로 이동](../lessons/28-fair-queues.md)

```bash
python3 - <<'PY'
for position in [1, 2, 3]:
    print(position, (position - 1) * 10)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 0
2 10
3 20
```

<a id="local-29"></a>

## 29. 두 번 쓴 0

[29강에서 이어서 실습하기](../lessons/29-stock.md)

```bash
python3 - <<'PY'
print('reserved + left', 2 + 0, 1 + 0)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
reserved + left 2 1
```

<a id="local-30"></a>

## 30. 한 번만 재고 복구하기

[30강에서 이어서 실습하기](../lessons/30-saga.md)

```bash
python3 - <<'PY'
pending = {42}
for order in [42, 42]:
    print('release', int(order in pending))
    pending.discard(order)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
release 1
release 0
```

<a id="local-31"></a>

## 31. 취소한 책 빼기

[31강에서 이어서 실습하기](../lessons/31-contract.md)

```bash
python3 - <<'PY'
for cancelled in [0, 1, 2]:
    print('ship', 2 - cancelled)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
ship 2
ship 1
ship 0
```

<a id="local-32"></a>

## 32. 큐 가시성의 권장값

[32강에서 이어서 실습하기](../lessons/32-cdk.md)

```bash
python3 - <<'PY'
for window in [0, 1]:
    print(6 * 10 + window)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
60
61
```
