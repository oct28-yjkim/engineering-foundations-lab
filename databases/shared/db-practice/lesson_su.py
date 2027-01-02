"""PostgREST and a PostgreSQL read replica in an isolated local lab."""

from common import until
from lesson_pg import connect, one, primary, standby
from psycopg_pool import ConnectionPool

REST = (
    "postgrest/postgrest:v14.18@sha256:"
    "c7cd7e265a85b05248abf53f4473fcec7e327c282d0bd0cf60f1551996d09fcf"
)


def run(lab):
    primary(lab)
    with connect(lab) as p:
        p.execute(f"CREATE ROLE gateway LOGIN PASSWORD '{lab.pw}' NOINHERIT")
        p.execute("""
            CREATE ROLE shopper;
            GRANT shopper TO gateway;
            CREATE TABLE purchases(rid int PRIMARY KEY,tenant int,amount int);
            GRANT SELECT, INSERT ON purchases TO shopper;
            ALTER TABLE purchases ENABLE ROW LEVEL SECURITY;
            CREATE POLICY scope ON purchases TO shopper USING(tenant=1) WITH CHECK(tenant=1);
            INSERT INTO purchases VALUES (1,1,700),(2,2,900);
            CREATE FUNCTION buy(k int) RETURNS void LANGUAGE SQL AS $$
              INSERT INTO purchases VALUES(k,1,500) ON CONFLICT DO NOTHING $$;
        """)
    standby(lab)
    for db, name in [("p", "writeapi"), ("s", "readapi")]:
        lab.start(
            name,
            REST,
            [3000],
            {
                "PGRST_DB_URI": f"postgres://gateway:{lab.pw}@{db}:5432/postgres",
                "PGRST_DB_ANON_ROLE": "shopper",
                "PGRST_DB_POOL": "2",
                "PGRST_DB_CHANNEL_ENABLED": "false",
            },
        )

    def rows(api):
        return [r["rid"] for r in lab.api(api, 3000, "/purchases?select=rid&order=rid")]

    until(lambda: rows("readapi") == rows("writeapi") == [1])
    with connect(lab, "s") as s:
        one(s, "SELECT pg_wal_replay_pause()")
        until(lambda: one(s, "SELECT pg_get_wal_replay_pause_state()") == "paused")
        from concurrent.futures import ThreadPoolExecutor

        def buy(_):
            lab.api("writeapi", 3000, "/rpc/buy", {"k": 3}, expected=(200, 204))

        with ThreadPoolExecutor(max_workers=2) as clients:
            list(clients.map(buy, range(2)))
        denial = lab.api(
            "writeapi",
            3000,
            "/purchases",
            {"rid": 4, "tenant": 2, "amount": 20},
            expected=(401, 403),
        )
        assert denial["code"] == "42501"
        print("cross-tenant insert rejected", denial["code"])
        assert rows("readapi") == [1] and rows("writeapi") == [1, 3]
        one(s, "SELECT pg_wal_replay_resume()")
        until(lambda: rows("readapi") == [1, 3])
    with ConnectionPool(
        kwargs={
            "host": "127.0.0.1",
            "port": lab.ports["p", 5432],
            "user": "postgres",
            "password": lab.pw,
            "dbname": "postgres",
        },
        min_size=1,
        max_size=1,
        timeout=5,
    ) as pool:
        with pool.connection() as c:
            pid = one(c, "SELECT pg_backend_pid()")
            c.execute("SET LOCAL ROLE shopper")
            assert one(c, "SELECT count(*) FROM purchases") == 2
        with pool.connection() as c:
            assert one(c, "SELECT pg_backend_pid()") == pid
            assert one(c, "SELECT current_user") == "postgres"
            assert one(c, "SELECT sum(amount) FROM purchases") == 2100
    print(
        "PostgREST RLS writer=[1,3] lagged=[1] recovered=[1,3] RPC attempts=2 effects=1 pool PID reused"
    )
