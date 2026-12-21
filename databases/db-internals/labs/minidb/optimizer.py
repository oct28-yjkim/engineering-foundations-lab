"""11강: 선택도 추정(히스토그램, 독립 가정)과 Selinger 동적 계획법 조인 순서."""
import itertools
import random


def cmd_hist(args):
    random.seed(3)
    vals = [min(99, int(random.expovariate(1 / 12))) for _ in range(10000)]   # 작은 값에 몰린 분포
    lo, hi = args.lo, args.hi
    truth = sum(lo <= v <= hi for v in vals)
    print(f"age 컬럼 {len(vals)}행(앞쪽에 몰린 분포), 조건 {lo} <= age <= {hi}, 실제 {truth}행")
    uniform = len(vals) * (hi - lo + 1) / 100
    print(f"  균등 가정(최소0·최대99만 앎): {uniform:.0f}행")
    width = 100 // args.buckets
    counts = [sum(b * width <= v < (b + 1) * width for v in vals) for b in range(args.buckets)]
    est = 0.0
    for b, c in enumerate(counts):
        a, z = b * width, (b + 1) * width - 1
        ov = max(0, min(z, hi) - max(a, lo) + 1)
        est += c * ov / width
    print(f"  등폭 히스토그램({args.buckets}개 버킷, 폭 {width}): {est:.0f}행  버킷 {counts}")
    s = sorted(vals)
    q = [s[len(s) * i // args.buckets] for i in range(args.buckets)] + [100]
    est2 = 0.0
    per = len(vals) / args.buckets
    for a, z in zip(q, q[1:]):
        if z <= a:
            if lo <= a <= hi:
                est2 += per
            continue
        ov = max(0, min(z - 1, hi) - max(a, lo) + 1)
        est2 += per * ov / (z - a)
    print(f"  등깊이 히스토그램(경계 {q[:-1]}): {est2:.0f}행")
    print("  어느 쪽도 정확하지 않음: 버킷 안은 균등하다고 가정하기 때문. 버킷이 많을수록 정확하지만 통계가 커짐")
    print("  같은 값이 많은 버킷은 경계가 겹침 -> 자주 나오는 값은 따로 저장(PostgreSQL most_common_vals)")


def cmd_indep(args):
    """독립 가정 오류: make='Honda' AND model='Accord'."""
    cars = [("Honda", "Accord")] * 300 + [("Honda", "Civic")] * 700 + [("Toyota", "Camry")] * 2000 + \
           [("Hyundai", "Sonata")] * 7000
    n = len(cars)
    p_make = sum(c[0] == "Honda" for c in cars) / n
    p_model = sum(c[1] == "Accord" for c in cars) / n
    truth = sum(c == ("Honda", "Accord") for c in cars)
    print(f"차량 {n}대. sel(make=Honda)={p_make:.2f}, sel(model=Accord)={p_model:.3f}")
    print(f"  독립 가정: {n} x {p_make:.2f} x {p_model:.3f} = {n * p_make * p_model:.0f}대")
    print(f"  실제: {truth}대 (Accord는 전부 Honda -> 상관관계). 추정이 {truth / (n * p_make * p_model):.0f}배 작음")
    print("  해결: 다중 컬럼 통계(PostgreSQL CREATE STATISTICS ... (dependencies))")


def cmd_selinger(args):
    """테이블 4개 조인 순서를 왼쪽 깊은 트리로 DP. 비용 = 중간 결과 행 수 합."""
    card = {"A": 1000, "B": 100, "C": 10000, "D": 50}
    sel = {frozenset("AB"): 0.01, frozenset("BC"): 0.001, frozenset("CD"): 0.02, frozenset("AD"): 0.05}

    def rows(s):
        r = 1.0
        for t in s:
            r *= card[t]
        for pair, f in sel.items():
            if pair <= s:
                r *= f
        for a, b in itertools.combinations(s, 2):
            if frozenset((a, b)) not in sel and len(s) == 2:
                return None                 # 카테시안 곱 금지
        return r

    best = {frozenset(t): (0.0, t) for t in card}
    for size in range(2, len(card) + 1):
        for combo in itertools.combinations(sorted(card), size):
            s = frozenset(combo)
            cands = []
            for t in combo:
                left = s - {t}
                if left not in best:
                    continue
                if not any(frozenset((t, x)) in sel for x in left):
                    continue                # 조인 조건 없는 결합은 건너뜀
                r = rows(s)
                if r is None:
                    continue
                cands.append((best[left][0] + r, f"({best[left][1]} ⋈ {t})"))
            if cands:
                best[s] = min(cands)
                print(f"  {''.join(combo):5} 최선 {best[s][1]:28} 누적 비용 {best[s][0]:>12,.0f}  (후보 {len(cands)}개)")
    full = frozenset(card)
    print(f"\n최종 계획 {best[full][1]}, 비용 {best[full][0]:,.0f}")
    worst = []
    for perm in itertools.permutations(card):
        cost, ok = 0.0, True
        for i in range(2, len(perm) + 1):
            r = rows(frozenset(perm[:i]))
            if r is None or not any(frozenset((perm[i - 1], x)) in sel for x in perm[:i - 1]):
                ok = False
                break
            cost += r
        if ok:
            worst.append((cost, "".join(perm)))
    worst.sort()
    print(f"왼쪽 깊은 순서 전수 {len(worst)}개 중 최선 {worst[0][1]} {worst[0][0]:,.0f}, 최악 {worst[-1][1]} {worst[-1][0]:,.0f}")
