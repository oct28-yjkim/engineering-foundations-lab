# Sourced by run.sh, with a separate, locally simulated provider database.
provider="${PGDATABASE}_pay"
copy="${PGDATABASE}_restore"
fresh_database "$provider"
fresh_database "$copy"

query -d "$provider" <<'SQL'
CREATE TABLE public.charges (
    receipt bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    policy text NOT NULL,
    provider_key text NOT NULL,
    payment_key text NOT NULL,
    amount int NOT NULL,
    UNIQUE (policy, provider_key)
);
SQL

# Stage every pending intent in its own local attempt log before the provider call.
send_batch() {
    query -v n="$1" <<'SQL'
INSERT INTO attempts(order_id, attempt)
SELECT order_id, :n FROM outbox WHERE receipt IS NULL;
\copy (SELECT payment_key, amount FROM outbox WHERE receipt IS NULL) TO 'intents.csv' CSV
SQL
    # Both policies see exactly the same input. The provider commits independently.
    query -d "$provider" -v n="$1" <<'SQL'
CREATE TEMP TABLE inbox (payment_key text PRIMARY KEY, amount int);
\copy inbox FROM 'intents.csv' CSV
INSERT INTO public.charges(policy, provider_key, payment_key, amount)
SELECT 'fresh', payment_key || '/' || :n, payment_key, amount FROM inbox
UNION ALL
SELECT 'stable', payment_key, payment_key, amount FROM inbox
ON CONFLICT (policy, provider_key) DO NOTHING;
SQL
}
send_batch 1
check first_charge '10|7000' "$(query -d "$provider" -c "SELECT count(*),sum(amount) FROM public.charges WHERE policy='stable'")"
check pending 10 "$(query -c 'SELECT count(*) FROM outbox WHERE receipt IS NULL')"
echo 'lost reply | pending=10 stable_charges=10 stable_won=7000'

# Stop before acknowledging any receipts. Only the order database is backed up.
pg_dump -Fc -f shop.dump "$PGDATABASE"
pg_restore --exit-on-error -d "$copy" shop.dump
export PGDATABASE="$copy"
balance restored 10 0
send_batch 2

summary=$(query -d "$provider" -c 'SELECT policy,count(*),sum(amount) FROM public.charges GROUP BY policy ORDER BY policy')
check charges $'fresh|20|14000\nstable|10|7000' "$summary"
echo "$summary"
# Only stable receipts are reconciled. Verify the key AND the amount.
query -d "$provider" <<'SQL'
\copy (SELECT payment_key, amount, receipt FROM public.charges WHERE policy='stable') TO 'receipts.csv' CSV
SQL
query <<'SQL'
BEGIN;
CREATE TEMP TABLE receipts(payment_key text PRIMARY KEY, amount int, receipt bigint UNIQUE);
\copy receipts FROM 'receipts.csv' CSV
UPDATE outbox b SET receipt = r.receipt FROM receipts r
WHERE b.payment_key = r.payment_key AND b.amount = r.amount AND b.receipt IS NULL;
UPDATE attempts a SET receipt = b.receipt FROM outbox b
WHERE a.order_id=b.order_id AND a.attempt=2;
COMMIT;
SQL
balance reconciled 10 0
check attempts '20|10|10' "$(query -c 'SELECT count(*), count(*) FILTER (WHERE attempt=1 AND receipt IS NULL),
    count(*) FILTER (WHERE attempt=2 AND receipt IS NOT NULL) FROM attempts')"
check settled '10|7000' "$(query -c 'SELECT count(receipt),sum(amount) FROM outbox')"
query -c "SELECT 'restored | orders=' || orders || ' stock=' || left_in_stock ||
          ' attempts=' || (SELECT count(*) FROM attempts) ||
          ' receipts=' || (SELECT count(receipt) FROM outbox) ||
          ' pending=' || (SELECT count(*) FROM outbox WHERE receipt IS NULL) FROM totals"
