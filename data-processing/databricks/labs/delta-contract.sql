-- Delta MERGE 계약 실습 — 02 강의 LAB 2-5. 합성 이벤트 6개, 단일 쓰기 주체 전제.
-- 로컬:        dsql --param lab_table=spark_catalog.tx.efl_dbx_orders_run01 < data-processing/databricks/labs/delta-contract.sql
-- Databricks:  SQL 편집기에서 매개변수 lab_table = <카탈로그>.<스키마>.efl_dbx_<실행이름> 으로 두고 구역별 실행
-- 기대 결과: 물리 행 3개(A v2 125, B v2 삭제 표시, C v1 50), 살아 있는 행 2개, 금액 합 175
-- assert_true는 성공하면 NULL, 실패하면 오류. 오류가 나면 다음 구역으로 가지 않습니다.

-- 1. 대상 이름 확인: 세 단계 이름이고 테이블 이름이 efl_dbx_로 시작해야 함
SELECT assert_true(
  coalesce(:lab_table RLIKE '^[A-Za-z_][A-Za-z0-9_]*[.][A-Za-z_][A-Za-z0-9_]*[.]efl_dbx_[A-Za-z0-9_]+$', false),
  'lab_table은 <카탈로그>.<스키마>.efl_dbx_<이름> 형식이어야 함'
) AS check_name;

-- 2. 들어온 이벤트(중복 a2 포함). 이미 있으면 새 세션에서 실행
CREATE TEMPORARY VIEW efl_dbx_incoming AS
SELECT * FROM VALUES
  ('A', 1L, 100L, false, 'a1'),
  ('A', 2L, 125L, false, 'a2'),
  ('A', 2L, 125L, false, 'a2'),
  ('B', 1L, 200L, false, 'b1'),
  ('B', 2L, CAST(NULL AS BIGINT), true, 'b2'),
  ('C', 1L, 50L, false, 'c1')
AS v(entity_id, entity_version, amount, is_deleted, event_id);

-- 3. 같은 (entity, version)에 내용이 다른 이벤트가 있으면 중단 — 최신 고르기 전에 검사
SELECT assert_true(count(*) = 0, '같은 entity/version에 내용이 다른 이벤트: 중단') AS check_conflict
FROM (
  SELECT entity_id, entity_version
  FROM efl_dbx_incoming
  GROUP BY entity_id, entity_version
  HAVING count(DISTINCT named_struct('amount', amount, 'deleted', is_deleted)) > 1
);

CREATE TEMPORARY VIEW efl_dbx_latest AS
SELECT entity_id, entity_version, amount, is_deleted, event_id
FROM (
  SELECT *, row_number() OVER (
    PARTITION BY entity_id ORDER BY entity_version DESC, event_id DESC
  ) AS winner
  FROM efl_dbx_incoming
)
WHERE winner = 1;

-- 4. 대상 테이블 생성. 이미 있으면 실패해야 정상(CREATE OR REPLACE로 바꾸지 말 것)
CREATE TABLE IDENTIFIER(:lab_table) (
  entity_id STRING NOT NULL,
  entity_version BIGINT NOT NULL,
  amount BIGINT,
  is_deleted BOOLEAN NOT NULL,
  last_event_id STRING NOT NULL
) USING DELTA;

-- 5. 재실행 구역: 이 검사 + MERGE + 7번 검사는 몇 번 다시 돌려도 결과가 같아야 함
SELECT assert_true(count(*) = 0, '같은 버전인데 대상과 원본 내용이 다름: 중단') AS check_equal_version
FROM IDENTIFIER(:lab_table) t
JOIN efl_dbx_latest s
  ON t.entity_id = s.entity_id AND t.entity_version = s.entity_version
WHERE NOT ((t.amount <=> s.amount) AND t.is_deleted = s.is_deleted);

MERGE INTO IDENTIFIER(:lab_table) t
USING efl_dbx_latest s
ON t.entity_id = s.entity_id
WHEN MATCHED AND s.entity_version > t.entity_version THEN
  UPDATE SET t.entity_version = s.entity_version, t.amount = s.amount,
    t.is_deleted = s.is_deleted, t.last_event_id = s.event_id
WHEN NOT MATCHED THEN
  INSERT (entity_id, entity_version, amount, is_deleted, last_event_id)
  VALUES (s.entity_id, s.entity_version, s.amount, s.is_deleted, s.event_id);

-- 6. 늦게 도착한 옛 버전(B v1)이 삭제 표시(B v2)를 되살리면 안 됨
MERGE INTO IDENTIFIER(:lab_table) t
USING (SELECT * FROM VALUES ('B', 1L, 200L, false, 'b1')
  AS v(entity_id, entity_version, amount, is_deleted, event_id)) s
ON t.entity_id = s.entity_id
WHEN MATCHED AND s.entity_version > t.entity_version THEN
  UPDATE SET t.entity_version = s.entity_version, t.amount = s.amount,
    t.is_deleted = s.is_deleted, t.last_event_id = s.event_id
WHEN NOT MATCHED THEN
  INSERT (entity_id, entity_version, amount, is_deleted, last_event_id)
  VALUES (s.entity_id, s.entity_version, s.amount, s.is_deleted, s.event_id);

-- 7. 독립 정답과 비교. EXCEPT ALL은 빠진 행·틀린 값·중복 행을 모두 잡음
WITH expected AS (
  SELECT * FROM VALUES
    ('A', 2L, 125L, false, 'a2'),
    ('B', 2L, CAST(NULL AS BIGINT), true, 'b2'),
    ('C', 1L, 50L, false, 'c1')
  AS v(entity_id, entity_version, amount, is_deleted, last_event_id)
), missing AS (
  SELECT * FROM expected
  EXCEPT ALL
  SELECT entity_id, entity_version, amount, is_deleted, last_event_id FROM IDENTIFIER(:lab_table)
), extra AS (
  SELECT entity_id, entity_version, amount, is_deleted, last_event_id FROM IDENTIFIER(:lab_table)
  EXCEPT ALL
  SELECT * FROM expected
)
SELECT assert_true(count(*) = 0, '행 단위 정답 불일치: 중단') AS check_rows
FROM (SELECT * FROM missing UNION ALL SELECT * FROM extra);

SELECT assert_true(count(*) = 2 AND sum(amount) = 175L, '살아 있는 행 집계 불일치: 중단') AS check_active
FROM IDENTIFIER(:lab_table)
WHERE NOT is_deleted;

SELECT entity_id, entity_version, amount, is_deleted, last_event_id
FROM IDENTIFIER(:lab_table)
ORDER BY entity_id;
