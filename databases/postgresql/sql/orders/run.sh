#!/usr/bin/env bash
# Called inside the PostgreSQL lab container by pg_orders in labs/env.sh.
set -euo pipefail
usage() {
    echo 'pg_orders {ack|isolation|stock [buyers [copies]]|bench|capstone|all}' >&2
    exit 2
}
mode=${1:-all}
clients=${2:-10}
copies=${3:-1}
case "$mode" in
  stock)
    (( $# <= 3 )) || usage
    [[ "$clients" =~ ^[1-9][0-9]?$ && "$copies" =~ ^[1-9][0-9]?$ ]] || usage
    (( clients <= 30 && copies <= clients )) || usage ;;
  ack|isolation|bench|capstone|all) (( $# <= 1 )) || usage ;;
  *) usage ;;
esac
src=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d /tmp/efl_orders_XXXXXXXX)
cd "$work"
export LC_ALL=C PGUSER=lab PGHOST=/var/run/postgresql PGDATABASE=${work##*/}
export PGOPTIONS='-c search_path=capstone_pg,public -c statement_timeout=15000'
owned=()
cleanup() {
    local database
    for database in "${owned[@]}"; do
        dropdb --maintenance-db=lab --force "$database"
    done
    cd /
    if [[ "$work" == /tmp/efl_orders_???????? ]]; then rm -rf -- "$work"; fi
}
trap cleanup EXIT
fresh_database() {
    createdb --maintenance-db=lab -T template0 "$1"
    owned+=("$1")
}
query() { psql -XqAt -v ON_ERROR_STOP=1 "$@"; }
check() {
    if [[ "$2" != "$3" ]]; then
        printf 'FAIL %s expected=[%s] actual=[%s]\n' "$1" "$2" "$3" >&2
        exit 1
    fi
}
fresh_database "$PGDATABASE"
query -f "$src/schema.sql"

reset_case() {
    query -c "TRUNCATE attempts, outbox, orders, responses RESTART IDENTITY;
              ALTER SEQUENCE arrivals RESTART WITH 1;
              UPDATE stock SET available=$1 WHERE sku='BOOK'"
}
balance() {
    check "$1" "$2|$2|$3|$2|0" "$(query -c 'SELECT * FROM totals')"
}

ack() {
    reset_case 2
    # Same visible output. The second COMMIT succeeds but its output is suppressed.
    local a b
    a=$(psql -XAt -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
SELECT place(7, 'A', 1, 'conditional');
\q
SQL
)
    b=$(psql -XAt -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
SELECT place(7, 'B', 1, 'conditional');
\o /dev/null
COMMIT;
SQL
)
    check A $'BEGIN\ncreated' "$a"
    check B "$a" "$b"
    printf 'A=%s B=%s\n' "${a//$'\n'//}" "${b//$'\n'//}"
    balance before 1 1
    check before B "$(query -c 'SELECT request_id FROM orders')"
    query -c "SELECT 'before=' || request_id || ' stock=' || left_in_stock FROM orders CROSS JOIN totals"
    local trace
    trace=$(query <<'SQL'
SELECT 'A=' || place(7, 'A', 1, 'conditional');
SELECT 'B=' || place(7, 'B', 1, 'conditional');
SELECT 'B(qty=2)=' || place(7, 'B', 2, 'conditional');
SQL
)
    check retries $'A=created\nB=replay\nB(qty=2)=payload_mismatch' "$trace"
    echo "$trace"
    balance after 2 0
    check after A,B "$(query -c "SELECT string_agg(request_id, ',' ORDER BY request_id) FROM orders")"
    query -c "SELECT 'after=' || (SELECT string_agg(request_id, ',' ORDER BY request_id) FROM orders)
              || ' stock=' || left_in_stock || ' outbox=' || intents FROM totals"
}

# pgbench is run over the container socket. Failed transactions count as failures
# even when pgbench itself returns zero.
load_clients() {
    local clients=$1 rounds=$2 file=$3
    shift 3
    mkdir -p logs
    rm -f logs/transactions.*
    pgbench -n -j 1 -c "$clients" -t "$rounds" -l --log-prefix=logs/transactions \
        --exit-on-abort -f "$file" "$@" >bench.log 2>&1 || { cat bench.log >&2; exit 1; }
    if ! awk -v expected="$((clients * rounds))" \
        '$3 !~ /^[0-9]+$/ { bad=1 } END {exit (bad || NR != expected)}' logs/transactions.*; then
        cat bench.log >&2
        exit 1
    fi
}

isolation() {
    local level expected count attempts
    for level in 'READ COMMITTED' 'REPEATABLE READ' 'SERIALIZABLE'; do
        cat >duplicate.sql <<SQL
BEGIN ISOLATION LEVEL $level;
SELECT meet(2);
INSERT INTO orders(customer_id, request_id, sku, qty, amount)
VALUES (7, 'B', 'BOOK', 1, 700) ON CONFLICT DO NOTHING;
COMMIT;
SQL
        query -c 'ALTER TABLE orders DROP CONSTRAINT one_request'
        for expected in 2 1; do
            reset_case 2
            if ((expected == 1)); then
                query -c 'ALTER TABLE orders ADD CONSTRAINT one_request UNIQUE(customer_id, request_id)'
            fi
            load_clients 2 1 duplicate.sql --max-tries=5
            count=$(query -c 'SELECT count(*) FROM orders')
            check "$level" "$expected" "$count"
            attempts=$(query -c "SELECT pg_sequence_last_value('arrivals')")
            if ((expected == 2)); then
                printf '%s | without=%s' "$level" "$count"
            else
                printf ' with=%s retries=%d\n' "$count" "$((attempts - 2))"
            fi
        done
    done
    # The same request ID belongs to a different customer.
    check 'other customer' 2 "$(query -c "INSERT INTO orders(customer_id,request_id,sku,qty,amount)
        VALUES (8,'B','BOOK',1,700); SELECT count(*) FROM orders")"
    echo 'same request B, customers 7 and 8 | orders=2'
}

buyers() {
    local method=$1 clients=$2 rounds=$3 race=$4 stale=0
    if [[ "$method" == stale ]]; then stale=1; fi
    load_clients "$clients" "$rounds" "$src/buyers.sql" \
        -D "method='$method'" -D "clients=$clients" -D round=0 \
        -D "race=$race" -D "stale=$stale" -D seen=0
}
outcomes() {
    check responses "$1|$2|$3|0" "$(query -c "
        SELECT count(*) FILTER (WHERE outcome='created'), count(*) FILTER (WHERE outcome='sold_out'),
               count(*) FILTER (WHERE outcome='replay'),
               count(*) FILTER (WHERE outcome NOT IN ('created','sold_out','replay'))
        FROM responses")"
}
race() {
    local method accepted remaining
    for method in stale conditional locked; do
        reset_case "$copies"
        buyers "$method" "$clients" 1 1
        accepted=$copies
        remaining=0
        if [[ "$method" == stale ]]; then
            accepted=$clients
            remaining=$((copies-1))
        fi
        outcomes "$accepted" "$((clients-accepted))" 0
        balance "$method" "$accepted" "$remaining"
        query -c "SELECT '$method | created=' || orders || ' sold_out=' ||
                   (SELECT count(*) FROM responses WHERE outcome='sold_out') ||
                   ' stock=' || left_in_stock || ' excess=' || greatest(0, units - $copies) FROM totals"
    done
}

bench() {
    local clients method n tps
    for clients in "$@"; do
        n=$((clients * 20))
        for method in conditional locked; do
            reset_case "$clients"
            buyers "$method" "$clients" 1 0
            reset_case "$n"
            buyers "$method" "$clients" 20 0
            outcomes "$n" 0 0
            balance "$method" "$n" 0
            tps=$(awk '/^tps = .*without initial connection time/ {print $3}' bench.log)
            [[ -n "$tps" ]] || { cat bench.log >&2; exit 1; }
            printf '%s | clients=%d committed=%d tps=%.1f ' "$method" "$clients" "$n" "$tps"
            awk '{print $3}' logs/transactions.* | sort -n | awk '
                {x[NR]=$1}
                END {printf "p50_ms=%.3f p95_ms=%.3f\n",x[int((NR+1)/2)]/1000,x[int((95*NR+99)/100)]/1000}'
        done
    done
}
capstone() {
    reset_case 10
    buyers conditional 30 1 1
    outcomes 10 20 0
    balance first 10 0
    query -c "SELECT 'first | created=' || orders || ' sold_out=' ||
        (SELECT count(*) FROM responses WHERE outcome='sold_out') ||
        ' stock=' || left_in_stock || ' outbox=' || intents FROM totals"
    query -c 'TRUNCATE responses; ALTER SEQUENCE arrivals RESTART WITH 1'
    buyers conditional 30 1 1
    outcomes 0 20 10
    balance replay 10 0
    query -c "SELECT 'retry | created=' || count(*) FILTER (WHERE outcome='created') ||
        ' replay=' || count(*) FILTER (WHERE outcome='replay') ||
        ' sold_out=' || count(*) FILTER (WHERE outcome='sold_out') ||
        ' stock=' || (SELECT left_in_stock FROM totals) || ' outbox=' || (SELECT intents FROM totals) FROM responses"
    source "$src/payments.sh"
}

if [[ "$mode" == all || "$mode" == ack ]]; then ack; fi
if [[ "$mode" == all || "$mode" == isolation ]]; then isolation; fi
if [[ "$mode" == all || "$mode" == stock ]]; then race; fi
case "$mode" in
    stock) bench "$clients" ;;
    bench|all) bench 1 5 10 30 ;;
esac
if [[ "$mode" == all || "$mode" == capstone ]]; then capstone; fi
