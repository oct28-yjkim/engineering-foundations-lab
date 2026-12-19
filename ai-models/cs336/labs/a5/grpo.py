#!/usr/bin/env python3
"""CS336 A5 축소판: 검증 가능한 보상(RLVR)과 GRPO 계열 정책 경사.

  grade      : GSM8K 정답 채점 함수(<answer> 태그 → 숫자 비교)
  advantages : 같은 문제 그룹 안에서 보상을 정규화(GRPO=std, Dr.GRPO=없음, MaxRL=평균으로 나눔)
  lengthbias : 응답 길이로 손실을 나누면 생기는 길이 편향 계산
  train      : 한 자리 덧셈(a+b mod 10) 정책을 GRPO로 학습(CPU 수십 초)
  sft-mask   : SFT에서 프롬프트 토큰을 손실에서 빼는 마스크 확인

  py ai-models/cs336/labs/a5/grpo.py train --variant grpo
"""
import argparse
import json
import os
import re

import torch
import torch.nn as nn

DATA = os.environ.get("CS336_DATA", ".") + "/a5"


def gsm8k_answer(solution):
    return solution.split("####")[-1].strip().replace(",", "")


def extract_answer(response):
    m = re.search(r"<answer>(.*?)</answer>", response, re.S)
    if not m:
        return None  # 형식 위반
    nums = re.findall(r"-?\d+(?:\.\d+)?", m.group(1).replace(",", ""))
    return nums[-1] if nums else None


def grade(response, gold):
    """반환: (형식 보상, 정답 보상). 과제처럼 형식이 틀리면 정답도 0."""
    ans = extract_answer(response)
    if ans is None:
        return 0.0, 0.0
    try:
        return 1.0, float(abs(float(ans) - float(gold)) < 1e-6)
    except ValueError:
        return 1.0, 0.0


def group_normalize(rewards, group_size, baseline="mean", normalizer="std", eps=1e-6):
    r = rewards.view(-1, group_size)
    mu, sd = r.mean(1, keepdim=True), r.std(1, keepdim=True)
    adv = r - mu if baseline == "mean" else r.clone()
    if normalizer == "std":
        adv = adv / (sd + eps)
    elif normalizer == "mean":
        adv = adv / (mu + eps)
    return adv.view(-1)


VARIANTS = {  # 이름: (baseline, normalizer)
    "grpo": ("mean", "std"), "drgrpo": ("mean", "none"), "maxrl": ("mean", "mean"), "reinforce": ("none", "none"),
}


def cmd_grade(a):
    rows = [json.loads(l) for l in open(f"{DATA}/gsm8k_test.jsonl")][:3]
    for r in rows:
        gold = gsm8k_answer(r["answer"])
        print(f"문제: {r['question'][:70]}... 정답 {gold}")
        for resp in (f"계산하면 ... <answer>{gold}</answer>", f"정답은 {gold}입니다", "<answer>42</answer>"):
            print(f"   {resp[:32]:34s} → 형식·정답 보상 {grade(resp, gold)}")
    print(f"GSM8K 테스트 문제 수: {sum(1 for _ in open(f'{DATA}/gsm8k_test.jsonl'))}")


def cmd_advantages(a):
    groups = {"쉬운 문제(8개 중 7개 정답)": [1, 1, 1, 1, 1, 1, 1, 0], "어려운 문제(8개 중 1개 정답)": [0, 0, 0, 0, 0, 0, 0, 1],
              "전부 정답": [1] * 8}
    for name, g in groups.items():
        r = torch.tensor(g, dtype=torch.float)
        print(name)
        for v, (b, n) in VARIANTS.items():
            adv = group_normalize(r, 8, b, n)
            print(f"   {v:9s} 정답 이득 {adv[r == 1][0].item() if (r == 1).any() else float('nan'):6.2f} | "
                  f"오답 이득 {adv[r == 0][0].item() if (r == 0).any() else float('nan'):6.2f}")
    print("전부 정답(또는 전부 오답)인 그룹은 baseline을 빼면 이득이 0 → 배울 신호 없음. 그래서 난이도 필터링을 함.")


