#!/usr/bin/env python3
"""CS336 A1 축소판: 바이트 수준 BPE 토크나이저(학습·인코딩·디코딩).

과제 2절(BPE Tokenizer)의 요구사항을 그대로 따릅니다.
- GPT-2 사전 토큰화 정규식으로 단어를 먼저 자르고, 그 안에서만 병합
- <|endoftext|> 같은 특수 토큰은 학습·인코딩 모두에서 쪼개지 않음
- 동점이면 사전순으로 더 큰 바이트 쌍을 고름(과제 규칙)
- 병합할 때 바뀐 단어의 쌍 개수만 갱신해 빠르게 학습

사용 예(저장소 루트, env.sh를 source한 뒤):
  py ai-models/cs336/labs/a1/bpe.py train --input $CS336_DATA/a1/corpus.en --vocab-size 500 --out $CS336_WORK/bpe500.json
  py ai-models/cs336/labs/a1/bpe.py check-reference
  py ai-models/cs336/labs/a1/bpe.py encode-file --tok $CS336_WORK/ts.json --input ... --out ....npy
"""
import argparse
import collections
import json
import os
import sys
import time

import regex

PAT = regex.compile(r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+""")


def split_special(text, specials):
    """특수 토큰을 경계로 텍스트를 자릅니다. 특수 토큰 자체도 결과에 남깁니다."""
    if not specials:
        return [text]
    alt = "|".join(regex.escape(s) for s in sorted(specials, key=len, reverse=True))
    return [p for p in regex.split(f"({alt})", text) if p]


def pretokenize_counts(text, specials):
    counts = collections.Counter()
    for part in split_special(text, specials):
        if part in specials:
            continue
        for m in PAT.finditer(part):
            counts[m.group().encode("utf-8")] += 1
    return counts


def train_bpe(text, vocab_size, specials=("<|endoftext|>",)):
    specials = list(specials)
    vocab = {i: s.encode("utf-8") for i, s in enumerate(specials)}
    for b in range(256):
        vocab[len(vocab)] = bytes([b])
    byte_id = {vocab[i]: i for i in vocab}

    # 단어(사전 토큰) -> 빈도, 단어는 토큰 id 튜플로 표현
    words = {}
    for w, c in pretokenize_counts(text, specials).items():
        words[tuple(byte_id[bytes([b])] for b in w)] = c
    words = [[list(k), c] for k, c in words.items()]

    pair_count = collections.Counter()
    pair_where = collections.defaultdict(set)  # 쌍 -> 그 쌍이 들어 있는 단어 번호
    for wi, (toks, c) in enumerate(words):
        for a, b in zip(toks, toks[1:]):
            pair_count[(a, b)] += c
            pair_where[(a, b)].add(wi)

    merges = []
    while len(vocab) < vocab_size and pair_count:
        best = max(pair_count.items(), key=lambda kv: (kv[1], vocab[kv[0][0]], vocab[kv[0][1]]))[0]
        if pair_count[best] <= 0:
            break
        new_id = len(vocab)
        vocab[new_id] = vocab[best[0]] + vocab[best[1]]
        merges.append((vocab[best[0]], vocab[best[1]]))
        for wi in list(pair_where[best]):
            toks, c = words[wi]
            for a, b in zip(toks, toks[1:]):  # 옛 쌍 개수 빼기
                pair_count[(a, b)] -= c
                if pair_count[(a, b)] == 0:
                    del pair_count[(a, b)]
            out, i = [], 0
            while i < len(toks):
                if i + 1 < len(toks) and toks[i] == best[0] and toks[i + 1] == best[1]:
                    out.append(new_id)
                    i += 2
                else:
                    out.append(toks[i])
                    i += 1
            words[wi][0] = out
            for a, b in zip(out, out[1:]):  # 새 쌍 개수 더하기
                pair_count[(a, b)] += c
                pair_where[(a, b)].add(wi)
        pair_where.pop(best, None)
    return vocab, merges


class Tokenizer:
    def __init__(self, vocab, merges, specials=("<|endoftext|>",)):
        self.vocab = vocab
        self.id_of = {v: k for k, v in vocab.items()}
        self.rank = {m: i for i, m in enumerate(merges)}
        self.specials = [s for s in specials if s.encode("utf-8") in self.id_of]
        self.cache = {}

    def _encode_word(self, w):
        if w in self.cache:
            return self.cache[w]
        parts = [bytes([b]) for b in w]
        while len(parts) > 1:
            ranked = [(self.rank.get((parts[i], parts[i + 1]), 1 << 60), i) for i in range(len(parts) - 1)]
            r, i = min(ranked)
            if r == 1 << 60:
                break
            parts[i:i + 2] = [parts[i] + parts[i + 1]]
        ids = [self.id_of[p] for p in parts]
        self.cache[w] = ids
        return ids

    def encode(self, text):
        ids = []
        for part in split_special(text, self.specials):
            if part in self.specials:
                ids.append(self.id_of[part.encode("utf-8")])
                continue
            for m in PAT.finditer(part):
                ids.extend(self._encode_word(m.group().encode("utf-8")))
        return ids

    def decode(self, ids):
        return b"".join(self.vocab[i] for i in ids).decode("utf-8", errors="replace")

    def save(self, path):
        merges = sorted(self.rank, key=self.rank.get)
        json.dump({"vocab": {k: v.hex() for k, v in self.vocab.items()},
                   "merges": [[a.hex(), b.hex()] for a, b in merges],
                   "specials": self.specials}, open(path, "w"))

    @classmethod
    def load(cls, path):
        d = json.load(open(path))
        vocab = {int(k): bytes.fromhex(v) for k, v in d["vocab"].items()}
        merges = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in d["merges"]]
        return cls(vocab, merges, d["specials"])


def gpt2_byte_decoder():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


def cmd_train(a):
    text = open(a.input, encoding="utf-8").read()
    t0 = time.time()
    vocab, merges = train_bpe(text, a.vocab_size)
    dt = time.time() - t0
    Tokenizer(vocab, merges).save(a.out)
    longest = max((v for v in vocab.values() if v != b"<|endoftext|>"), key=len)
    print(f"입력 {len(text.encode()):,} 바이트 | 어휘 {len(vocab)}개 | 병합 {len(merges)}개 | 학습 {dt:.1f}초")
    print("처음 병합 5개:", [(x.decode(errors='replace'), y.decode(errors='replace')) for x, y in merges[:5]])
    print(f"가장 긴 일반 토큰: {longest!r} ({len(longest)}바이트)")
    print("저장:", a.out)


def cmd_check(a):
    data = os.environ["CS336_DATA"] + "/a1"
    text = open(f"{data}/corpus.en", encoding="utf-8").read()
    t0 = time.time()
    vocab, merges = train_bpe(text, 500)
    dt = time.time() - t0
    dec = gpt2_byte_decoder()
    to_b = lambda s: bytes(dec[ch] for ch in s)
    ref_merges = [tuple(to_b(t) for t in line.rstrip("\n").split(" ")) for line in open(f"{data}/ref-merges.txt", encoding="utf-8")]
    ref_vocab = {i: to_b(s) for s, i in json.load(open(f"{data}/ref-vocab.json", encoding="utf-8")).items()}
    ok_m = merges == ref_merges
    ok_v = set(vocab) == set(ref_vocab) and set(vocab.values()) == set(ref_vocab.values())
    print(f"corpus.en, 어휘 500 학습 {dt:.2f}초 (과제 테스트 기준 1.5초 이내)")
    print(f"병합 {len(merges)}개가 공식 정답과 {'일치' if ok_m else '불일치'}, 어휘 집합 {'일치' if ok_v else '불일치'}")
    tok = Tokenizer(vocab, merges)
    s = "Hello, 🌍! 你好!<|endoftext|> the quick brown fox"
    ids = tok.encode(s)
    print(f"왕복 검사: {tok.decode(ids) == s}  ({len(s.encode())}바이트 → {len(ids)}토큰)")
    sys.exit(0 if ok_m and ok_v else 1)


def cmd_encode(a):
    import numpy as np
    tok = Tokenizer.load(a.tok)
    text = open(a.input, encoding="utf-8").read()
    t0 = time.time()
    ids = tok.encode(text)
    dt = time.time() - t0
    np.save(a.out, np.array(ids, dtype=np.uint16))
    nb = len(text.encode())
    print(f"{nb:,} 바이트 → {len(ids):,} 토큰 | 압축률 {nb/len(ids):.2f} 바이트/토큰 | {nb/dt/1e6:.2f} MB/s | 저장 {a.out}")


def cmd_show(a):
    tok = Tokenizer.load(a.tok)
    ids = tok.encode(a.text)
    print("토큰 id:", ids)
    print("조각   :", [tok.vocab[i].decode("utf-8", errors="replace") for i in ids])
    print(f"압축률 : {len(a.text.encode())/len(ids):.2f} 바이트/토큰")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train"); t.add_argument("--input", required=True); t.add_argument("--vocab-size", type=int, default=1000); t.add_argument("--out", required=True)
    sub.add_parser("check-reference")
    e = sub.add_parser("encode-file"); e.add_argument("--tok", required=True); e.add_argument("--input", required=True); e.add_argument("--out", required=True)
    s = sub.add_parser("show"); s.add_argument("--tok", required=True); s.add_argument("--text", required=True)
    a = p.parse_args()
    {"train": cmd_train, "check-reference": cmd_check, "encode-file": cmd_encode, "show": cmd_show}[a.cmd](a)
