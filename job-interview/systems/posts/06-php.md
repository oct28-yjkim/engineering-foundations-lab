# 06. 왜 PHP 주문 화면만 느릴까요?

**Why is only the PHP order page slow?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · Nginx · PHP-FPM

표지 이미지는 바로 열립니다. 같은 게이트웨이를 거치는 PHP 주문 화면은 여섯 명이 동시에 접근하면 마지막 손님이 오래 기다립니다.

Book covers load immediately. When six people open the PHP order page together through the same gateway, the last customer waits.

**어디에서 요청이 줄을 서는지 어떻게 입증할까요?**

**How would you show where requests queue up?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
PHP-FPM    active    idle    listen queue
before          0       2               0
during          2       0               4
after           0       2               0
static GET = 200
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

PHP 프로세스 관리자(PHP-FPM)의 워커는 둘뿐이고 둘 다 요청을 처리 중입니다. 대기열은 워커를 기다리는 요청 수입니다. 정적 페이지 성공과 FPM 대기열 증가는 PHP 경로를 좁혀 주지만, 워커가 느린 이유까지 알려 주지는 않습니다.

Both PHP-FPM workers are busy. The listen queue counts requests waiting for a worker. A fast static response and a growing queue narrow the investigation to the PHP path. They do not identify what the workers are waiting for.

실제 환경에서는 느린 요청 로그(slow log)의 호출 위치를 DB 대기 및 외부 호출 시간과 대조합니다. 워커를 늘릴 때는 프로세스별 메모리와 DB 연결 예산도 계산합니다.

Compare slow request stack traces with database waits and downstream timings. Before adding workers, estimate memory per process and the database connection budget.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** PHP 대기 요청이 줄었는지 확인합니다.

**Goal** Check whether the PHP request queue drains.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/web.py php
```

[전용 풀 설정](../labs/pool.conf)은 워커를 두 개로 고정합니다. 1.5초씩 기다리는 요청 여섯 건을 보내고 별도 상태 포트로 관측합니다. 대기열 표본은 달라질 수 있습니다. 테스트 후 여섯 본문과 새 주문의 결과, 유휴 워커 두 개와 빈 대기열을 확인합니다.

The pool has two workers. Six requests each wait 1.5 seconds. A separate status listener samples the queue, so exact readings may vary. Check all six responses, a fresh order, two idle workers and an empty queue.

## 면접 후속 질문 / Interview follow-up

워커를 두 배로 늘리면 같은 지연이 다시 생길 수 있는 이유는 무엇일까요?

Why might doubling the worker count fail to fix the latency?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

DB 연결을 기다리고 있다면 추가 워커도 같은 곳에서 기다립니다. 느린 요청 하나를 추적한 뒤 같은 동시 접속 수로 다시 측정하겠습니다.

If the workers are waiting for database connections, new workers may queue at the same point. I’d trace one slow request and retest at the same concurrency.

</details>

[PHP-FPM 상태 지표 / Status metrics](https://www.php.net/manual/en/fpm.status.php) · [DB 연결 대기 / Database pool contention](../../../observability/distributed-performance/lessons/09-database.md)

[이전 사건 / Previous case](05-load.md) · [다음 사건 / Next case](07-mysql.md) · [실행 기록 / Validation](../labs/validation.md)