def cmd_lengthbias(a):
    print("이득 A가 같은 응답 두 개, 길이만 다를 때 토큰 하나가 받는 기울기 가중치")
    for adv in (+1.0, -1.0):
        for L in (20, 200):
            per_seq = adv / L       # GRPO 원래 식: 응답 길이로 나눔
            const = adv / a.max_len  # Dr.GRPO: 상수(최대 길이)로 나눔
            print(f"  A={adv:+.0f}, 길이 {L:3d}: 길이 정규화 {per_seq:+.4f} | 상수 정규화 {const:+.4f}")
    print("길이로 나누면 틀린(A<0) 긴 응답은 토큰당 벌이 작아져 → 틀릴수록 길게 쓰는 쪽으로 밀림(Dr.GRPO 논문의 지적).")


class Policy(nn.Module):
    """프롬프트 (a, b) 100개마다 답 0~9의 로짓을 따로 갖는 표 형태 정책(공유 파라미터 없음).
    처음엔 균등분포(정답 확률 0.1)에서 시작합니다."""

    def __init__(self):
        super().__init__()
        self.logits = nn.Parameter(torch.zeros(100, 10))

    def forward(self, ab):
        return self.logits[ab[:, 0] * 10 + ab[:, 1]]


def cmd_train(a):
    torch.manual_seed(a.seed)
    pi = Policy()
    opt = torch.optim.Adam(pi.parameters(), lr=a.lr)
    allp = torch.cartesian_prod(torch.arange(10), torch.arange(10))
    base, norm = VARIANTS[a.variant]
    print(f"변형 {a.variant} (baseline={base}, normalizer={norm}), 문제 {a.prompts}개 x 그룹 {a.group}")
    for step in range(1, a.steps + 1):
        idx = torch.randint(0, 100, (a.prompts,))
        ab = allp[idx].repeat_interleave(a.group, 0)          # 문제마다 G번 샘플
        logits = pi(ab)
        dist = torch.distributions.Categorical(logits=logits)
        y = dist.sample()
        r = (y == (ab[:, 0] + ab[:, 1]) % 10).float()         # 검증 가능한 보상: 정답이면 1
        adv = group_normalize(r, a.group, base, norm)
        loss = -(adv.detach() * dist.log_prob(y)).mean()      # 정책 경사(on-policy라 비율=1)
        opt.zero_grad(); loss.backward(); opt.step()
        if step % a.log_every == 0 or step == 1:
            with torch.no_grad():
                acc = (pi(allp).argmax(-1) == allp.sum(1) % 10).float().mean().item()
            print(f"step {step:4d} | 샘플 보상 평균 {r.mean():.2f} | 탐욕 정답률(100문제) {acc:.2f} | 엔트로피 {dist.entropy().mean():.2f}")


def cmd_sft_mask(a):
    prompt, response = [101, 102, 103, 104], [201, 202, 203]
    ids = prompt + response
    inp, tgt = ids[:-1], ids[1:]
    mask = [0] * (len(prompt) - 1) + [1] * len(response)
    print("입력  ", inp); print("정답  ", tgt); print("마스크", mask, "← 응답 토큰을 맞히는 자리만 1")
    logp = torch.log(torch.tensor([0.5, 0.5, 0.5, 0.9, 0.8, 0.7]))
    m = torch.tensor(mask, dtype=torch.float)
    print(f"마스크 적용 SFT 손실 = {-(logp * m).sum() / m.sum():.4f} (프롬프트 위치의 0.5는 무시됨)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("grade"); sub.add_parser("advantages"); sub.add_parser("sft-mask")
    lb = sub.add_parser("lengthbias"); lb.add_argument("--max-len", type=int, default=1024)
    t = sub.add_parser("train")
    t.add_argument("--variant", choices=VARIANTS, default="grpo"); t.add_argument("--steps", type=int, default=200)
    t.add_argument("--prompts", type=int, default=16); t.add_argument("--group", type=int, default=8)
    t.add_argument("--lr", type=float, default=0.1); t.add_argument("--log-every", type=int, default=50)
    t.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    {"grade": cmd_grade, "advantages": cmd_advantages, "lengthbias": cmd_lengthbias, "train": cmd_train,
     "sft-mask": cmd_sft_mask}[a.cmd](a)
