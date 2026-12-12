#!/usr/bin/env python3
"""CS336 A4 축소판: 웹 데이터 정제 파이프라인(표준 라이브러리만 사용).

  extract  : HTML → 본문 텍스트(script·style·head 제거)
  pii      : 이메일·전화번호·IPv4를 |||EMAIL_ADDRESS||| 등으로 가림
  gopher   : 과제의 Gopher 규칙 4개로 품질 판정
  lmscore  : 목표 데이터(위키)로 만든 문자 3-gram 모델로 문서 점수(KenLM 방식의 축소판)
  linedup  : 여러 문서에 2번 이상 나온 줄을 지움(정확 중복 제거)
  minhash  : MinHash + LSH로 거의 같은 문서 찾기
  lsh      : 밴드 b, 행 r에서 Jaccard 유사도별 후보 확률 곡선
  mixing   : 데이터 섞는 비율에 따른 반복(epoch) 횟수

  py ai-models/cs336/labs/a4/datafilter.py gopher $CS336_DATA/a4/low_quality_cc.txt
"""
import argparse
import collections
import glob
import hashlib
import html.parser
import math
import os
import re
import unicodedata

DATA = os.environ.get("CS336_DATA", ".") + "/a4"


class _Text(html.parser.HTMLParser):
    SKIP = {"script", "style", "head", "noscript"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}

    def __init__(self):
        super().__init__(); self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP: self.skip += 1
        if tag in self.BLOCK: self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP: self.skip -= 1
        if tag in self.BLOCK: self.out.append("\n")

    def handle_data(self, d):
        if not self.skip: self.out.append(d)


def extract_text(html_str):
    p = _Text(); p.feed(html_str)
    lines = [" ".join(l.split()) for l in "".join(p.out).splitlines()]
    return "\n".join(l for l in lines if l)


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b")
IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")


def mask_pii(text):
    counts = {}
    for name, pat, tag in (("email", EMAIL, "|||EMAIL_ADDRESS|||"), ("phone", PHONE, "|||PHONE_NUMBER|||"), ("ip", IPV4, "|||IP_ADDRESS|||")):
        text, counts[name] = pat.subn(tag, text)
    return text, counts


def gopher(text):
    words = re.findall(r"\S+", text)
    lines = [l for l in text.splitlines() if l.strip()]
    n = len(words)
    mean_len = sum(len(w) for w in words) / max(n, 1)
    ellipsis = sum(l.rstrip().endswith(("...", "…")) for l in lines) / max(len(lines), 1)
    alpha = sum(any(c.isalpha() for c in w) for w in words) / max(n, 1)
    checks = {
        "단어 수 50~100,000": (50 <= n <= 100_000, n),
        "평균 단어 길이 3~10": (3 <= mean_len <= 10, round(mean_len, 2)),
        "말줄임 줄 비율 ≤30%": (ellipsis <= 0.3, round(ellipsis, 2)),
        "알파벳 포함 단어 ≥80%": (alpha >= 0.8, round(alpha, 2)),
    }
    return all(ok for ok, _ in checks.values()), checks


def normalize(text):
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def ngrams(text, n):
    w = normalize(text).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def h(s, seed):
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8, salt=seed.to_bytes(16, "little")).digest(), "little")


def minhash_sig(grams, k):
    return [min(h(g, seed) for g in grams) for seed in range(k)]


def jaccard(a, b):
    return len(a & b) / max(len(a | b), 1)


def char_lm(text, n=3):
    t = " " + normalize(text) + " "
    c = collections.Counter(t[i:i + n] for i in range(len(t) - n + 1))
    ctx = collections.Counter(t[i:i + n - 1] for i in range(len(t) - n + 2))
    return c, ctx, len(set(t))


def lm_perplexity(model, text, n=3):
    c, ctx, V = model
    t = " " + normalize(text) + " "
    lp = [math.log((c[t[i:i + n]] + 1) / (ctx[t[i:i + n - 1]] + V)) for i in range(len(t) - n + 1)]
    return math.exp(-sum(lp) / max(len(lp), 1))


def cmd_extract(a):
    print(extract_text(open(a.path, encoding="utf-8", errors="replace").read()))


def cmd_pii(a):
    t, c = mask_pii(a.text)
    print(t); print("가린 개수:", c)


def cmd_gopher(a):
    for path in a.paths:
        txt = open(path, encoding="utf-8", errors="replace").read()
        if path.endswith(".html"):
            txt = extract_text(txt)
        ok, checks = gopher(txt)
        print(f"{os.path.basename(path)}: {'통과' if ok else '탈락'}")
        for k, (good, v) in checks.items():
            print(f"   {'O' if good else 'X'} {k:22s} 값 {v}")


