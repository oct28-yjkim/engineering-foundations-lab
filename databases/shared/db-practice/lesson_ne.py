"""Neo4j Community, explicit session bookmarks and two different candidate indexes."""

from common import until
from neo4j import READ_ACCESS, GraphDatabase


def run(lab):
    lab.start(
        "g",
        "neo4j:2026.10.2-community",
        [7687],
        {
            "NEO4J_AUTH": "neo4j/" + lab.pw,
            "NEO4J_server_memory_heap_max__size": "512m",
            "NEO4J_server_memory_heap_initial__size": "256m",
            "NEO4J_server_memory_pagecache_size": "128m",
        },
    )
    with GraphDatabase.driver(
        f"bolt://127.0.0.1:{lab.ports['g', 7687]}",
        auth=("neo4j", lab.pw),
        connection_timeout=3,
    ) as drv:
        until(lambda: drv.verify_connectivity() is None, 120)
        with drv.session(database="neo4j") as s:
            for stmt in [
                "CREATE CONSTRAINT sku FOR (p:Product) REQUIRE p.id IS UNIQUE",
                "CREATE FULLTEXT INDEX title FOR (p:Product) ON EACH [p.title]",
                (
                    "CREATE VECTOR INDEX similar FOR (p:Product) ON p.v OPTIONS "
                    "{indexConfig:{\u0060vector.dimensions\u0060:3,\u0060vector.similarity_function\u0060:'cosine'}}"
                ),
                "CALL db.awaitIndexes(60)",
            ]:
                s.run(stmt).consume()

            def save(tx):
                tx.run(
                    "UNWIND $items AS a MERGE (p:Product {id:a[0]}) SET p.title=a[1],p.v=a[2] "
                    "MERGE (c:Shop {id:a[3]}) MERGE (p)-[:SOLD_BY]->(c)",
                    items=[
                        [1, "red apple", [1.0, 0.0, 0.0], 1],
                        [2, "green apple", [0.8, 0.2, 0.0], 2],
                        [3, "blue mug", [0.0, 1.0, 0.0], 1],
                    ],
                ).consume()

            s.execute_write(save)
            s.execute_write(save)
            token = s.last_bookmarks()
            assert token.raw_values
        with drv.session(
            database="neo4j", bookmarks=token, default_access_mode=READ_ACCESS
        ) as r:

            def ids(sql):
                return sorted(x["id"] for x in r.run(sql))

            text = (
                "CYPHER 25 MATCH (p:Product) SEARCH p IN "
                "(FULLTEXT INDEX title FOR 'apple' LIMIT 3) RETURN p.id AS id"
            )
            vector = (
                "CYPHER 25 MATCH (p:Product) SEARCH p IN "
                "(VECTOR INDEX similar FOR [1.0,0.0,0.0] LIMIT 2) "
                "MATCH (p)-[:SOLD_BY]->(:Shop {id:1}) RETURN p.id AS id"
            )
            until(lambda: ids(text) == [1, 2] and ids(vector) == [1], 30)
            assert (
                r.run("MATCH ()-[r:SOLD_BY]->() RETURN count(r) AS n").single()["n"]
                == 3
            )
            print("bookmarked session, fulltext=[1,2] vector+shop=[1] relationships=3")
