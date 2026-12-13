# 부서별 급여 3위가 두 명이라면?

개발팀 네 명의 급여가 500, 450, 400, 400입니다. “상위 3명”을 뽑으라는 요청을 받으면 먼저 묻습니다.

> 정확히 세 명만 고를까요, 아니면 세 번째 급여와 같은 사람도 포함할까요?

## 테스트 데이터

아래 코드는 SQLite에서 순서대로 실행합니다. 각 행은 직원 한 명이고, 직원 번호는 중복되지 않습니다.

```sql
CREATE TABLE employee (
    id INTEGER PRIMARY KEY,
    team TEXT NOT NULL,
    salary INTEGER NOT NULL
);
INSERT INTO employee VALUES
    (1, '개발', 500), (2, '개발', 450),
    (3, '개발', 400), (4, '개발', 400),
    (5, '영업', 420), (6, '영업', 420);
```

## 부서마다 최대 세 명만 뽑기

`PARTITION BY team`은 부서가 바뀔 때 번호를 다시 매깁니다. `ROW_NUMBER`는 같은 급여에도 서로 다른 번호를 줍니다. 동점이면 직원 번호가 작은 사람을 먼저 고르기로 합니다.

```sql
WITH ranked AS (
    SELECT team, id, salary,
           ROW_NUMBER() OVER (
               PARTITION BY team ORDER BY salary DESC, id
           ) AS pos
    FROM employee
)
SELECT team, id, salary
FROM ranked
WHERE pos <= 3
ORDER BY team, salary DESC, id;
```

## 동점자까지 뽑기

세 번째 직원과 급여가 같은 사람도 포함하려면 `RANK`를 씁니다. 이때 순위 기준에 직원 번호를 넣으면 급여가 같아도 동점으로 처리되지 않습니다.

```sql
WITH ranked AS (
    SELECT team, id, salary,
           RANK() OVER (
               PARTITION BY team ORDER BY salary DESC
           ) AS pos
    FROM employee
)
SELECT team, id, salary
FROM ranked
WHERE pos <= 3
ORDER BY team, salary DESC, id;
```

## 결과 확인

| 조건 | 개발팀 직원 번호 | 영업팀 직원 번호 |
| --- | --- | --- |
| 최대 세 명 | 1, 2, 3 | 5, 6 |
| 3위 동점자 포함 | 1, 2, 3, 4 | 5, 6 |

직원이 둘인 영업팀은 두 쿼리 모두 두 명만 반환합니다. 정렬이 필요하면 전체 행이 n개일 때 보통 `O(n log n)`의 시간과 최대 `O(n)`의 임시 공간을 예상합니다. 실제 비용은 인덱스와 실행 계획에 따라 달라집니다.

## 면접에서 한 걸음 더

서로 다른 급여 세 종류를 뽑는다면 `DENSE_RANK`를 씁니다. 급여가 500, 500, 450, 400이면 `RANK`는 1, 1, 3, 4이고 `DENSE_RANK`는 1, 1, 2, 3입니다.

[SQLite 순위 함수](https://www.sqlite.org/windowfunctions.html) · [실행 계획 읽기](../../technical/posts/01-index.md) · [SQL Test](../README.md)
