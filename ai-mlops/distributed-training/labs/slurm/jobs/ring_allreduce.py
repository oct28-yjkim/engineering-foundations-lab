#!/usr/bin/env python3
"""표준 라이브러리만으로 구현한 ring all-reduce. NCCL·Gloo가 하는 일을 TCP로 직접 해 봅니다.

srun이 넣어 주는 SLURM_PROCID / SLURM_NTASKS로 자기 rank와 전체 rank 수를 알고,
MASTER_ADDR(첫 노드)에 있는 rank 0이 주소록을 모아 나눠 줍니다.
각 rank는 오른쪽 이웃에게 보내고 왼쪽 이웃에게서 받는 ring을 만든 뒤
reduce-scatter (N-1단계) → all-gather (N-1단계)로 합계를 계산합니다.
결과가 맞는지 검사하고, nccl-tests와 같은 식으로 algbw·busbw를 출력합니다.
"""
import argparse, array, json, os, socket, struct, sys, threading, time


def send_msg(sock, payload: bytes):
    sock.sendall(struct.pack("!Q", len(payload)) + payload)


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(min(1 << 20, n - len(buf)))
        if not chunk:
            raise ConnectionError("peer closed")
        buf += chunk
    return bytes(buf)


def recv_msg(sock):
    (n,) = struct.unpack("!Q", recv_exact(sock, 8))
    return recv_exact(sock, n)


def rendezvous(rank, world, master, port):
    """rank 0이 모든 rank의 (host, port)를 모아 다시 돌려 준다."""
    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("0.0.0.0", 0))
    listener.listen(4)
    me = {"rank": rank, "host": socket.gethostbyname(socket.gethostname()), "port": listener.getsockname()[1]}
    if rank == 0:
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", port))
        srv.listen(world)
        table, conns = {0: me}, []
        while len(table) < world:
            c, _ = srv.accept()
            info = json.loads(recv_msg(c))
            table[info["rank"]] = info
            conns.append(c)
        blob = json.dumps(table).encode()
        for c in conns:
            send_msg(c, blob)
            c.close()
        srv.close()
    else:
        for _ in range(100):
            try:
                c = socket.create_connection((master, port), timeout=2)
                break
            except OSError:
                time.sleep(0.2)
        else:
            sys.exit(f"rank {rank}: cannot reach MASTER_ADDR {master}:{port}")
        send_msg(c, json.dumps(me).encode())
        table = {int(k): v for k, v in json.loads(recv_msg(c)).items()}
        c.close()
    return listener, table


def build_ring(rank, world, listener, table):
    right = table[(rank + 1) % world]
    out = None
    if rank % 2 == 0:  # 짝수 rank는 먼저 연결하고, 홀수 rank는 먼저 받는다 (교착 방지)
        out = socket.create_connection((right["host"], right["port"]))
        inc, _ = listener.accept()
    else:
        inc, _ = listener.accept()
        out = socket.create_connection((right["host"], right["port"]))
    for s in (out, inc):
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return out, inc


def exchange(out, inc, payload: bytes, mbps=0) -> bytes:
    """오른쪽으로 보내면서 동시에 왼쪽에서 받는다.
    둘 다 먼저 보내기만 하면 소켓 버퍼가 차서 서로 기다리다 멈추기 때문에(교착) 보내기를 스레드로 뺀다."""
    def send_chunk():
        # TBF가 없는 커널에서 한 rank의 전송 시간을 모사합니다. 커널 큐는 바꾸지 않습니다.
        if mbps:
            time.sleep(len(payload) * 8 / (mbps * 1_000_000))
        send_msg(out, payload)

    t = threading.Thread(target=send_chunk)
    t.start()
    got = recv_msg(inc)
    t.join()
    return got


def ring_allreduce(data, rank, world, out, inc, mbps=0):
    n = len(data)
    bounds = [(i * n // world, (i + 1) * n // world) for i in range(world)]
    # 1) reduce-scatter: N-1단계 후 rank r은 조각 (r+1)%N의 합계를 가진다
    for step in range(world - 1):
        s_idx = (rank - step) % world
        r_idx = (rank - step - 1) % world
        lo, hi = bounds[s_idx]
        got = array.array("d")
        got.frombytes(exchange(out, inc, data[lo:hi].tobytes(), mbps))
        lo, hi = bounds[r_idx]
        for i, v in enumerate(got):
            data[lo + i] += v
    # 2) all-gather: 완성된 조각을 한 칸씩 돌려 모두가 전체 합계를 갖게 한다
    for step in range(world - 1):
        s_idx = (rank - step + 1) % world
        r_idx = (rank - step) % world
        lo, hi = bounds[s_idx]
        got = array.array("d")
        got.frombytes(exchange(out, inc, data[lo:hi].tobytes(), mbps))
        lo, hi = bounds[r_idx]
        data[lo:hi] = got


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", default="8K,64K,512K,4M", help="메시지 크기 목록 (바이트, K/M 단위)")
    p.add_argument("--iters", type=int, default=5)
    p.add_argument("--port", type=int, default=int(os.environ.get("MASTER_PORT", 29500)))
    p.add_argument("--slow-rank", type=int, help="전송 지연을 모사할 rank (기본 꺼짐)")
    p.add_argument("--mbps", type=int, default=50, help="모사할 링크의 Mbit/s")
    a = p.parse_args()

    rank = int(os.environ.get("SLURM_PROCID", 0))
    world = int(os.environ.get("SLURM_NTASKS", 1))
    master = os.environ.get("MASTER_ADDR", "127.0.0.1")
    host = socket.gethostname()
    if world < 2:
        sys.exit("ring all-reduce는 rank가 2개 이상 필요합니다 (srun -N2 이상)")

    if a.slow_rank is not None and not 0 <= a.slow_rank < world:
        p.error("--slow-rank must be in the ring")
    if a.mbps <= 0:
        p.error("--mbps must be positive")
    rate = a.mbps if rank == a.slow_rank else 0

    listener, table = rendezvous(rank, world, master, a.port)
    out, inc = build_ring(rank, world, listener, table)
    if rank == 0:
        print(f"world={world} ring: " + " -> ".join(f"r{r}@{table[r]['host']}" for r in range(world)) + " -> r0", flush=True)
        print(f"{'size(B)':>10} {'time(ms)':>10} {'algbw(MB/s)':>12} {'busbw(MB/s)':>12} {'check':>6}", flush=True)

    for tok in a.sizes.split(","):
        mult = {"K": 1 << 10, "M": 1 << 20}.get(tok[-1].upper(), 1)
        nbytes = int(tok.rstrip("KkMm")) * mult
        count = max(world, nbytes // 8)
        best = None
        for _ in range(a.iters):
            data = array.array("d", [float(rank + 1)] * count)
            t0 = time.perf_counter()
            ring_allreduce(data, rank, world, out, inc, rate)
            dt = time.perf_counter() - t0
            best = dt if best is None else min(best, dt)
        expect = world * (world + 1) / 2  # 1+2+...+N
        ok = all(v == expect for v in data)
        algbw = count * 8 / best / 1e6
        busbw = algbw * 2 * (world - 1) / world  # nccl-tests의 all-reduce 보정식
        if rank == 0:
            print(f"{count*8:>10} {best*1e3:>10.2f} {algbw:>12.1f} {busbw:>12.1f} {'OK' if ok else 'WRONG':>6}", flush=True)
        if not ok:
            sys.exit(f"rank {rank}@{host}: wrong result")
    out.close(); inc.close(); listener.close()


if __name__ == "__main__":
    main()
