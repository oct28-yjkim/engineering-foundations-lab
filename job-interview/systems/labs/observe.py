"""Small Linux observations and a deterministic, offline queue exercise."""
import argparse
import os
from collections import deque
from pathlib import Path
import socket
import tempfile
import time


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def log():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "orders.log"
        with path.open("wb") as f:
            f.write(b'x' * 1024 * 1024)
            f.flush()
            os.fsync(f.fileno())
            desc = Path(f"/proc/self/fd/{f.fileno()}")
            print("before", path.exists(), os.fstat(f.fileno()).st_nlink)
            path.unlink()
            stat = os.fstat(f.fileno())
            print("open", path.exists(), stat.st_nlink, stat.st_size, os.readlink(desc))
            check(not path.exists() and stat.st_nlink == 0 and stat.st_size == 1048576, "File state")
        print("after", "handle_exists", desc.is_symlink())
        check(not desc.is_symlink(), "Handle did not close")
        path.write_text("order=42", encoding="utf-8")
        check(path.read_text(encoding="utf-8") == "order=42", "New log")


def sockets():
    # The lab owns both ends of 12 short-lived loopback connections.
    def count():
        return len(os.listdir("/proc/self/fd"))

    baseline = count()
    held = []
    try:
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            server.settimeout(2)
            for _ in range(12):
                with socket.create_connection(server.getsockname(), timeout=2):
                    conn, _ = server.accept()
                    held.append(conn)
                conn.settimeout(2)
                check(conn.recv(1) == b"", "Expected peer EOF")
        inodes = {str(os.fstat(c.fileno()).st_ino) for c in held}
        rows = Path("/proc/net/tcp").read_text().splitlines()[1:]
        waiting = sum(x[9] in inodes and x[3] == "08" for x in map(str.split, rows))
        print("pid", os.getpid(), "open_delta", count() - baseline, "CLOSE_WAIT", waiting)
        check(waiting == len(held), "Missing local sockets")
    finally:
        for conn in held:
            conn.close()
    print("after_delta", count() - baseline)
    check(count() == baseline, "Unexpected FD count")


def cpu():
    def snap():
        rows = Path("/proc/stat").read_text().splitlines()
        procs = {x.split()[0]: x.split()[1] for x in rows if x.startswith("procs_")}
        mem = dict((x.split()[0], int(x.split()[1])) for x in
                   Path("/proc/meminfo").read_text().splitlines() if x.startswith(("MemAvailable:", "MemFree:")))
        print("load", *Path("/proc/loadavg").read_text().split()[:3],
              "running", procs["procs_running"], "blocked", procs["procs_blocked"],
              "free_MiB", mem["MemFree:"] // 1024, "available_MiB", mem["MemAvailable:"] // 1024)
    snap()
    time.sleep(1)
    snap()


def queue():
    for workers in (2, 4):
        for shared in (False, True):
            pending, done = deque(), set()
            peak = max_age = max_pending = 0
            for second in range(12):
                if second < 3:
                    pending.extend((second, n) for n in range(8))
                capacity = min(workers * 2, 2 if shared else workers * 2)
                batch = [pending.popleft() for _ in range(min(len(pending), capacity))]
                done.update(batch)
                calls = 50 * len(batch)
                age = second + 1 - pending[0][0] if pending else 0
                peak = max(peak, calls)
                max_pending = max(max_pending, len(pending))
                max_age = max(age, max_age)
                if second in (0, 2, 5, 11):
                    print("workers", workers, "shared", shared, "t", second+1,
                          "calls", calls, "done", len(done), "queued", len(pending), "age_s", age)
            print("peak", peak, "max_queue", max_pending, "max_age_s", max_age)
            check(len(done) == 24 and not pending, "Orders missing")
            check(peak == (100 if shared else workers * 100), "Unexpected budget")


if __name__ == "__main__":
    cases = {"log": log, "sockets": sockets, "cpu": cpu, "queue": queue}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=[*cases, "all"])
    choice = parser.parse_args().case
    for name, run in cases.items():
        if choice in (name, "all"):
            run()
            print("PASS", name)
