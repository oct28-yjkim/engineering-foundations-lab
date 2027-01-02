"""Request-weighted SLO and recovery exercises with synthetic observations."""
import argparse
from fractions import Fraction


def burn(bad, total):
    if not 0 <= bad <= total:
        raise ValueError("invalid sample")
    return Fraction(1000 * bad, total) if total else None


def page(long, short):
    if None in (long, short):
        return "unknown"
    return "page" if min(long, short) > Fraction(144, 10) else "wait"


def reserve(zones, demand):
    # Identical units per second. Lose the largest failure domain.
    return sum(zones) - max(zones) - demand


def recovery(incident, last_write, checks, consecutive=3):
    if consecutive < 1 or last_write > incident:
        raise ValueError("invalid recovery inputs")
    streak = 0
    for minute, ok in checks:
        streak = streak + 1 if ok else 0
        if streak == consecutive:
            return minute - incident, incident - last_write
    return None, incident - last_write


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["alert", "zone", "restore"])
    p.add_argument("value", type=int)
    a = p.parse_args()
    v = a.value
    if v < 0:
        p.error("negative value")
    if a.mode == "alert":
        if v > 1000:
            p.error("at most 1000 errors")
        short = burn(v, 1000)
        long = burn(180 + v, 12000)
        print(f"hour={float(long):.2f} five_min={float(short):.2f} decision={page(long, short)}")
    elif a.mode == "zone":
        margin = reserve([100, 100, 100], v)
        print(f"margin={margin} decision={'hold' if margin < 0 else 'fits'}")
    else:
        rto, rpo = recovery(0, -v, [(1, True), (2, False), (3, True), (4, True), (5, True)])
        print(f"confirmed_min={rto} gap_min={rpo} resume={rto <= 6 and rpo <= 2}")


if __name__ == "__main__":
    main()
