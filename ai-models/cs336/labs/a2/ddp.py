#!/usr/bin/env python3
"""CS336 A2 축소판: 분산 통신·DDP·ZeRO-1을 CPU 프로세스 여러 개로 실행.

torch.distributed의 gloo 백엔드(CPU)로 GPU 없이 '프로세스 = GPU 한 장'처럼 돌립니다.
GPU에서는 백엔드만 nccl로 바꾸면 코드가 그대로 동작합니다(07강).

  py ai-models/cs336/labs/a2/ddp.py collectives            # all-reduce = reduce-scatter + all-gather
  py ai-models/cs336/labs/a2/ddp.py bandwidth --mb 64      # all-reduce 실측 대역폭
  py ai-models/cs336/labs/a2/ddp.py ddp --world 4          # DDP 4개 = 단일 프로세스 큰 배치와 같은 결과인지
  py ai-models/cs336/labs/a2/ddp.py zero1 --world 4        # 옵티마이저 상태를 4등분(ZeRO stage 1)
"""
import argparse
import os

os.environ.setdefault("TORCH_CPP_LOG_LEVEL", "ERROR")  # IPv6 localhost 경고 숨김(동작에는 영향 없음)
import socket
import time

import torch
import torch.distributed as dist
import torch.multiprocessing as mp
import torch.nn as nn


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def setup(rank, world, port):
    os.environ["MASTER_ADDR"], os.environ["MASTER_PORT"] = "127.0.0.1", str(port)
    torch.set_num_threads(1)
    dist.init_process_group("gloo", rank=rank, world_size=world)


def say(rank, msg):
    for r in range(dist.get_world_size()):
        if r == rank:
            print(f"[rank {rank}] {msg}", flush=True)
        dist.barrier()


def collectives(rank, world, port, _):
    setup(rank, world, port)
    x = torch.arange(world, dtype=torch.float32) + rank
    say(rank, f"입력            {x.tolist()}")
    y = x.clone(); dist.all_reduce(y, op=dist.ReduceOp.SUM)
    say(rank, f"all-reduce      {y.tolist()}")
    piece = torch.empty(1); dist.reduce_scatter_tensor(piece, x.clone(), op=dist.ReduceOp.SUM)
    say(rank, f"reduce-scatter  {piece.tolist()}  (자기 몫 한 칸만)")
    full = torch.empty(world); dist.all_gather_into_tensor(full, piece)
    say(rank, f"all-gather 후   {full.tolist()}  (= all-reduce 결과)")
    dist.destroy_process_group()


def bandwidth(rank, world, port, a):
    setup(rank, world, port)
    n = a.mb * 2**20 // 4
    data = torch.randn(n)
    dist.all_reduce(data)  # 워밍업
    dist.barrier(); t0 = time.time()
    for _ in range(a.iters):
        dist.all_reduce(data)
    dist.barrier(); dt = (time.time() - t0) / a.iters
    busbw = 2 * (world - 1) / world * n * 4 / dt   # NCCL 관례의 '버스 대역폭'
    if rank == 0:
        print(f"world={world}, {a.mb} MiB all-reduce 1회 {dt*1000:.1f} ms → 버스 대역폭 {busbw/2**30:.2f} GiB/s (gloo, 같은 머신 프로세스 간)")
    dist.destroy_process_group()


def make_model(seed=0):
    torch.manual_seed(seed)
    return nn.Sequential(nn.Linear(32, 64), nn.GELU(), nn.Linear(64, 64), nn.GELU(), nn.Linear(64, 1))


def batches(steps, bsz, seed=1):
    g = torch.Generator().manual_seed(seed)
    w = torch.randn(32, 1, generator=g)
    for _ in range(steps):
        x = torch.randn(bsz, 32, generator=g)
        yield x, x @ w + 0.1 * torch.randn(bsz, 1, generator=g)


