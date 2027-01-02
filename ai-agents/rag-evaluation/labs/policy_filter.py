"""Filter an intentionally misordered set of candidate policies."""
import argparse

POLICIES = [
    {"id": "P2-v1", "kind": "sale", "version": 1, "days": 7},
    {"id": "P1-v2", "kind": "general", "version": 2, "days": 7},
    {"id": "P2-v2", "kind": "sale", "version": 2, "days": 3},
]


def build_filter(kind, version=None):
    by_kind = {"equals": {"key": "kind", "value": kind}}
    if version is None:
        return by_kind
    if type(version) is not int or version < 1:
        raise ValueError("expected a positive policy version")
    return {"andAll": [by_kind, {"equals": {"key": "version", "value": version}}]}


def select(docs, rule):
    # Only the two forms built above are supported.
    terms = rule["andAll"] if "andAll" in rule else [rule]

    def matches(doc, term):
        expected = term["equals"]
        value = doc.get(expected["key"])
        return type(value) is type(expected["value"]) and value == expected["value"]

    return [doc for doc in docs if all(matches(doc, term) for term in terms)]


def decide(candidates):
    return f'{candidates[0]["days"]}d' if len(candidates) == 1 else "review"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", type=int)
    args = parser.parse_args()
    hits = select(POLICIES, build_filter("sale", args.version))
    ids = ",".join(row["id"] for row in hits) or "-"
    print(f"pool={len(POLICIES)} hits={ids} decision={decide(hits)}")
