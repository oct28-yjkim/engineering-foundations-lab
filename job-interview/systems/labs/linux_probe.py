"""Short, unprivileged Linux observations. Only inspect our own lab resources."""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import resource
import socket
import sys
import tempfile
import time


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def read(path):
    return Path(path).read_text(encoding="ascii", errors="replace")


def cpu():
    for i in range(2):
        if i:
            time.sleep(1)
        load = read("/proc/loadavg").split()[:3]
        tasks = dict(row.split() for row in read("/proc/stat").splitlines()
                     if row.startswith("procs_"))
        print("load_1_5_15", *load, "running", tasks["procs_running"],
              "blocked", tasks["procs_blocked"])


def memory():
    fields = ("MemTotal", "MemFree", "MemAvailable", "Cached", "SwapFree")
    info = {key: int(value.split()[0]) for row in read("/proc/meminfo").splitlines()
            for key, value in [row.split(":", 1)] if key in fields}
    print("MiB", {k: v // 1024 for k, v in info.items()})
    try:
        print("memory PSI", read("/proc/pressure/memory").splitlines()[0])
    except OSError:
        print("PSI unavailable")


def disk():
    with tempfile.TemporaryDirectory() as folder:
        def measure():
            fs = os.statvfs(folder)
            print("files", len(list(Path(folder).iterdir())), "available_blocks", fs.f_bavail,
                  "available_inodes", fs.f_favail)
        measure()
        for i in range(12):
            (Path(folder) / str(i)).touch()
        measure()
        require(len(list(Path(folder).iterdir())) == 12, "Temporary file count")


def process():
    pid = os.fork()
    if pid == 0:
        os._exit(7)
    try:
        result = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)
        state = next(row.split()[1] for row in read(f"/proc/{pid}/status").splitlines()
                     if row.startswith("State:"))
        print("before_waitpid", state, "exit", result.si_status)
        require(state == "Z", "Expected an exited child waiting to be reaped")
    finally:
        _, status = os.waitpid(pid, 0)
    require(os.waitstatus_to_exitcode(status) == 7, "Unexpected child status")
    print("reaped", True)


def fd():
    def count():
        return len(os.listdir("/proc/self/fd"))

    start = count()
    with ExitStack() as stack:
        a, b = socket.socketpair()
        stack.enter_context(a)
        stack.enter_context(b)
        other = stack.enter_context(a.dup())
        print("with_duplicate", count() - start)
        a.close()
        print("after_original_close", count() - start)
        other.settimeout(1)
        b.sendall(b"x")
        require(other.recv(1) == b"x", "Duplicate should still work")
    print("after_cleanup", count() - start)
    require(count() == start, "Unexpected descriptor growth")


def network():
    with ExitStack() as stack:
        listener = stack.enter_context(socket.socket())
        listener.bind(("127.0.0.1", 0))
        listener.listen(4)
        listener.settimeout(2)
        address = listener.getsockname()
        for _ in range(2):
            stack.enter_context(socket.create_connection(address, timeout=2))
        print("client_connect_returned", 2, "accepted", 0)
        for _ in range(2):
            conn, _ = listener.accept()
            stack.enter_context(conn)
        print("client_connect_returned", 2, "accepted", 2)


def container():
    mount = Path("/sys/fs/cgroup")
    for row in read("/proc/self/cgroup").splitlines():
        hierarchy, controllers, group = row.split(":", 2)
        if ".." in Path(group).parts:
            continue
        if "cpu" in controllers.split(","):
            folder = mount / "cpu" / group.lstrip("/")
            version, names = "v1", ["cpu.cfs_quota_us", "cpu.cfs_period_us"]
        elif hierarchy == "0" and (mount / "cgroup.controllers").exists():
            folder = mount / group.lstrip("/")
            version, names = "v2", ["cpu.max"]
        else:
            continue
        # A bind mount may already start at this process's group.
        root = mount / "cpu" if version == "v1" else mount
        for candidate in dict.fromkeys((folder, root)):
            try:
                if str(os.getpid()) not in read(candidate / "cgroup.procs").splitlines():
                    continue
                quota = [read(candidate / name).strip() for name in names]
                stats = read(candidate / "cpu.stat")
                break
            except OSError:
                continue
        else:
            continue
        print(version, *names, *quota)
        print(*(line for line in stats.splitlines() if line.split()[0] in
                {"nr_periods", "nr_throttled", "throttled_usec", "throttled_time"}), sep="\n")
        return True
    print("SKIP no readable CPU controller in standard mounts")
    return False


def profile():
    start = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_SELF)
    time.sleep(0.2)
    after = resource.getrusage(resource.RUSAGE_SELF)
    elapsed = time.perf_counter() - start
    used = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    print("wall_ms", round(1000 * elapsed, 2), "cpu_ms", round(1000 * used, 2),
          "voluntary_switches", after.ru_nvcsw - before.ru_nvcsw,
          "involuntary_switches", after.ru_nivcsw - before.ru_nivcsw)


if __name__ == "__main__":
    cases = {fn.__name__: fn for fn in (cpu, memory, disk, process, fd, network, container, profile)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=[*cases, "all"])
    selected = parser.parse_args().topic
    if not sys.platform.startswith("linux"):
        parser.error("Linux or WSL2 required")
    for name, run in cases.items():
        if selected in (name, "all"):
            print("==", name, flush=True)
            if run() is not False:
                print("PASS", name)
