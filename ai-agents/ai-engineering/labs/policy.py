"""Deterministic examples for the bookshop. All inputs are fictional."""
import json
from typing import NamedTuple


PURCHASES = {42: {"sale": True, "bought": 2}, 43: {"sale": False, "bought": 1}}


def validate(raw):
    """Validate the payload, then check its claims against the shop ledger."""
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return "syntax"
    schema = {"order": int, "sale": bool, "qty": int}
    if not isinstance(obj, dict) or set(obj) != set(schema):
        return "fields"
    # bool is a subclass of int in Python. Do not accept true as a quantity.
    if any(type(obj[k]) is not kind for k, kind in schema.items()):
        return "type"
    purchase = PURCHASES.get(obj["order"])
    if purchase is None:
        return "unknown-order"
    if obj["sale"] != purchase["sale"]:
        return "product"
    if not 1 <= obj["qty"] <= purchase["bought"]:
        return "quantity"
    return "ok"


# Costs are teaching units, not estimates for any model's tokenizer.
NOTES = {
    "sale": ("행사 상품 반품 기한 3일", 3),
    "old": ("서울 재고 어제 2개", 2),
    "chat": ("인사와 포장 이야기", 4),
    "live": ("서울 재고 오늘 7개", 2),
    "ask": ("반품 기한과 재고 질문", 2),
}


def select_context(budget, prioritize):
    order = ("ask", "sale", "live", "chat") if prioritize else reversed(NOTES)
    chosen = []
    for key in order:
        cost = NOTES[key][1]
        if cost <= budget:
            chosen.append(key)
            budget -= cost
        elif not prioritize:
            break
    return chosen


class Clause(NamedTuple):
    kind: str
    days: int
    text: str


RULES = {
    "P1": Clause("일반", 7, "일반 상품 반품 신청 기한 7일"),
    "P2": Clause("행사", 3, "행사 상품 반품 기한 3일"),
    "P3": Clause("배송", 2, "일반 택배 배송 기간 2일"),
}
QUESTION = "행사 상품 반품 신청 기한"


def chunks(width=None):
    if width is None:
        return [r.text for r in RULES.values()]
    if width < 1:
        raise ValueError("width must be positive")
    words = " ".join(r.text for r in RULES.values()).split()
    return [" ".join(words[i:i + width]) for i in range(0, len(words), width)]


def rank(limit, rerank=False):
    """Stable tie-break by document ID. The second stage only sees retained IDs."""
    if not 1 <= limit <= len(RULES):
        raise ValueError("bad candidate count")
    words = set(QUESTION.split())
    overlap = {k: len(words.intersection(c.text.split())) for k, c in RULES.items()}
    ids = sorted(RULES, key=lambda k: (-overlap[k], k))[:limit]
    if rerank:
        ids.sort(key=lambda k: RULES[k].kind not in words)
    return ids


def grade(ids, days, citation):
    # Gold labels for the one sale question, independent of the ranking policy.
    position = ids.index("P2") + 1 if "P2" in ids else 0
    support = citation in ids and citation == "P2" and days == RULES["P2"].days
    return (int(position > 0), 1 / position if position else 0.0,
            int(support), int(days == 3))