def ddp(rank, world, port, a):
    setup(rank, world, port)
    model = make_model()
    for p in model.parameters():          # 시작 가중치를 rank 0과 똑같이
        dist.broadcast(p.data, src=0)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-2)
    flat = a.flat
    t_comm = 0.0
    for step, (x, y) in enumerate(batches(a.steps, a.batch)):
        xs, ys = x.chunk(world)[rank], y.chunk(world)[rank]   # 배치를 world 조각으로
        loss = nn.functional.mse_loss(model(xs), ys)
        opt.zero_grad(); loss.backward()
        t0 = time.time()
        if flat:   # 기울기를 한 줄로 이어 붙여 all-reduce 1번(호출 수 감소)
            g = torch.cat([p.grad.view(-1) for p in model.parameters()])
            dist.all_reduce(g, op=dist.ReduceOp.SUM); g /= world
            o = 0
            for p in model.parameters():
                p.grad.copy_(g[o:o + p.numel()].view_as(p)); o += p.numel()
        else:      # 파라미터마다 all-reduce(호출 수 = 텐서 수)
            for p in model.parameters():
                dist.all_reduce(p.grad, op=dist.ReduceOp.SUM); p.grad /= world
        t_comm += time.time() - t0
        opt.step()
    w = torch.cat([p.data.view(-1) for p in model.parameters()])
    gathered = [torch.empty_like(w) for _ in range(world)]
    dist.all_gather(gathered, w)
    if rank == 0:
        ref = make_model(); ropt = torch.optim.AdamW(ref.parameters(), lr=1e-2)
        for x, y in batches(a.steps, a.batch):
            ropt.zero_grad(); nn.functional.mse_loss(ref(x), y).backward(); ropt.step()
        wr = torch.cat([p.data.view(-1) for p in ref.parameters()])
        same = max((g - gathered[0]).abs().max().item() for g in gathered)
        print(f"world={world}, 스텝 {a.steps}, 전체 배치 {a.batch} ({'평탄화 1회' if flat else '텐서별'} all-reduce, 통신 {t_comm*1000:.0f} ms)")
        print(f"rank 사이 가중치 최대 차이      {same:.1e}  (0이어야 함)")
        print(f"단일 프로세스 학습과 최대 차이  {(gathered[0]-wr).abs().max().item():.1e}  (부동소수 합산 순서 차이 수준)")
    dist.destroy_process_group()


def zero1(rank, world, port, a):
    """ZeRO-1: 모두가 전체 기울기를 계산 → reduce-scatter로 자기 조각만 합산 → 자기 조각의 AdamW 상태만 갱신 → all-gather."""
    setup(rank, world, port)
    model = make_model()
    params = list(model.parameters())
    numel = sum(p.numel() for p in params)
    pad = (-numel) % world
    shard = (numel + pad) // world
    flat_w = torch.cat([p.data.view(-1) for p in params] + [torch.zeros(pad)])
    my_w = flat_w[rank * shard:(rank + 1) * shard].clone().requires_grad_()
    opt = torch.optim.AdamW([my_w], lr=1e-2)       # 상태(m,v)는 내 조각 크기만
    for x, y in batches(a.steps, a.batch):
        xs, ys = x.chunk(world)[rank], y.chunk(world)[rank]
        model.zero_grad(); nn.functional.mse_loss(model(xs), ys).backward()
        g = torch.cat([p.grad.view(-1) for p in params] + [torch.zeros(pad)])
        my_g = torch.empty(shard)
        dist.reduce_scatter_tensor(my_g, g, op=dist.ReduceOp.SUM)
        my_w.grad = my_g / world
        opt.step()
        full = torch.empty(shard * world)
        dist.all_gather_into_tensor(full, my_w.data)
        o = 0
        for p in params:
            p.data.copy_(full[o:o + p.numel()].view_as(p)); o += p.numel()
    st = opt.state[my_w]
    state_bytes = (st["exp_avg"].numel() + st["exp_avg_sq"].numel()) * 4
    say(rank, f"AdamW 상태 {state_bytes:,} 바이트 (전체 복제라면 {numel*8:,} 바이트, 1/{world})")
    w = torch.cat([p.data.view(-1) for p in params])
    gathered = [torch.empty_like(w) for _ in range(world)]
    dist.all_gather(gathered, w)
    if rank == 0:
        ref = make_model(); ropt = torch.optim.AdamW(ref.parameters(), lr=1e-2)
        for x, y in batches(a.steps, a.batch):
            ropt.zero_grad(); nn.functional.mse_loss(ref(x), y).backward(); ropt.step()
        wr = torch.cat([p.data.view(-1) for p in ref.parameters()])
        print(f"ZeRO-1 결과와 단일 프로세스 학습의 최대 차이 {(gathered[0]-wr).abs().max().item():.1e}")
    dist.destroy_process_group()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["collectives", "bandwidth", "ddp", "zero1"])
    p.add_argument("--world", type=int, default=4)
    p.add_argument("--mb", type=int, default=64); p.add_argument("--iters", type=int, default=5)
    p.add_argument("--steps", type=int, default=20); p.add_argument("--batch", type=int, default=64)
    p.add_argument("--flat", action="store_true")
    a = p.parse_args()
    fn = {"collectives": collectives, "bandwidth": bandwidth, "ddp": ddp, "zero1": zero1}[a.cmd]
    mp.spawn(fn, args=(a.world, free_port(), a), nprocs=a.world, join=True)
