-- 15-721 OLAP 내부 구조 코스 실습 데이터 (DuckDB). env.sh의 olap_data가 실행합니다.
-- 결과: $OLAP_WORK/olap.duckdb 의 테이블 4개 + $OLAP_WORK/data/*.parquet (ClickHouse가 같은 파일을 읽음)
-- 난수 대신 해시 함수로 값을 만들기 때문에 누가 몇 번 만들어도 같은 데이터가 나옵니다.
-- 열마다 hash(i + 서로 다른 큰 수)를 씁니다. hash(i, '이름')처럼 쓰면 열끼리 숨은 상관이 생깁니다(실측).
SET threads = 4;

CREATE OR REPLACE TABLE stores AS
SELECT i::INTEGER AS store_id,
       'city_' || lpad((i % 50)::VARCHAR, 2, '0') AS city,
       'region_' || ((i % 50) // 10)::VARCHAR AS region          -- 도시가 정해지면 지역도 정해짐(상관된 열)
FROM range(1, 201) t(i);

CREATE OR REPLACE TABLE products AS
SELECT i::INTEGER AS product_id,
       'cat_' || (i % 20)::VARCHAR AS category,
       round(5 + (hash(i) % 9500) / 100.0, 2) AS list_price
FROM range(1, 10001) t(i);

-- 사실(fact) 테이블 500만 행
CREATE OR REPLACE TABLE sales AS
SELECT i AS sale_id,
       DATE '2024-01-01' + (i * 731 // 5000000)::INTEGER AS sale_date,      -- 날짜 순으로 정렬된 채 들어감
       1 + (hash(i + 100000000) % 200)::INTEGER AS store_id,
       1 + (hash(i + 200000000) % 10000)::INTEGER AS product_id,
       1 + (hash(i + 300000000) % 5)::INTEGER AS qty,
       round((hash(i + 400000000) % 100000) / 100.0, 2) AS price,
       CASE WHEN hash(i + 500000000) % 100 < 95 THEN 'paid'
            WHEN hash(i + 500000000) % 100 < 98 THEN 'refund' ELSE 'cancel' END AS status,
       'https://shop.example.com/p/' || (1 + hash(i + 200000000) % 10000)::VARCHAR AS url
FROM range(5000000) t(i);

-- 그래프 간선(08강 삼각형 쿼리). 25명짜리 작은 '마을' 안은 촘촘하게(삼각형이 많음),
-- 여기에 인기 계정(hub) 200개로 몰리는 간선을 더해 이진 조인의 중간 결과가 부풀게 만듭니다.
CREATE OR REPLACE TABLE edges AS
SELECT DISTINCT least(a, b) AS src, greatest(a, b) AS dst FROM (
  SELECT ((i // 60) * 25 + hash(i + 600000000) % 25)::INTEGER AS a,
         ((i // 60) * 25 + hash(i + 700000000) % 25)::INTEGER AS b
  FROM range(300000) t(i)
  UNION ALL
  SELECT (hash(i + 800000000) % 125000)::INTEGER, (62500 + hash(i + 900000000) % 200)::INTEGER
  FROM range(30000) t(i)
) WHERE a <> b;

COPY stores   TO 'data/stores.parquet'   (FORMAT parquet);
COPY products TO 'data/products.parquet' (FORMAT parquet);
COPY sales    TO 'data/sales.parquet'    (FORMAT parquet, ROW_GROUP_SIZE 122880);
COPY edges    TO 'data/edges.parquet'    (FORMAT parquet);

SELECT 'stores' AS t, count(*) FROM stores UNION ALL SELECT 'products', count(*) FROM products
UNION ALL SELECT 'sales', count(*) FROM sales UNION ALL SELECT 'edges', count(*) FROM edges;
