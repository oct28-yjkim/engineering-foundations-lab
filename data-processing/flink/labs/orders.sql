SET 'execution.target' = 'local';
SET 'execution.runtime-mode' = 'batch';
SET 'parallelism.default' = '1';
SET 'sql-client.execution.result-mode' = 'tableau';

CREATE TEMPORARY VIEW orders AS
SELECT * FROM (VALUES
    (42, TIMESTAMP '2026-01-01 12:00:55.000', TIMESTAMP '2026-01-01 12:01:05.000'),
    (43, TIMESTAMP '2026-01-01 12:01:05.000', TIMESTAMP '2026-01-01 12:01:06.000')
) AS t(order_id, placed_at, handled_at);

SELECT 'event' AS clock_name, window_start, COUNT(*) AS orders_count
FROM TABLE(TUMBLE(TABLE orders, DESCRIPTOR(placed_at), INTERVAL '1' MINUTE))
GROUP BY window_start, window_end
UNION ALL
SELECT 'processing' AS clock_name, window_start, COUNT(*) AS orders_count
FROM TABLE(TUMBLE(TABLE orders, DESCRIPTOR(handled_at), INTERVAL '1' MINUTE))
GROUP BY window_start, window_end;
