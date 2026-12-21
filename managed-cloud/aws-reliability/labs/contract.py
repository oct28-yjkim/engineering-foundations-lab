"""An additive event change with a consumer-visible consequence."""
import argparse


def valid(event):
    # Unknown fields are allowed by the old consumer's wire contract.
    return (isinstance(event, dict) and
            all(type(event.get(key)) is int and event[key] > 0 for key in ("order", "qty")))


def ship(event, revised):
    if not valid(event):
        raise ValueError("invalid order")
    cancelled = event.get("cancelledQty", 0) if revised else 0
    if type(cancelled) is not int or not 0 <= cancelled <= event["qty"]:
        raise ValueError("invalid cancellation")
    return event["qty"] - cancelled


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--revised", action="store_true")
    revised = parser.parse_args().revised
    examples = [
        ("old", {"order": 42, "qty": 2}, 2),
        ("partial", {"order": 43, "qty": 2, "cancelledQty": 1}, 1),
        ("full", {"order": 44, "qty": 2, "cancelledQty": 2}, 0),
    ]
    for name, event, expected in examples:
        actual = ship(event, revised)
        print(f"{name} schema={valid(event)} ship={actual} expected={expected} match={actual == expected}")
