# Amazon Connect 입문 · 한 조건씩 바꾸는 네 문제

- **목적**은 전화 한 통에서 어떤 설정이 결과를 바꾸는지 확인하는 것입니다.
- **관련 강의**는 [서점 고객센터 입문 4강](../README.md)입니다.
- **구조**는 Bash에서 Python 3를 한 번 실행하는 방식입니다. 저장소나 별도 패키지가 필요 없습니다.
- **제약**은 미리 정한 입력과 단순화한 규칙만 쓴다는 점입니다. [브라우저에서 연습하기](bookshop.html)도 가능합니다.

<a id="local-01"></a>

## 01. 오후 6시 정각은 언제일까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 오후 6시 정각은 언제일까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `17:59 open`부터 마지막 줄 `18:00 closed`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[전화 메뉴](../lessons/01-call.md)에서 마감 직전과 정각을 비교하세요. 18시까지 상담한다고 할 때 정각을 포함할지 미리 정해야 합니다. 서점은 정각에 마감합니다.

```bash
python3 - <<'PY'
for hour, minute in [(17, 59), (18, 0)]:
    print(f"{hour:02}:{minute:02}", "open" if 9 <= hour < 18 else "closed")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
17:59 open
18:00 closed
```

<a id="local-02"></a>

## 02. 몇 건을 더 받을 수 있을까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 몇 건을 더 받을 수 있을까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `0 offer`부터 마지막 줄 `2 wait`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[상담원 배정](../lessons/02-routing.md)에서 채팅 두 건까지 가능한 지수에게 진행 중인 채팅이 하나씩 늘어납니다. 세 번째 채팅은 언제 기다리게 될까요?

```bash
python3 - <<'PY'
limit = 2
for active in (0, 1, 2):
    print(active, "offer" if active < limit else "wait")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
0 offer
1 offer
2 wait
```

<a id="local-03"></a>

## 03. 함수가 응답하면 모두 성공일까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 함수가 응답하면 모두 성공일까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `3 days`부터 마지막 줄 `handoff`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[주문 조회](../lessons/03-lookup.md)에서 두 번째 응답에는 기한이 없습니다. 이 예제는 주문 권한 확인을 마친 상태에서 이번 행사의 유효한 반환값을 대조합니다.

```bash
python3 - <<'PY'
for reply in [{"status":"ok","days":"3"}, {"status":"unknown"}]:
    verified = reply.get("status") == "ok" and reply.get("days") == "3"
    print("3 days" if verified else "handoff")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
3 days
handoff
```

<a id="local-04"></a>

## 04. 메뉴를 줄일까요, 대기를 줄일까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 메뉴를 줄일까요, 대기를 줄일까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `30 + 20 = 50`부터 마지막 줄 `30 + 5 = 35`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[문의 기록](../lessons/04-record.md)에서 본 전화 A를 기준으로 한 구간씩 바꿉니다. 둘째 줄이 가장 짧은 이유를 첫째 줄과 비교하세요.

```bash
python3 - <<'PY'
for before, queue in [(30, 20), (10, 20), (30, 5)]:
    print(before, "+", queue, "=", before + queue)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
30 + 20 = 50
10 + 20 = 30
30 + 5 = 35
```
