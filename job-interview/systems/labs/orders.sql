CREATE TEMPORARY TABLE orders (
    id BIGINT PRIMARY KEY, user_id INT NOT NULL, created_at DATETIME NOT NULL,
    subtotal INT NOT NULL, KEY by_user(user_id)
) ENGINE=InnoDB;
SET SESSION cte_max_recursion_depth=11000;
INSERT INTO orders
WITH RECURSIVE seq(n) AS (
   SELECT 1 UNION ALL SELECT n+1 FROM seq WHERE n<10000
)
SELECT n, IF(n<=8000,42,n), TIMESTAMPADD(SECOND,n DIV 4,'2026-01-01'),18000
FROM seq;
SELECT 'BEFORE';
EXPLAIN ANALYZE SELECT id,created_at FROM orders
WHERE user_id=42 ORDER BY created_at DESC,id DESC LIMIT 20;
SELECT id FROM orders WHERE user_id=42 ORDER BY created_at DESC,id DESC LIMIT 20;
ALTER TABLE orders ADD INDEX latest(user_id,created_at DESC,id DESC);
SELECT 'AFTER';
EXPLAIN ANALYZE SELECT id,created_at FROM orders
WHERE user_id=42 ORDER BY created_at DESC,id DESC LIMIT 20;
SELECT id FROM orders WHERE user_id=42 ORDER BY created_at DESC,id DESC LIMIT 20;
SELECT 'RARE';
EXPLAIN ANALYZE SELECT id,created_at FROM orders
WHERE user_id=9001 ORDER BY created_at DESC,id DESC LIMIT 20;
