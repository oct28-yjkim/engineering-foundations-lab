#!/usr/bin/env python3
"""03강 LAB 3-4: 체크포인트 전에 프로세스를 강제 종료하고 WAL로 복구되는지 확인합니다. 실행: cd ~/duckdb-lab && python3 crash.py"""
import os
import duckdb

con = duckdb.connect("shop.duckdb")
con.execute("SET wal_autocheckpoint = '1GB'")   # 자동 체크포인트가 일어나지 않게
con.execute("CREATE OR REPLACE TABLE crash_test AS SELECT range AS i FROM range(1000)")
con.execute("INSERT INTO crash_test VALUES (424242)")
print("WAL 크기(바이트):", os.path.getsize("shop.duckdb.wal"))
os._exit(1)   # 정상 종료(체크포인트) 없이 프로세스를 강제로 끝냄
