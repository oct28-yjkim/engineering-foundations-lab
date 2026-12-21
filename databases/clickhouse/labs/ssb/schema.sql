-- SSB(Star Schema Benchmark) lineorder_flat: ClickHouse 공식 SSB 예제의 비정규화(조인 미리 펼침) 테이블과 같은 열 이름
-- https://clickhouse.com/docs/getting-started/example-datasets/star-schema
CREATE TABLE lineorder_flat
(
    LO_ORDERKEY      UInt32,
    LO_ORDERDATE     Date,
    LO_QUANTITY      UInt8,
    LO_DISCOUNT      UInt8,
    LO_EXTENDEDPRICE UInt32,
    LO_REVENUE       UInt32,
    LO_SUPPLYCOST    UInt32,
    C_CITY           LowCardinality(String),
    C_NATION         LowCardinality(String),
    C_REGION         LowCardinality(String),
    S_CITY           LowCardinality(String),
    S_NATION         LowCardinality(String),
    S_REGION         LowCardinality(String),
    P_MFGR           LowCardinality(String),
    P_CATEGORY       LowCardinality(String),
    P_BRAND          LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (LO_ORDERDATE, LO_ORDERKEY);
