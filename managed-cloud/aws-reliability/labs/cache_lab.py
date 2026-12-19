"""같은 상품을 1만 번 조회한다. 캐시 적중률이 같으면 DB 조회 수도 같을까?

실행 방법은 python cache_lab.py 입니다. Python 3.9 이상, 추가 설치 없이 실행합니다.
SQLite 메모리 DB에서 실제 SELECT 횟수를 셉니다. 공유 캐시는 dict로,
앱 인스턴스별 진행 중인 작업 목록은 서로 다른 dict로 모형화합니다.
클라우드 네트워크, 처리 시간, ElastiCache 지표를 측정하는 실험은 아닙니다.
"""

import argparse
import asyncio
import sqlite3
from contextlib import closing


TOTAL = 10_000
BURST = 100
ITEM = "book"
PRICE = 5000


async def measure(db, group_count, burst):
    cache = {}
    # 0이면 요청을 합치지 않는다. 1 이상이면 앱별로 같은 키의 작업을 공유한다.
    in_flight = [{} for _ in range(group_count)]
    all_arrived = asyncio.Event()
    hits = misses = reads = 0

    def count_selects(sql):
        nonlocal reads
        if sql.startswith("SELECT"):
            reads += 1

    async def load(key):
        # 첫 결과가 돌아오기 전에 첫 묶음이 전부 도착한 조건을 매번 똑같이 만든다.
        await all_arrived.wait()
        price, = db.execute("SELECT price FROM product WHERE item = ?", (key,)).fetchone()
        cache[key] = price
        return price

    async def get_price(key, number):
        nonlocal hits, misses
        if key in cache:
            hits += 1
            return cache[key]

        misses += 1
        if misses == burst:
            all_arrived.set()
        if not group_count:
            return await load(key)

        pending = in_flight[number % group_count]
        if key in pending:
            return await pending[key]
        pending[key] = asyncio.create_task(load(key))
        try:
            return await pending[key]
        finally:
            del pending[key]

    db.set_trace_callback(count_selects)
    try:
        prices = await asyncio.gather(*(get_price(ITEM, i) for i in range(burst)))
        for i in range(burst, TOTAL):
            prices.append(await get_price(ITEM, i))
    finally:
        db.set_trace_callback(None)

    if prices != [PRICE] * TOTAL or misses != burst or hits + misses != TOTAL:
        raise AssertionError("반환한 가격 또는 캐시 조회 수가 예상과 다릅니다.")
    return hits, misses, reads



async def compare(burst):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE product (item TEXT PRIMARY KEY, price INTEGER)")
        db.execute("INSERT INTO product VALUES (?, ?)", (ITEM, PRICE))
        db.commit()
        return [await measure(db, groups, burst) for groups in (0, 1, 4)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--burst", type=int, default=BURST)
    args = parser.parse_args()
    if not 1 <= args.burst <= TOTAL:
        parser.error("burst must be 1..10000")
    results = asyncio.run(compare(args.burst))
    for name, (hits, misses, reads) in zip(("separate", "one-app", "four-apps"), results):
        print(f"{name} hit={hits} miss={misses} rate={hits / TOTAL:.2%} SELECT={reads}")
