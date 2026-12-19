#!/usr/bin/env python3
"""LDBC SNB Interactive 모양의 작은 소셜 그래프로 Neo4j 지연 분위수를 재는 LAB.

  python3 snb.py load --persons 10000 --knows 20 --posts 200000   # 그래프 생성
  python3 snb.py run  --n 300                                    # 질의 4종 × 무작위 파라미터 n회
  python3 snb.py run  --n 300 --drop-index                       # Person.id 인덱스 없이 같은 측정

LDBC 공식 데이터 생성기(Spark Datagen)와 공식 Cypher 구현은 README의 '공식 경로'를 봅니다.
여기의 질의는 공식 IS1·IC2·IC9·IC13을 이 작은 스키마(Person-KNOWS-Person, Post-HAS_CREATOR->Person)에 맞게 줄인 것입니다.
"""
import argparse
import datetime
import random
import time

from neo4j import GraphDatabase

URI = "bolt://127.0.0.1:7687"
AUTH = ("neo4j", "neo4jlab-password")

QUERIES = {
    # 기준선: DB 일을 거의 안 하는 질의. 드라이버·네트워크·트랜잭션 왕복 비용의 바닥값
    "NOOP": ("RETURN 1", 0),
    # IS1: 사람 프로필 한 건 (점 조회)
    "IS1": ("MATCH (p:Person {id: $a}) RETURN p.firstName, p.lastName, p.birthday", 1),
    # IC2: 친구들이 maxDate 이전에 쓴 최근 글 20개 (1홉 + 정렬)
    "IC2": ("""MATCH (:Person {id: $a})-[:KNOWS]-(f:Person)<-[:HAS_CREATOR]-(m:Post)
               WHERE m.creationDate < $maxDate
               RETURN f.id, m.id, m.creationDate ORDER BY m.creationDate DESC, m.id LIMIT 20""", 1),
    # IC9: 친구와 친구의 친구(2홉)가 쓴 최근 글 20개
    "IC9": ("""MATCH (:Person {id: $a})-[:KNOWS*1..2]-(f:Person)
               WITH DISTINCT f
               MATCH (f)<-[:HAS_CREATOR]-(m:Post) WHERE m.creationDate < $maxDate
               RETURN f.id, m.id, m.creationDate ORDER BY m.creationDate DESC, m.id LIMIT 20""", 1),
    # IC13: 두 사람 사이 최단 경로 길이
    "IC13": ("""MATCH (a:Person {id: $a}), (b:Person {id: $b})
                OPTIONAL MATCH p = shortestPath((a)-[:KNOWS*..10]-(b))
                RETURN CASE WHEN p IS NULL THEN -1 ELSE length(p) END AS len""", 2),
}


def load(drv, persons, knows, posts):
    with drv.session() as s:
        s.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 1000 ROWS").consume()
        s.run("CREATE INDEX person_id IF NOT EXISTS FOR (p:Person) ON (p.id)").consume()
        s.run("CREATE INDEX post_id IF NOT EXISTS FOR (m:Post) ON (m.id)").consume()
        s.run("CALL db.awaitIndexes()").consume()
        t = time.perf_counter()
        s.run("""UNWIND range(0, $n - 1) AS i
                 CALL (i) { CREATE (:Person {id: i, firstName: 'F' + toString(i % 997),
                            lastName: 'L' + toString(i % 1009), birthday: date('1970-01-01') + duration({days: i % 15000})}) }
                 IN TRANSACTIONS OF 10000 ROWS""", n=persons).consume()
        # 친구 관계: 번호가 작은 사람이 더 인기가 많도록 rand()^2로 치우치게 고릅니다(소셜 그래프의 허브 흉내)
        s.run("""UNWIND range(0, $n - 1) AS i
                 CALL (i) {
                   MATCH (a:Person {id: i})
                   UNWIND range(1, $k / 2) AS j
                   WITH a, toInteger($n * rand() * rand()) AS fid
                   MATCH (b:Person {id: fid}) WHERE b <> a
                   MERGE (a)-[:KNOWS]-(b)
                 } IN TRANSACTIONS OF 2000 ROWS""", n=persons, k=knows).consume()
        s.run("""UNWIND range(0, $m - 1) AS i
                 CALL (i) {
                   MATCH (p:Person {id: toInteger($n * rand())})
                   CREATE (:Post {id: i, creationDate: datetime('2020-01-01T00:00:00Z') + duration({minutes: toInteger(rand() * 1576800)})})-[:HAS_CREATOR]->(p)
                 } IN TRANSACTIONS OF 10000 ROWS""", n=persons, m=posts).consume()
        c = s.run("""MATCH (p:Person) WITH count(p) AS persons
                     MATCH ()-[k:KNOWS]->() WITH persons, count(k) AS knows
                     MATCH (m:Post) RETURN persons, knows, count(m) AS posts""").single()
        print(f"생성 {time.perf_counter() - t:.1f}s: Person {c['persons']:,} / KNOWS {c['knows']:,} / Post {c['posts']:,}")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * q))]


def run(drv, n, drop_index, seed):
    rnd = random.Random(seed)
    with drv.session() as s:
        if drop_index:
            s.run("DROP INDEX person_id IF EXISTS").consume()
        else:
            s.run("CREATE INDEX person_id IF NOT EXISTS FOR (p:Person) ON (p.id)").consume()
            s.run("CALL db.awaitIndexes()").consume()
        persons = s.run("MATCH (p:Person) RETURN count(p) AS c").single()["c"]
        print(f"Person.id 인덱스: {'없음' if drop_index else '있음'}, 질의마다 {n}회(앞 10% 워밍업 제외)")
        print(f"{'query':<6}{'p50_ms':>9}{'p95_ms':>9}{'p99_ms':>9}{'max_ms':>9}{'qps':>8}")
        for name, (cypher, nargs) in QUERIES.items():
            lat = []
            for i in range(n):
                params = {"a": rnd.randrange(persons), "b": rnd.randrange(persons),
                          "maxDate": datetime.datetime(2022, rnd.randint(1, 12), 1, tzinfo=datetime.timezone.utc)}
                t = time.perf_counter()
                s.run(cypher, params).consume()
                if i >= n // 10:
                    lat.append((time.perf_counter() - t) * 1000)
            print(f"{name:<6}{pct(lat, .5):>9.2f}{pct(lat, .95):>9.2f}{pct(lat, .99):>9.2f}{max(lat):>9.2f}{len(lat) / (sum(lat) / 1000):>8.0f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["load", "run"])
    ap.add_argument("--persons", type=int, default=10000)
    ap.add_argument("--knows", type=int, default=20, help="사람당 평균 친구 수(대략)")
    ap.add_argument("--posts", type=int, default=200000)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--drop-index", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    with GraphDatabase.driver(URI, auth=AUTH) as drv:
        if a.cmd == "load":
            load(drv, a.persons, a.knows, a.posts)
        else:
            run(drv, a.n, a.drop_index, a.seed)


if __name__ == "__main__":
    main()
