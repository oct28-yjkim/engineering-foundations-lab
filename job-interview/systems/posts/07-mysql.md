# 07. 최신 주문 20건을 찾는데 몇 행을 읽었을까요?

**How many rows did MySQL read to return 20 orders?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · MySQL · EXPLAIN ANALYZE

전체 주문 1만 건 중 8천 건이 사용자 42의 주문입니다. 최근 주문 20건을 표시하는데 사용자를 찾는 인덱스가 있어도 느립니다. 같은 초에 생성된 주문이 있습니다.

User 42 owns 8,000 of 10,000 orders. Listing the latest 20 is slow despite a user index. Some orders share a timestamp.

**행 20개가 반환됐다는 사실만으로 20개를 읽었다고 말할 수 있을까요?**

**If the result contains 20 rows, did the database read just 20?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

**쿼리와 실행 계획 출력 요약 / Query and summarized plan output**

```text
SELECT id, created_at FROM orders
WHERE user_id = 42
ORDER BY created_at DESC, id DESC LIMIT 20;

BEFORE  Limit 20 ← Sort ← by_user lookup  actual rows=8000 loops=1
AFTER   Limit 20 ← latest covering lookup actual rows=20   loops=1
RARE    user_id=9001                      actual rows=1    loops=1
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

최상단 Limit 아래로 내려가 읽기 단계의 실제 행 수와 반복 횟수를 봅니다. 단일 인덱스는 사용자를 찾지만 최신순은 보장하지 않습니다. `(user_id, created_at DESC, id DESC)`는 같은 사용자의 주문을 원하는 순서로 제공합니다.

Read past the Limit node. Check actual rows and loops at the scan. The first index groups orders by user. The composite index also supplies the required order within that group.

기본 키 id를 마지막 정렬 조건으로 둬 시간이 같을 때도 순서를 고정합니다. 이 사례는 필요한 열을 모두 인덱스에서 읽는 커버링 인덱스(covering index)이기도 합니다.

The unique ID breaks timestamp ties. The second plan also uses a covering index because it contains all the requested fields.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 같은 주문을 반환하는 두 실행 계획의 읽기 비용을 비교합니다.

**Goal** Compare rows read by two plans that return the same orders.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/web.py mysql
```

[실습 SQL](../labs/orders.sql)은 임시 테이블을 만들고 두 계획에서 주문 번호 8000부터 7981까지 같은 순서를 확인합니다. 실행 시간은 환경마다 달라집니다. EXPLAIN ANALYZE는 쿼리를 실제로 실행하므로 전용 DB를 사용합니다.

The fixture creates a temporary table and verifies that both queries return IDs 8000 through 7981 in the same order. Timings vary. EXPLAIN ANALYZE executes the statement, so this exercise uses a disposable database.

추가 과제는 인덱스가 다른 두 테이블에 같은 주문 묶음을 넣고 쓰기 시간과 인덱스 크기를 비교하는 것입니다. 기본 실습의 조회 결과로 쓰기 비용을 추정하지 마세요.

As a follow-up, insert the same batch into two tables with different indexes. Measure write time and index size separately.

## 면접 후속 질문 / Interview follow-up

주문이 한 건인 사용자에게도 같은 이점이 있을까요?

Would a user with one order see the same benefit?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

그 사용자는 처음부터 후보가 한 건뿐입니다. 주문이 많은 사용자와 적은 사용자의 실행 계획과 지연을 따로 비교하겠습니다.

That user only has one candidate row. I’d compare plans and latency separately for users with large and small order histories.

</details>

[기존 실행 계획 실습 / Optimizer lab](../../../databases/mysql/lessons/04-optimizer-execution.md) · [MySQL EXPLAIN](https://dev.mysql.com/doc/refman/8.0/en/explain.html)

[이전 사건 / Previous case](06-php.md) · [다음 사건 / Next case](08-backlog.md) · [실행 기록 / Validation](../labs/validation.md)
