"""Four ClickHouse servers and three Keeper voters. Data stays on an isolated bridge."""

import http.client

from common import docker, measure, until

IMAGE = "clickhouse/clickhouse-server:26.8.56.12"
NODES = ("a1", "a2", "b1", "b2")


def run(lab):
    voters = "".join(
        f"<server><id>{i}</id><hostname>k{i}</hostname><port>9234</port></server>"
        for i in range(1, 4)
    )
    clients = "".join(
        f"<node><host>k{i}</host><port>9181</port></node>" for i in range(1, 4)
    )
    for i in range(1, 4):
        keeper = f"""<clickhouse><listen_host>0.0.0.0</listen_host>
        <logger><level>warning</level><console>true</console></logger>
        <keeper_server><tcp_port>9181</tcp_port><server_id>{i}</server_id>
        <log_storage_path>/tmp/log</log_storage_path><snapshot_storage_path>/tmp/snap</snapshot_storage_path>
        <raft_configuration>{voters}</raft_configuration></keeper_server></clickhouse>"""
        lab.start(
            f"k{i}",
            IMAGE,
            opts=["--entrypoint", "bash", "--cpus", "1"],
            cmd=[
                "-ec",
                'echo "$1" >/tmp/k.xml; exec clickhouse keeper --config-file=/tmp/k.xml',
                "bash",
                keeper,
            ],
        )
    shards = ""
    for letter in "ab":
        replicas = "".join(
            f"<replica><host>{letter}{i}</host><port>9000</port></replica>"
            for i in (1, 2)
        )
        shards += f"<shard><internal_replication>true</internal_replication>{replicas}</shard>"
    extra = "".join(
        f"<shard><replica><host>{n}</host><port>9000</port></replica></shard>"
        for n in ("a1", "b1", "b2")
    )
    for node in NODES:
        conf = f"""<clickhouse><zookeeper>{clients}</zookeeper>
        <remote_servers><fleet>{shards}</fleet><expanded>{extra}</expanded></remote_servers>
        <macros><shard>{node[0]}</shard><replica>{node}</replica></macros>
        <distributed_ddl><path>/lab/ddl</path></distributed_ddl>
        <mark_cache_size>67108864</mark_cache_size>
        <max_server_memory_usage>1800000000</max_server_memory_usage></clickhouse>"""
        lab.start(
            node,
            IMAGE,
            [8123],
            {"CLICKHOUSE_SKIP_USER_SETUP": "1"},
            [
                "-ec",
                'echo "$1" >/etc/clickhouse-server/config.d/fleet.xml; exec /entrypoint.sh',
                "bash",
                conf,
            ],
            ["--entrypoint", "bash", "--cpus", "2", "--memory", "2300m"],
        )

    def sql(node, query, port=8123, options="distributed_ddl_task_timeout=45"):
        c = http.client.HTTPConnection("127.0.0.1", lab.ports[node, port], timeout=75)
        try:
            c.request("POST", "/?" + options, query)
            r = c.getresponse()
            s = r.read().decode().strip()
            if r.status != 200 or "DB::Exception" in s:
                raise RuntimeError(s[:950])
            return s
        finally:
            c.close()

    try:
        for n in NODES:
            until(
                lambda n=n: (
                    sql(n, "SELECT count() FROM system.clusters WHERE cluster='fleet'")
                    == "4"
                ),
                80,
            )
            until(
                lambda n=n: (
                    sql(n, "SELECT count() FROM system.zookeeper WHERE path='/'") != ""
                ),
                60,
            )
    except TimeoutError:
        for n in ["k1", "a1"]:
            print(docker("logs", "--tail", "5", lab.ids[n])[-420:])
        raise

    def ddl(query):
        rows = sql("a1", query).splitlines()
        assert len(rows) == 4 and all(r.split("\t")[2] == "0" for r in rows), rows

    ddl(
        "CREATE TABLE orders ON CLUSTER fleet (id UInt64, tenant UInt64, amount UInt64) "
        "ENGINE=ReplicatedMergeTree('/lab/{shard}/orders','{replica}') ORDER BY id"
    )
    ddl(
        "CREATE TABLE routed ON CLUSTER fleet AS orders ENGINE=Distributed(fleet,default,orders,tenant)"
    )
    ddl("ALTER TABLE orders ON CLUSTER fleet ADD COLUMN arrived UInt8 DEFAULT 1")
    for n in NODES:
        assert (
            sql(
                n,
                "SELECT count() FROM system.columns WHERE table='orders' AND name='arrived'",
            )
            == "1"
        )
    sql(
        "a1",
        "INSERT INTO routed SETTINGS distributed_foreground_insert=1,insert_quorum=2 "
        "SELECT number, if(number<9000,0,1), 10 FROM numbers(10000)",
    )

    def verify(expected):
        for n in NODES:
            until(
                lambda n=n: sql(n, "SELECT count() FROM orders") == str(expected[n[0]]),
                45,
            )
        s = sql("b2", "SELECT count(),uniqExact(id),sum(amount) FROM routed")
        total = sum(expected.values())
        assert s == f"{total}\t{total}\t{total * 10}", s
        print("shards", expected, "row/unique/sum", s)

    verify({"a": 9000, "b": 1000})
    for n in NODES:
        print(
            n,
            "bytes",
            sql(
                n,
                "SELECT sum(bytes_on_disk) FROM system.parts WHERE active AND table='orders'",
            ),
        )
    # Route to both shards, verify a distributed join and the per-shard work.
    query = (
        "SELECT tenant, count(), sum(amount) FROM routed GLOBAL INNER JOIN "
        "(SELECT number AS tenant FROM numbers(2)) AS dim USING (tenant) "
        "GROUP BY tenant ORDER BY tenant"
    )
    for threads in (1, 4):
        qid = f"join_{threads}"
        result = sql(
            "a1", query + f" SETTINGS max_threads={threads}", options="query_id=" + qid
        )
        observed = []
        for node in NODES:
            sql(node, "SYSTEM FLUSH LOGS")
            rows = sql(
                node,
                "SELECT is_initial_query,read_rows,query_duration_ms,memory_usage,"
                "ProfileEvents['NetworkSendBytes'],ProfileEvents['NetworkReceiveBytes'] "
                f"FROM system.query_log WHERE type='QueryFinish' AND initial_query_id='{qid}'",
            )
            for row in rows.splitlines():
                print(qid, node, "initial/read_rows/ms/memory/send/receive", row)
                observed.append(row.split("\t")[0])
        assert "1" in observed and "0" in observed, observed
        assert result == "0\t9000\t90000\n1\t1000\t10000", result
        print("GLOBAL JOIN threads", threads, "rows=9000/1000")
    lab.proxy({6200: [f"{name}:8123" for name in NODES]})
    until(lambda: sql("proxy", "SELECT 1", 6200) == "1")

    def read(i):
        return sql("proxy", "SELECT hostName()", 6200)

    assert len(measure("initiator", read, 12)) == 4
    lab.stop("a2")
    sql(
        "a1",
        "ALTER TABLE orders ON CLUSTER fleet ADD COLUMN late UInt8 DEFAULT 0",
        options="distributed_ddl_task_timeout=0",
    )

    def done():
        return int(
            sql(
                "a1",
                "SELECT count() FROM system.distributed_ddl_queue "
                "WHERE cluster='fleet' AND query LIKE '%ADD COLUMN%late%' AND status='Finished'",
            )
        )

    until(lambda: done() == 3, 45)
    lab.stop("k3")
    sql("a1", "INSERT INTO orders (id,tenant,amount) VALUES (10000,0,10)")
    lab.restart("k3")
    lab.restart("a2")
    until(lambda: done() == 4, 65)
    for n in NODES:
        assert (
            sql(
                n,
                "SELECT count() FROM system.columns WHERE table='orders' AND name='late'",
            )
            == "1"
        )
    print("delayed DDL finished=3->4, column late=4/4")
    verify({"a": 9001, "b": 1000})
    sql("a1", "SYSTEM STOP DISTRIBUTED SENDS routed")
    sql("a1", "INSERT INTO routed VALUES(10001,1,10)")
    assert (
        int(
            sql(
                "a1",
                "SELECT sum(data_files) FROM system.distribution_queue WHERE table='routed'",
            )
        )
        >= 1
    )
    assert sql("b1", "SELECT count() FROM orders WHERE id=10001") == "0"
    sql("a1", "SYSTEM START DISTRIBUTED SENDS routed")
    sql("a1", "SYSTEM FLUSH DISTRIBUTED routed")
    verify({"a": 9001, "b": 1001})
    print("DDL=4/4 Keeper 2/3 write OK; distribution queue held then flushed")
    # Reuse three hosts as one-copy shards in a separate layout. Quiesce the source.
    for n in ("a1", "b1", "b2"):
        sql(
            n,
            "CREATE TABLE next_orders (id UInt64, tenant UInt64, amount UInt64) ENGINE=MergeTree ORDER BY id",
        )
    sql(
        "a1",
        "CREATE TABLE next_all AS next_orders ENGINE=Distributed(expanded,default,next_orders,id)",
    )
    assert sql("a1", "SELECT count() FROM next_all") == "0"
    for condition in ("id>=10000", "id<10000"):
        sql(
            "a1",
            "INSERT INTO next_all SETTINGS distributed_foreground_insert=1 "
            f"SELECT id,tenant,amount FROM routed WHERE {condition}",
        )
        if condition == "id>=10000":
            assert sql("a1", "SELECT count() FROM next_all") == "2"
    assert (
        sql("a1", "SELECT count(), uniqExact(id), sum(amount) FROM next_all")
        == "10002\t10002\t100020"
    )
    assert (
        sql(
            "a1",
            "SELECT count() FROM (SELECT id,tenant,amount FROM routed EXCEPT "
            "SELECT id,tenant,amount FROM next_all)",
        )
        == "0"
    )
    counts = [
        int(sql(n, "SELECT count() FROM next_orders")) for n in ("a1", "b1", "b2")
    ]
    assert counts == [3334] * 3
    print("expanded layout empty->2->10002 rows", counts, "old route verified again")
    verify({"a": 9001, "b": 1001})
    # Force a coordination outage, and classify application state by ID after recovery.
    lab.stop("k3")
    lab.stop("k2")
    until(
        lambda: (
            sql("a1", "SELECT is_readonly FROM system.replicas WHERE table='orders'")
            == "1"
        ),
        85,
    )
    try:
        sql(
            "a1",
            "INSERT INTO orders (id,tenant,amount) SETTINGS insert_keeper_max_retries=0 "
            "VALUES (10002,0,10)",
        )
    except RuntimeError as error:
        assert any(
            word in str(error).lower()
            for word in ["readonly", "read-only", "keeper_exception"]
        ), error
        print("Keeper failure", str(error)[:115])
    else:
        raise AssertionError("write accepted after Keeper majority loss")
    lab.restart("k2")
    lab.restart("k3")
    until(
        lambda: (
            sql("a1", "SELECT is_readonly FROM system.replicas WHERE table='orders'")
            == "0"
        )
    )
    verify({"a": 9001, "b": 1001})
    assert sql("a1", "SELECT count() FROM routed WHERE id=10002") == "0"
    print("Keeper majority lost: write rejected; restored: rejected ID absent")
