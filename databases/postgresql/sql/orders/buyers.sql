-- pgbench supplies :client_id, zero-based. All buyers request one copy of BOOK.
\set round :round + 1
BEGIN ISOLATION LEVEL READ COMMITTED;
\if :race
  \if :stale
    SELECT available AS seen FROM stock WHERE sku = 'BOOK' \gset
  \endif
  SELECT meet(:clients);
\endif
INSERT INTO responses
SELECT place(7 + :client_id, CASE WHEN :round = 1 THEN 'B' ELSE 'B-' || :round::text END,
             1, :method, :seen);
COMMIT;
