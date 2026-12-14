"""GTID-gated reads, partition constraints and stored objects in disposable MySQL."""

import time

import pymysql
from common import measure, until


def scalar(db, sql, args=None):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()[0] if cur.description else cur.rowcount


def run(lab):
    def conn(name, port=3306):
        return pymysql.connect(
            host="127.0.0.1",
            port=lab.ports[name, port],
            user="root",
            password=lab.pw,
            autocommit=True,
            connect_timeout=4,
            read_timeout=20,
        )

    def ready(name):
        with conn(name) as c:
            return scalar(c, "SELECT 1")

    for i, name in enumerate(["src", "rep"], 1):
        lab.start(
            name,
            "mysql:8.4.11",
            [3306],
            {"MYSQL_ROOT_PASSWORD": lab.pw, "MYSQL_ROOT_HOST": "%"},
            [
                f"--server-id={i}",
                "--gtid-mode=ON",
                "--enforce-gtid-consistency=ON",
                "--event-scheduler=OFF",
                "--innodb-buffer-pool-size=128M",
            ],
        )
    until(lambda: ready("src") and ready("rep"), 160)
    from common import compare_keys

    with conn("src") as a, conn("rep") as b:
        for c in (a, b):
            scalar(c, "USE mysql")
        compare_keys(lambda i, q: scalar((a, b)[i], q))
    cfg = """[DEFAULT]
logging_folder=
runtime_folder=/tmp
data_folder=/tmp
[logger]
level=INFO
[routing:orders]
bind_address=0.0.0.0
bind_port=6101
destinations=src:3306
routing_strategy=first-available
[routing:reads]
bind_address=0.0.0.0
bind_port=6102
destinations=rep:3306
routing_strategy=first-available
[routing:compare]
bind_address=0.0.0.0
bind_port=6103
destinations=src:3306,rep:3306
routing_strategy=round-robin
"""
    image = (
        "container-registry.oracle.com/mysql/community-router@sha256:"
        "d704471c2bb78fa833790dc197959c004d09af5aa18f5f153ff40e7268f54043"
    )
    lab.start(
        "proxy",
        image,
        [6101, 6102, 6103],
        opts=["--entrypoint", "/bin/bash"],
        cmd=[
            "-ec",
            'echo "$1" >/tmp/router.conf; exec mysqlrouter -c /tmp/router.conf',
            "bash",
            cfg,
        ],
    )

    def query_id(i):
        with conn("proxy", 6103) as c:
            return scalar(c, "SELECT @@server_id")

    from common import docker

    try:
        until(lambda: query_id(0), 25)
    except TimeoutError:
        print(docker("logs", "--tail", "8", lab.ids["proxy"]))
        raise
    assert len(measure("new TCP", query_id, 12)) == 2
    with conn("proxy", 6103) as c:
        scalar(c, "START TRANSACTION READ ONLY")
        ids = {scalar(c, "SELECT @@server_id") for _ in range(12)}
        assert len(ids) == 1
        scalar(c, "COMMIT")
        print("one transaction server", ids)
    with conn("proxy", 6101) as p, conn("proxy", 6102) as s:
        scalar(p, "CREATE USER 'copy'@'%%' IDENTIFIED BY %s", (lab.pw,))
        scalar(p, "GRANT REPLICATION SLAVE ON *.* TO 'copy'@'%'")
        initial = scalar(s, "SELECT @@global.gtid_executed")
        scalar(
            s,
            "CHANGE REPLICATION SOURCE TO SOURCE_HOST='src',SOURCE_USER='copy',"
            "SOURCE_PASSWORD=%s,SOURCE_AUTO_POSITION=1,GET_SOURCE_PUBLIC_KEY=1",
            (lab.pw,),
        )
        scalar(s, "SET GLOBAL super_read_only=ON")
        scalar(s, "START REPLICA")

        def applied(seconds):
            g = scalar(p, "SELECT @@global.gtid_executed")
            return scalar(s, "SELECT WAIT_FOR_EXECUTED_GTID_SET(%s,%s)", (g, seconds))

        assert applied(40) == 0
        scalar(p, "CREATE DATABASE lab")
        scalar(p, "USE lab")
        for stmt in [
            (
                "CREATE TABLE ord (id INT AUTO_INCREMENT PRIMARY KEY, request_id INT UNIQUE,"
                " price INT, qty INT, total INT AS (price * qty) STORED)"
            ),
            (
                "CREATE TABLE history (id INT, ts INT, amount INT, PRIMARY KEY(ts,id)) "
                "PARTITION BY RANGE(ts) (PARTITION old VALUES LESS THAN(10), PARTITION recent VALUES LESS THAN MAXVALUE)"
            ),
            "CREATE FUNCTION charge(q INT,p INT) RETURNS INT DETERMINISTIC NO SQL RETURN q*p",
            (
                "CREATE TRIGGER logrow AFTER INSERT ON ord FOR EACH ROW "
                "INSERT INTO history VALUES (NEW.id,NEW.request_id,charge(NEW.qty,NEW.price))"
            ),
            "CREATE PROCEDURE addrow(IN rid INT) INSERT INTO ord(request_id,price,qty) VALUES(rid,700,2)",
            "CREATE TABLE ticks (id INT PRIMARY KEY)",
            "CREATE EVENT once_only ON SCHEDULE EVERY 1 SECOND DO INSERT IGNORE INTO ticks VALUES (1)",
            "CALL addrow(9)",
            "START TRANSACTION",
            "CALL addrow(11)",
            "ROLLBACK",
            "CALL addrow(10)",
        ]:
            scalar(p, stmt)
        assert scalar(p, "SELECT MAX(id) FROM ord") == 3
        assert scalar(p, "SELECT sum(total) FROM ord") == 2800
        assert scalar(p, "SELECT count(*) FROM history PARTITION(recent)") == 1
        assert scalar(p, "SELECT count(*) FROM history PARTITION(old)") == 1
        scalar(
            p,
            "ALTER TABLE history REORGANIZE PARTITION recent INTO "
            "(PARTITION mid VALUES LESS THAN(20),PARTITION recent VALUES LESS THAN MAXVALUE)",
        )
        assert scalar(p, "SELECT count(*) FROM history PARTITION(mid)") == 1
        scalar(p, "SET GLOBAL event_scheduler=ON")
        until(lambda: scalar(p, "SELECT count(*) FROM ticks") == 1, 15)
        scalar(p, "ALTER EVENT once_only DISABLE")
        assert applied(30) == 0
        assert scalar(s, "SELECT count(*) FROM lab.ticks") == 1
        print("MySQL ids=1,3 generated=2800 old/mid=1/1 event=1")
        scalar(s, "STOP REPLICA SQL_THREAD")
        scalar(p, "CALL addrow(12)")
        assert applied(1) == 1 and scalar(s, "SELECT count(*) FROM lab.ord") == 2
        assert scalar(p, "SELECT count(*) FROM ord") == 3
        scalar(s, "START REPLICA SQL_THREAD")
        assert applied(30) == 0 and scalar(s, "SELECT count(*) FROM lab.ord") == 3
        extra = scalar(
            s,
            "SELECT GTID_SUBTRACT(GTID_SUBTRACT(@@global.gtid_executed,%s),%s)",
            (initial, scalar(p, "SELECT @@global.gtid_executed")),
        )
        assert not extra, extra
        print("replica-only GTIDs since bootstrap=0")
        scalar(s, "STOP REPLICA")
    started = time.monotonic()
    lab.stop("src")
    try:
        with conn("proxy", 6101):
            raise AssertionError("old writer still reachable")
    except pymysql.err.OperationalError:
        pass
    with conn("proxy", 6102) as c:
        scalar(c, "SET GLOBAL super_read_only=OFF")
        scalar(c, "SET GLOBAL read_only=OFF")
        scalar(c, "USE lab")
        for _ in range(2):
            scalar(c, "INSERT IGNORE INTO ord(request_id,price,qty) VALUES(13,700,2)")
        assert scalar(c, "SELECT sum(amount) FROM history") == 5600
        assert scalar(c, "SELECT count(*) FROM ord") == 4
        assert scalar(c, "SELECT @@server_id") == 2
        print(
            "GTID timeout=1 resumed=0 writer=2 rows=4 total=5600 stop_to_verified_s",
            round(time.monotonic() - started, 3),
        )