def cmd_lmscore(a):
    model = char_lm(open(f"{DATA}/high_quality_wiki.txt", encoding="utf-8").read())
    for path in a.paths:
        txt = open(path, encoding="utf-8", errors="replace").read()
        if path.endswith(".html"):
            txt = extract_text(txt)
        print(f"{os.path.basename(path):24s} 문자 3-gram 퍼플렉시티 {lm_perplexity(model, txt):6.2f}  (낮을수록 위키와 비슷)")


def cmd_linedup(a):
    paths = sorted(glob.glob(f"{DATA}/lines/*.txt"))
    count = collections.Counter()
    docs = {p: open(p, encoding="utf-8").read().splitlines() for p in paths}
    for lines in docs.values():
        count.update(hashlib.sha1(l.encode()).hexdigest() for l in lines)
    for p, lines in docs.items():
        kept = [l for l in lines if count[hashlib.sha1(l.encode()).hexdigest()] == 1]
        print(f"{os.path.basename(p)}: {len(lines)}줄 → {len(kept)}줄")
        for l in lines:
            mark = "  유지" if l in kept else "  삭제"
            print(f"   {mark} | {l[:70]}")


def cmd_minhash(a):
    paths = sorted(glob.glob(f"{DATA}/fuzzy/*.txt"))
    grams = {p: ngrams(open(p, encoding="utf-8").read(), a.ngram) for p in paths}
    sigs = {p: minhash_sig(g, a.hashes) for p, g in grams.items()}
    r = a.hashes // a.bands
    buckets = collections.defaultdict(set)
    for p, s in sigs.items():
        for b in range(a.bands):
            buckets[(b, tuple(s[b * r:(b + 1) * r]))].add(p)
    cand = {tuple(sorted(v)) for v in buckets.values() if len(v) > 1}
    pairs = {(x, y) for c in cand for i, x in enumerate(c) for y in c[i + 1:]}
    names = [os.path.basename(p) for p in paths]
    print(f"해시 {a.hashes}개 = 밴드 {a.bands} x 행 {r}, {a.ngram}-gram, 기준 Jaccard {a.threshold}")
    for i, x in enumerate(paths):
        for y in paths[i + 1:]:
            est = sum(u == v for u, v in zip(sigs[x], sigs[y])) / a.hashes
            true = jaccard(grams[x], grams[y])
            flag = "후보" if (x, y) in pairs else "-"
            dup = "중복 → 하나만 남김" if (x, y) in pairs and true >= a.threshold else ""
            print(f"{os.path.basename(x):22s} vs {os.path.basename(y):22s} MinHash 추정 {est:.2f} | 실제 {true:.2f} | LSH {flag} {dup}")


def cmd_lsh(a):
    r = a.hashes // a.bands
    print(f"밴드 b={a.bands}, 행 r={r}: P(후보) = 1 - (1 - s^r)^b, 문턱 ≈ (1/b)^(1/r) = {(1/a.bands)**(1/r):.3f}")
    for s in (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95):
        p = 1 - (1 - s ** r) ** a.bands
        print(f"  Jaccard {s:.2f} → {p:6.3f} {'#' * int(p * 40)}")


def cmd_mixing(a):
    tokens = {"웹(저품질)": 10e12, "고품질": 10e9}
    for p_hi in (0.5, 0.1, 0.01):
        ep_hi = p_hi * a.train_tokens / tokens["고품질"]
        ep_lo = (1 - p_hi) * a.train_tokens / tokens["웹(저품질)"]
        print(f"고품질 비율 {p_hi:4.0%}: 고품질 {ep_hi:6.1f}회 반복, 웹 {ep_lo:.2f}회 (학습 {a.train_tokens:.0e} 토큰)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("extract").add_argument("path")
    sub.add_parser("pii").add_argument("text")
    sub.add_parser("gopher").add_argument("paths", nargs="+")
    sub.add_parser("lmscore").add_argument("paths", nargs="+")
    sub.add_parser("linedup")
    m = sub.add_parser("minhash"); m.add_argument("--hashes", type=int, default=100); m.add_argument("--bands", type=int, default=10)
    m.add_argument("--ngram", type=int, default=5); m.add_argument("--threshold", type=float, default=0.8)
    l = sub.add_parser("lsh"); l.add_argument("--hashes", type=int, default=100); l.add_argument("--bands", type=int, default=10)
    x = sub.add_parser("mixing"); x.add_argument("--train-tokens", type=float, default=1e12)
    a = p.parse_args()
    globals()["cmd_" + a.cmd](a)
