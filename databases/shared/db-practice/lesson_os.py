"""Compare an HTTP entry point with a coordinating node and the shards it selects."""

from common import measure, until


def run(lab):
    for name in ["east", "west", "coord"]:
        env = {
            "cluster.name": "orders",
            "node.name": name,
            "network.host": "0.0.0.0",
            "discovery.seed_hosts": "east,west",
            "OPENSEARCH_JAVA_OPTS": "-Xms512m -Xmx512m",
            "DISABLE_INSTALL_DEMO_CONFIG": "true",
            "DISABLE_SECURITY_PLUGIN": "true",
            "node.roles": "[]" if name == "coord" else "cluster_manager,data,ingest",
            "node.attr.zone": name,
        }
        if name != "coord":
            env["cluster.initial_cluster_manager_nodes"] = "east,west"
        lab.start(
            name,
            "opensearchproject/opensearch:3.9.0",
            [9200],
            env,
            opts=["--ulimit", "nofile=65536:65536", "--memory", "2g", "--cpus", "2"],
        )

    def api(path, obj=None, method=None, host="coord"):
        return lab.api(host, 9200, path, obj, method)

    until(lambda: api("/_cluster/health")["number_of_nodes"] == 3, 160)
    assert not api("/_nodes/_local")["nodes"].popitem()[1]["roles"]
    api(
        "/_cluster/settings",
        {
            "persistent": {
                "cluster.routing.allocation.awareness.attributes": "zone",
                "cluster.routing.allocation.awareness.force.zone.values": "east,west",
            }
        },
        "PUT",
    )
    api(
        "/_ingest/pipeline/price",
        {
            "processors": [{"convert": {"field": "price", "type": "integer"}}],
            "on_failure": [
                {"set": {"field": "_index", "value": "bad"}},
                {"set": {"field": "reason", "value": "invalid_price"}},
            ],
        },
        "PUT",
    )
    for idx in ["orders", "bad"]:
        api(
            "/" + idx,
            {"settings": {"number_of_shards": 2, "number_of_replicas": 1}},
            "PUT",
        )
    until(lambda: api("/_cluster/health/orders")["status"] == "green")
    for i in range(13):
        api(
            f"/orders/_doc/{i}?pipeline=price&routing=vip",
            {"price": "700" if i < 12 else "oops", "order": i},
            "PUT",
        )
    api("/orders,bad/_refresh", {})
    assert api("/bad/_doc/12?routing=vip")["_source"]["reason"] == "invalid_price"
    copies = api("/_cat/shards/orders?format=json&h=node,shard,prirep,state,docs")
    assert len(copies) == 4
    for shard in ["0", "1"]:
        assert {r["node"] for r in copies if r["shard"] == shard} == {"east", "west"}
    print("shard copies", copies)
    lab.proxy({6300: ["east:9200", "west:9200"]})

    def lookup(host, port, key):
        r = lab.api(
            host,
            port,
            "/orders/_search" + ("?routing=vip" if key else ""),
            {"size": 12, "track_total_hits": True, "query": {"match_all": {}}},
        )
        assert r["_shards"]["failed"] == 0 and not r["timed_out"]
        assert r["_shards"]["total"] == (1 if key else 2)
        assert {h["_source"]["order"] for h in r["hits"]["hits"]} == set(range(12))
        return r["_shards"]["total"]

    until(lambda: lookup("proxy", 6300, True))
    import json

    for name, port in [("east", 9200), ("proxy", 6300), ("coord", 9200)]:
        target = "bulk-" + name
        api(
            "/" + target,
            {"settings": {"number_of_shards": 2, "number_of_replicas": 1}},
            "PUT",
        )

        def send(i, host=name, port=port, target=target):
            data = []
            for j in range(8 * i, 8 * i + 8):
                data.extend(
                    [
                        json.dumps({"create": {"_id": str(j), "routing": "vip"}}),
                        json.dumps({"order": j, "price": 700}),
                    ]
                )
            res = lab.api(
                host, port, f"/{target}/_bulk", ("\n".join(data) + "\n").encode()
            )
            assert not res["errors"] and len(res["items"]) == 8
            assert all(row["create"]["status"] == 201 for row in res["items"])
            return host

        measure(name + " bulk", send, 5)
        api("/" + target + "/_refresh", {})
        result = api(
            "/" + target + "/_search", {"size": 40, "query": {"match_all": {}}}
        )
        assert {int(h["_id"]) for h in result["hits"]["hits"]} == set(range(40))
        shards = api("/_cat/shards/" + target + "?format=json&h=prirep,docs")
        assert sorted(int(s["docs"]) for s in shards if s["prirep"] == "p") == [0, 40]
        print(name, "bulk items 40 unique primary counts 0/40")
    for name, port in [("east", 9200), ("proxy", 6300), ("coord", 9200)]:
        measure(
            name + " all", lambda i, name=name, port=port: lookup(name, port, False), 20
        )
        measure(
            name + " vip", lambda i, name=name, port=port: lookup(name, port, True), 20
        )
    print("proxy backend TCP sessions including readiness", lab.sessions(6300))
    assert min(lab.sessions(6300).values()) >= 20
    # Both data nodes stay online. A policy change simulates an unavailable eligible zone.
    api("/orders/_settings", {"index.routing.allocation.exclude._name": "west"}, "PUT")
    # Existing copies may remain allocated until an alternative exists. Use a fresh index.
    api(
        "/trial",
        {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 1,
                "index.routing.allocation.require.zone": "east",
            }
        },
        "PUT",
    )
    until(lambda: api("/_cluster/health/trial")["status"] == "yellow")
    why = api(
        "/_cluster/allocation/explain", {"index": "trial", "shard": 0, "primary": False}
    )
    assert why["can_allocate"] == "no"
    for idx, key in [("trial", "require.zone"), ("orders", "exclude._name")]:
        api(f"/{idx}/_settings", {f"index.routing.allocation.{key}": None}, "PUT")
    until(lambda: api("/_cluster/health/trial,orders")["status"] == "green")
    api(
        "/_index_template/orders_v2",
        {
            "index_patterns": ["archive-*"],
            "template": {
                "settings": {"number_of_shards": 1, "number_of_replicas": 1},
                "mappings": {"properties": {"price": {"type": "long"}}},
            },
        },
        "PUT",
    )
    api("/archive-1", {}, "PUT")
    api("/_aliases", {"actions": [{"add": {"index": "orders", "alias": "live"}}]})
    result = api(
        "/_reindex?refresh=true",
        {"source": {"index": "orders"}, "dest": {"index": "archive-1"}},
    )
    assert result["created"] == 12 and not result["failures"]

    def swap(old, new):
        api(
            "/_aliases",
            {
                "actions": [
                    {"remove": {"index": old, "alias": "live"}},
                    {"add": {"index": new, "alias": "live"}},
                ]
            },
        )
        assert api("/live/_count")["count"] == 12 and list(api("/_alias/live")) == [new]

    swap("orders", "archive-1")
    swap("archive-1", "orders")
    print(
        "ingest=12 bad=1 all/vip=2/1 trial=yellow->green alias=orders->archive-1->orders"
    )
