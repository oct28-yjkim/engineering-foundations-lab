-- DuckDB LAB 공통 데이터: 주문 100만 건, 고객 1,000명
-- 실행: duckdb shop.duckdb < setup.sql   (작업 폴더: ~/duckdb-lab)
SELECT setseed(0.42);

CREATE OR REPLACE TABLE customers AS
SELECT i AS customer_id,
       'cust_' || i AS name,
       ['basic', 'silver', 'gold'][(i % 3) + 1] AS grade
FROM range(1000) t(i);

CREATE OR REPLACE TABLE orders AS
SELECT i AS order_id,
       i % 1000 AS customer_id,
       DATE '2024-01-01' + (i % 730)::INT AS order_date,
       ['seoul', 'busan', 'incheon', 'daegu'][(i % 4) + 1] AS city,
       round(random() * 100000)::INT AS amount
FROM range(1000000) t(i);

CHECKPOINT;
SELECT count(*) AS orders, (SELECT count(*) FROM customers) AS customers FROM orders;
