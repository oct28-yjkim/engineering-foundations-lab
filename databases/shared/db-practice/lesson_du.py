"""Export/import, stale file sets and a read-only client in a separate process."""

import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb


def run():
    with tempfile.TemporaryDirectory(prefix="orders-") as tmp:
        path = Path(tmp) / "base.duckdb"
        with duckdb.connect(str(path)) as db:
            db.execute("""
              CREATE SEQUENCE ids START 41;
              CREATE MACRO gross(price,qty) AS price*qty;
              CREATE TABLE sales(id BIGINT DEFAULT nextval('ids'),price INT,qty INT);
              INSERT INTO sales(price,qty) VALUES (700,2),(900,1);
              CREATE VIEW bills AS SELECT id,gross(price,qty) total FROM sales;
              CREATE INDEX by_id ON sales(id);
            """)
            db.execute(f"EXPORT DATABASE '{tmp}/dump' (FORMAT PARQUET)")
            old = Path(tmp) / "v1.parquet"
            new = Path(tmp) / "v2.parquet"
            db.execute(f"COPY bills TO '{old}' (FORMAT PARQUET)")
            db.execute("INSERT INTO sales(price,qty) VALUES (500,2)")
            partial = Path(tmp) / "pending"
            partial.mkdir()
            db.execute(
                f"COPY (SELECT * FROM bills WHERE id<43) TO '{partial}/a.parquet' (FORMAT PARQUET)"
            )
            pending = str(partial / "*.parquet")

            def manifest():
                return db.execute(
                    "SELECT count(*),sum(total) FROM read_parquet(?)", [pending]
                ).fetchone()

            assert manifest() == (2, 2300)
            db.execute(
                f"COPY (SELECT * FROM bills WHERE id=43) TO '{partial}/b.parquet' (FORMAT PARQUET)"
            )
            assert manifest() == (3, 3300)
            print("pending parts 1->2 rows 2->3 sum 2300->3300")
            db.execute(f"COPY bills TO '{new}' (FORMAT PARQUET)")

            def result(files):
                return db.execute(
                    "SELECT count(*),count(distinct id),sum(total) FROM read_parquet(?)",
                    [str(files)],
                ).fetchone()

            assert result(Path(tmp) / "*.parquet") == (5, 3, 5600)
            assert result(new) == (3, 3, 3300)
            print("wildcard=5/3/5600 pinned=3/3/3300")
        with duckdb.connect() as c:
            c.execute(f"IMPORT DATABASE '{tmp}/dump'")
            assert c.execute("SELECT sum(total) FROM bills").fetchone() == (2300,)
            assert c.execute("SELECT gross(9,3),nextval('ids')").fetchone() == (27, 43)
            print("restored total=2300 macro=27 next=43")
        with duckdb.connect(str(path), read_only=True) as c:
            cmd = "import sys,duckdb; print(duckdb.connect(sys.argv[1], read_only=True).execute('select count(*) from bills').fetchone()[0])"
            assert (
                subprocess.check_output(
                    [sys.executable, "-c", cmd, str(path)], text=True
                ).strip()
                == "3"
            )
            assert c.execute("SELECT count(*) FROM bills").fetchone() == (3,)
            print("read-only processes=2")
