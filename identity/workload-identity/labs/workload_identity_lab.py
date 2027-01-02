"""Policy predicates over already verified, fictitious claims. Never validates a token."""
import argparse

ISSUER = "https://token.actions.githubusercontent.com"
AUDIENCE = "sts.amazonaws.com"
SUBJECT = "repo:example/books:environment:production"


def trusted(claims):
    return all(claims.get(k) == v for k, v in (
        ("iss", ISSUER), ("aud", AUDIENCE), ("sub", SUBJECT)))


GRANTS = {
    ("delivery", "books", "patch", "deployments"),
    ("reader", "books", "get", "deployments"),
    ("delivery", "books", "get", "deployments"),
}


def allowed(role, namespace, verb, resource):
    return (role, namespace, verb, resource) in GRANTS


def session(minute, *, removed=5, expires=15, blocked=None):
    can_issue = minute < removed
    can_use = minute < expires and (blocked is None or minute < blocked)
    return can_issue, can_use


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["subject", "scope", "revoke"])
    p.add_argument("value")
    p.add_argument("--block-at", type=int)
    a = p.parse_args()
    if a.mode == "subject":
        claims = dict(iss=ISSUER, aud=AUDIENCE, sub="repo:example/books:environment:" + a.value)
        print(f"issue={trusted(claims)}")
    elif a.mode == "scope":
        for verb in ["get", "patch"]:
            print(f"{verb}={allowed('delivery', a.value, verb, 'deployments')}")
    else:
        minute = int(a.value)
        if minute < 0:
            p.error("minute must be nonnegative")
        issue, use = session(minute, blocked=a.block_at)
        print(f"new_session={issue} old_session={use}")


if __name__ == "__main__":
    main()
