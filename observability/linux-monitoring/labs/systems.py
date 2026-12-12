"""Systems Performance 심화 실습. 로컬 요청 실측과 교육용 CSV 해석을 분리한다."""
import argparse
import csv
import math
import mmap
from pathlib import Path
import resource
import tempfile
import zlib

import orders


def records(name):
    with Path(__file__).with_name(name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def uses(row):
    # 한 행은 10초 구간이다. *_us는 해당 구간의 증가분이다.
    cap = int(row["quota_us"]) / int(row["period_us"])
    busy = int(row["cpu_us"]) / (10_000_000 * cap)
    limited = int(row["limited"]) / int(row["periods"])
    pressure = int(row["cpu_some_us"]) / 10_000_000
    return cap, busy, limited, pressure


def use():
    r = records("windows.csv")[0]
    cap, busy, limited, pressure = uses(r)
    print(f"cpu={cap:.1f} cores used={busy:.0%} limited_periods={limited:.0%} "
          f"cpu_some={pressure:.1%}")
    print(f"memory={r['mem_mib']}/{r['limit_mib']} MiB memory_some_us={r['mem_some_us']} "
          f"oom_kill={r['oom_kill']} io_some_us={r['io_some_us']} rx_errors={r['rx_errors']}")


def clocks():
    for mode in ("normal", "A", "B"):
        connect, wall, cpu = orders.request(mode)
        print(f"{mode} connect_ms={connect:.3f} reply_ms={wall:.3f} cpu_ms={cpu:.3f} "
              f"gap_ms={wall - cpu:.3f} total=18000")


def stacks():
    # 교육용 등간격 CPU 표본. 한 줄은 루트부터 현재 함수까지의 경로와 횟수다.
    samples = [("request;serve;sum", 60), ("request;serve;encode", 15),
               ("request;serve", 5), ("request;send", 20)]
    for func in ("request", "serve", "sum", "encode", "send"):
        inclusive = sum(n for path, n in samples if func in path.split(";"))
        own = sum(n for path, n in samples if func == path.split(";")[-1])
        print(f"{func} inclusive={inclusive} self={own}")


def cache():
    payload = b"orders=3 total=18000\n" * 16384
    with tempfile.TemporaryFile(dir="/tmp") as f:
        f.write(payload)
        f.flush()
        # 두 번 모두 같은 매핑을 사용한다. 전역 캐시나 시스템 설정은 바꾸지 않는다.
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as view:
            for n in (1, 2):
                a = resource.getrusage(resource.RUSAGE_SELF)
                checksum = zlib.crc32(view)
                b = resource.getrusage(resource.RUSAGE_SELF)
                if checksum != zlib.crc32(payload):
                    raise ValueError("파일 내용 불일치")
                print(f"pass={n} bytes={len(view)} checksum=ok "
                      f"minor={b.ru_minflt - a.ru_minflt} major={b.ru_majflt - a.ru_majflt}")


def cloud():
    r = records("windows.csv")[0]
    cap, _, limited, _ = uses(r)
    print(f"guest_vcpus=4 service_cores={cap:.1f} steal={r['steal_pct']}% "
          f"limited_periods={limited:.0%}")
    print(f"rtt_ms={r['rtt_ms']} retrans={r['retrans']} rx_errors={r['rx_errors']}")


def ranked(values, percentile):
    """최근접 순위법. 1부터 세어 올림한 위치의 원소를 반환한다."""
    if not values or not 0 < percentile <= 100:
        raise ValueError("표본과 0 초과 100 이하의 백분위가 필요합니다.")
    return sorted(values)[math.ceil(len(values) * percentile / 100) - 1]


def bench():
    orders.request("normal")  # 예열 한 건은 집계에서 제외
    for delayed in (0, 1, 2, 0):
        samples = []
        for seq in range(1, 101):
            mode = "B" if seq in (37, 84)[:delayed] else "normal"
            _, wall, cpu = orders.request(mode)
            samples.append((wall, seq, cpu))
        p99, seq, cpu = ranked(samples, 99)
        print(f"delayed={delayed} ok=100/100 p50_ms={ranked(samples, 50)[0]:.3f} "
              f"p99_ms={p99:.3f} max_ms={max(samples)[0]:.3f} "
              f"p99_id={seq} paired_cpu_ms={cpu:.3f}")


def intervals(events, target):
    """배타적인 세 사건만 기록한 교육용 형식이다. 누락된 대기를 추측하지 않는다."""
    pending = []
    result = []
    last = -1
    for row in events:
        if int(row["tid"]) != target:
            continue
        t = int(row["time_ms"])
        expected = ("switch_out_sleep", "wakeup", "switch_in")[len(pending)]
        if t < last or row["event"] != expected:
            raise ValueError("시각 순서 또는 이벤트 짝 확인")
        last = t
        pending.append(t)
        if len(pending) == 3:
            start, wake, run = pending
            result.append((wake - start, run - wake))
            pending = []
    if pending or not result:
        raise ValueError("완전한 대기 구간 필요")
    return result


def sched():
    spans = intervals(records("events.csv"), 42)
    for sleep, queue in spans:
        print(f"tid=42 blocked_ms={sleep} runnable_ms={queue} off_cpu_ms={sleep + queue}")
    print(f"count={len(spans)} total_off_cpu_ms={sum(a + b for a, b in spans)}")


def case():
    for row in records("windows.csv"):
        cap, busy, limited, pressure = uses(row)
        slow = int(row["slow_count"])
        replies = [int(row["fast_ms"])] * (100 - slow) + [int(row["slow_ms"])] * slow
        print(f"{row['window']} cores={cap:.1f} used={busy:.0%} limited={limited:.0%} "
              f"some={pressure:.1%} p50_ms={ranked(replies, 50)} "
              f"p99_ms={ranked(replies, 99)} over_50ms={sum(x > 50 for x in replies)}")


if __name__ == "__main__":
    actions = {f.__name__: f for f in (use, clocks, stacks, cache, cloud, bench, sched, case)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    actions[parser.parse_args().action]()
