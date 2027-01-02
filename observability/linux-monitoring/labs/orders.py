"""주문 3건으로 같은 프로세스의 CPU 시간과 경과 시간을 비교한다."""
import argparse
import os
from pathlib import Path
import socket
import statistics
import subprocess
import tempfile
import time

PRICES = (3000, 5000, 10000)
DELAY = 0.12


def serve(mode):
    """같은 입력과 정답을 유지하고 응답 전 동작 하나만 바꾼다."""
    if mode == "A":
        deadline = time.monotonic() + DELAY
        while time.monotonic() < deadline:
            sum(PRICES)
    elif mode == "B":
        time.sleep(DELAY)
    return f"{len(PRICES)} {sum(PRICES)}".encode()


def request(mode, inspect=False):
    # 양 끝을 같은 프로세스에서 순차 실행한다. 아주 작은 고정 길이 메시지만 쓴다.
    with socket.socket() as listener, socket.socket() as client:
        listener.settimeout(2)
        client.settimeout(2)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        address = listener.getsockname()
        start = time.perf_counter_ns()
        client.connect(address)
        connected = time.perf_counter_ns()
        peer, remote = listener.accept()
        with peer:
            peer.settimeout(2)
            if remote != client.getsockname():
                raise RuntimeError("다른 연결이 먼저 들어왔습니다. 다시 실행하세요.")
            if inspect:
                # ss 실행 비용이 요청 시간에 들어가지 않게 송신 전에 관찰한다.
                subprocess.run(["ss", "-nta", "sport", "=", f":{address[1]}"],
                               check=True, timeout=3)
            wall = time.perf_counter_ns()
            cpu = time.process_time_ns()
            client.sendall(b"?")
            if peer.recv(1) != b"?":
                raise RuntimeError("요청 수신 실패")
            peer.sendall(serve(mode))
            peer.shutdown(socket.SHUT_WR)
            with client.makefile("rb") as response:
                result = response.read()
            elapsed_cpu = time.process_time_ns() - cpu
            elapsed_wall = time.perf_counter_ns() - wall
            if result != b"3 18000":
                raise ValueError(f"주문 수 또는 합계 오류: {result!r}")
            return tuple(x / 1e6 for x in (connected - start, elapsed_wall, elapsed_cpu))


def run(mode, inspect=False):
    samples = [request(mode, inspect and i == 0) for i in range(3)]
    connect, reply, cpu = map(statistics.median, zip(*samples))
    print(f"{mode:8} connect_ms={connect:.3f} reply_ms={reply:.3f} cpu_ms={cpu:.3f} "
          "orders=3 total=18000 ok=3/3")


def field(file, name):
    for line in Path("/proc/self", file).read_text().splitlines():
        key, _, value = line.partition(":")
        if key == name:
            return int(value.split()[0])
    raise RuntimeError(f"/proc/self/{file}에 {name} 없음")


def memory():
    before = field("status", "VmRSS")
    buf = bytearray(8 * 1024 * 1024)
    for offset in range(0, len(buf), os.sysconf("SC_PAGE_SIZE")):
        buf[offset] = 1
    after = field("status", "VmRSS")
    print(f"rss_before_KiB={before} rss_after_KiB={after} delta_KiB={after - before}")
    print(f"buffer_bytes={len(buf)}")


def writes():
    payload = bytes(256 * 1024)
    with open(os.devnull, "wb") as sink, tempfile.TemporaryFile(dir="/tmp") as tmp:
        for label, dst in (("null", sink), ("file", tmp)):
            chars = field("io", "wchar")
            storage = field("io", "write_bytes")
            if dst.write(payload) != len(payload):
                raise OSError("부분 쓰기")
            dst.flush()
            if dst is tmp:
                os.fsync(dst.fileno())
            print(f"{label} wchar_delta={field('io', 'wchar') - chars} "
                  f"write_bytes_delta={field('io', 'write_bytes') - storage}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["normal", "A", "B", "memory", "writes",
                                         "sockets", "drill"])
    args = parser.parse_args()
    if args.mode == "memory":
        memory()
    elif args.mode == "writes":
        writes()
    elif args.mode == "sockets":
        run("B", inspect=True)
    elif args.mode == "drill":
        for scenario in ("normal", "A", "normal", "B", "normal"):
            run(scenario)
    else:
        run(args.mode)
