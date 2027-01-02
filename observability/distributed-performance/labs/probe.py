"""docker compose exec -T api1 python - ACTION < probe.py"""
from collections import Counter
from http.client import HTTPConnection
import json
import statistics
import sys
import time
from urllib.parse import urlencode


def get(host, path, headers=None):
    conn = HTTPConnection(host, timeout=10)
    try:
        conn.request("GET", path, headers=headers or {})
        response = conn.getresponse()
        body = response.read()
        if response.status != 200:
            raise RuntimeError((host, path, response.status, body[:100]))
        return json.loads(body)
    finally:
        conn.close()


def request(case="normal", path="/order"):
    row = get("gateway:8080", path, {"X-Case": case})
    if (row["stock"], row["total"]) != (3, 18000):
        raise ValueError("order mismatch")
    return row


def incident():
    for case in ("normal", "pool", "both", "sql", "normal"):
        rows = [request(case) for _ in range(7)]
        # 같은 요청에서 각 시간을 비교하도록 중앙 순위의 행 자체를 고른다.
        r = sorted(rows, key=lambda v: v["elapsed_ms"])[3]
        print(case, r["instance"], "ok=7/7",
              " ".join(f"{k}={r[k]}" for k in ("elapsed_ms", "stock_ms", "payment_ms",
                                               "wait_ms", "sql_ms", "trace_id")))


def balance():
    for path in ("/order", "/skew", "/order"):
        hits = Counter(request(path=path)["instance"] for _ in range(30))
        print(path, " ".join(f"{i}={hits[i]}" for i in ("api1", "api2", "api3")))


def eventually(read):
    for attempt in range(25):
        try:
            return read()
        except (AssertionError, OSError, RuntimeError, KeyError, ValueError, IndexError):
            if attempt == 24:
                raise
            time.sleep(1)


def signals():
    order = request("pool")
    tid = order["trace_id"]
    print("trace_id=" + tid)

    def trace():
        data = get("tempo:3200", "/api/traces/" + tid, {"Accept": "application/json"})
        batches = data.get("batches", data.get("resourceSpans", []))
        spans = [span for batch in batches for scope in batch.get("scopeSpans", [])
                 for span in scope["spans"]]
        names = Counter(s["name"] for s in spans)
        assert names["GET /order"] == 3 and all(names[n] for n in
               ("GET stock", "GET payment", "pool.acquire", "db.query", "stock.read")), names
        return len(spans)

    def logs():
        params = urlencode({"query": '{service=~"orders|stock|payment"} |= "' + tid + '"',
                            "limit": 50})
        results = get("loki:3100", "/loki/api/v1/query_range?" + params)["data"]["result"]
        services = sorted({item["stream"]["service"] for item in results})
        assert services == ["orders", "payment", "stock"], services
        return ",".join(services)

    def metrics():
        q = 'sum(shop_request_seconds_count{role="orders",code="200"})'
        data = get("prometheus:9090", "/api/v1/query?" + urlencode({"query": q}))
        count = int(float(data["data"]["result"][0]["value"][1]))
        assert count > 0
        return count

    print("Tempo spans=" + str(eventually(trace)))
    print("Loki services=" + eventually(logs))
    print("Prometheus successful_orders=" + str(eventually(metrics)))


def queue():
    from kafka import KafkaConsumer, KafkaProducer, TopicPartition
    from kafka.admin import KafkaAdminClient, NewTopic
    from kafka.errors import TopicAlreadyExistsError
    broker = "kafka:9092"
    topic = "order-probe"
    admin = KafkaAdminClient(bootstrap_servers=broker)
    try:
        admin.create_topics([NewTopic(topic, num_partitions=1, replication_factor=1)])
    except TopicAlreadyExistsError:
        pass
    finally:
        admin.close()
    reader = KafkaConsumer(bootstrap_servers=broker, group_id="receipt-lab",
                           enable_auto_commit=False, consumer_timeout_ms=10000)
    writer = KafkaProducer(bootstrap_servers=broker, acks="all")
    p = TopicPartition(topic, 0)
    try:
        reader.assign([p])
        base = reader.end_offsets([p])[p]
        reader.seek(p, base)
        reader.commit()
        sent = []
        for _ in range(6):
            order = request()
            sent.append(order["trace_id"])
            writer.send(topic, json.dumps(order).encode(), partition=0).get(timeout=10)
        end = reader.end_offsets([p])[p]
        if end - base != len(sent):
            raise RuntimeError("다른 생산자가 기록했습니다. 실습을 한 번에 하나씩 실행하세요.")
        print("published=6 lag=" + str(end - reader.committed(p)))
        seen = []
        for n in (3, 6):
            while len(seen) < n:
                recs = reader.poll(timeout_ms=5000, max_records=n-len(seen)).get(p, [])
                if not recs:
                    raise TimeoutError("consumer stalled")
                seen.extend(json.loads(r.value)["trace_id"] for r in recs)
            if seen != sent[:n]:
                raise ValueError("receipt order mismatch")
            reader.commit()
            print(f"processed={n} lag={end-reader.committed(p)}")
    finally:
        writer.close(timeout=5)
        reader.close()


if __name__ == "__main__":
    if sys.argv[1] == "ready":
        print(eventually(request))
    else:
        {"incident": incident, "balance": balance, "signals": signals, "queue": queue}[sys.argv[1]]()
