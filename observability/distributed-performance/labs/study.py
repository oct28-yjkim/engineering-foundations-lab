"""실측은 orders.py, 나머지는 이 파일의 공개된 교육용 입력을 분석한다."""
import argparse
from collections import Counter
from math import ceil
import orders


def slo():
    # 응답 코드, 지연 ms, 건수. 한 요청당 한 행에만 속한다.
    rows = [(200, 50, 985), (200, 240, 10), (503, 5, 5)]
    total = sum(n for _, _, n in rows)
    good = sum(n for status, ms, n in rows if status == 200 and ms <= 200)
    budget = total - ceil(total * .99)
    print(f"good={good}/{total} sli={good/total:.1%} allowed_bad={budget} excess={total-good-budget}")


def red():
    # 인스턴스별 10초 구간. 요청 수, 실패 수, p99, CPU 초, 제한 주기 수.
    for name, n, failed, tail, cpu, limited in [
            ("a", 400, 1, 60, 4, 0), ("b", 400, 20, 310, 8, 27), ("c", 200, 0, 50, 2, 0)]:
        print(f"{name} rps={n/10:.0f} errors={failed/n:.2%} p99_ms={tail} "
              f"cpu_used={cpu/10:.0%} limited_periods={limited}/100")


def rank(values, pct=99):
    if not values or not 0 < pct <= 100:
        raise ValueError("invalid sample")
    return sorted(values)[ceil(len(values) * pct / 100) - 1]


def histogram():
    a, b = [20] * 990, [500] * 10
    print(f"avg_p99_ms={(rank(a)+rank(b))/2:.0f} global_p99_ms={rank(a+b)}")
    for limit in (20, 100, 500):
        print(f"le_ms={limit} count={sum(x<=limit for x in a+b)}")
    print("one_more_slow_p99_ms=" + str(rank(a[:-1] + b + [500])))


def spans():
    # 시각은 한 교육용 시계에서 잰 시작·종료 오프셋이다.
    for case, (stock, wait, sql) in [("X", (40, 80, 20)), ("Y", (40, 10, 90))]:
        end = 10 + max(stock, wait + sql)
        for label, start, stop in [("order", 0, end + 10), ("stock", 10, 10 + stock),
                                   ("payment", 10, 10 + wait + sql), ("pool", 10, 10 + wait),
                                   ("query", 10 + wait, 10 + wait + sql)]:
            print(f"{case} {label} start={start} end={stop} duration={stop-start}")


def path(stock, wait, sql):
    return 10 + max(stock, wait + sql) + 10


def critical():
    for name in ("base", "stock", "pool", "both"):
        stock, wait, sql = orders.CASES[name]
        last = "stock" if stock > wait + sql else "payment"
        print(f"{name} last={last} wall_ms={path(stock,wait,sql)}")


def tail():
    for n in (1, 10, 100, 500):
        print(f"calls={n} slow={1-.99**n:.1%}")


def balance():
    for label, ring in [("equal", "abc"), ("weighted", "aaaaaaaabc")]:
        counts = Counter(ring[i % len(ring)] for i in range(30))
        print(f"{label} a={counts['a']} b={counts['b']} c={counts['c']} peak={max(counts.values())/30:.0%}")


def pool():
    # 모든 요청이 동시에 도착. 각 연결은 한 번에 한 건을 처리한다.
    for slots in (1, 2, 4):
        waits = [(i // slots)*20 for i in range(5)]
        print(f"slots={slots} last_wait_ms={max(waits)} last_done_ms={max(waits)+20}")
    for replay in (1180, 1240):
        print(f"commit=1200 replay={replay} reached={replay>=1200}")


def lag():
    for p, end, committed, age in [(0, 100, 100, 0), (1, 160, 120, 2), (2, 31, 30, 90)]:
        print(f"partition={p} lag={end-committed} oldest_s={age}")


def retry():
    for layers in (1, 3, 5):
        print(f"layers={layers} max_leaf_calls={3**layers}")
    # 한 계층에서만 재시도. 남은 예산으로 한 번을 온전히 끝낼 수 있어야 한다.
    used = 0
    tries = 0
    for backoff in (0, 10, 20):
        if used + backoff + 70 > 180:
            break
        used += backoff + 70
        tries += 1
    print(f"attempts={tries} spent_ms={used} left_ms={180-used}")


def burst(capacity):
    q = drops = 0
    for incoming in (18, 18, 18, 2, 2, 2):
        rest = max(0, q+incoming-10)
        drops += max(0, rest-capacity)
        q = min(capacity, rest)
        yield q, drops


def pressure():
    for cap in (100, 10):
        rows = list(burst(cap))
        print(f"cap={cap} queue=" + ",".join(str(q) for q, _ in rows) +
              f" rejected={rows[-1][1]}")


def pods():
    for name, quota, usage, limited in [("a", 50000, 4, 30), ("b", 100000, 4, 0)]:
        cores = quota/100000
        print(f"pod={name} cpu={cores:.1f} used={usage/(10*cores):.0%} limited={limited}/100")


def scheduler():
    # (로컬 단조 시각 ms, 작업자 TID, 사건). 대상 요청은 TID 42의 [5, 120]에 있다.
    events = [(10, 42, "sleep"), (12, 77, "sleep"), (14, 77, "wake"),
              (17, 77, "run"), (80, 42, "wake"), (100, 42, "run")]
    asleep, ready, run = [t for t, tid, _ in events if tid == 42 and 5 <= t <= 120]
    print(f"tid=42 blocked_ms={ready-asleep} runqueue_ms={run-ready} off_cpu_ms={run-asleep}")


if __name__ == "__main__":
    actions = {fn.__name__: fn for fn in (slo, red, histogram, spans, critical, tail,
                                          balance, pool, lag, retry, pressure, pods, scheduler)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=[*actions, "start", "trace", "incident"])
    topic = parser.parse_args().topic
    if topic in actions:
        actions[topic]()
    else:
        orders.measure(topic)
