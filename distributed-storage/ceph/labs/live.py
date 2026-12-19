"""격리한 일회용 컨테이너에서만 쓰는 Ceph 프로세스 실험. labs/live.sh로 실행."""
import json
import argparse
from concurrent.futures import ThreadPoolExecutor
import threading
import math
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import tempfile
import time
import uuid

if (os.geteuid() == 0 or not Path("/.dockerenv").exists()
        or os.listdir("/sys/class/net") != ["lo"]
        or not os.statvfs("/").f_flag & os.ST_RDONLY
        or not any(" /tmp tmpfs " in x for x in Path("/proc/mounts").read_text().splitlines())):
    sys.exit("실습용 컨테이너에서만 실행하세요. bash distributed-storage/ceph/labs/live.sh")

import rados

signal.alarm(220)
work = Path(tempfile.mkdtemp(prefix="receipt-", dir="/tmp"))
os.chdir(work)
cfg = work / "ceph.conf"
os.environ.update(CEPH_CONF=str(cfg), HOME=str(work))
fsid = str(uuid.uuid4())
children = {}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("role", choices=("mon", "mgr", "osd", "osd-drain", "mds", "mds-replay", "rgw"))
parser.add_argument("--limit-ms", type=int, default=800)
args = parser.parse_args()
OSDS = 4 if args.role == "osd-drain" else 3
if args.limit_ms <= 0:
    parser.error("시간 한도는 0보다 커야 합니다.")


def run(*cmd):
    r = sp.run(cmd, stdout=sp.PIPE, stderr=sp.PIPE, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError(f"{cmd[:4]}: {r.stderr[-1000:]} {r.stdout[-500:]}")
    return r.stdout.strip()


def command(*args):
    return run("ceph", "-c", str(cfg), *args)


def read(*args):
    return json.loads(command(*args, "--format=json"))


def wait_for(label, check, seconds=45):
    end = time.monotonic() + seconds
    while True:
        for name, child in children.items():
            if child.poll() is not None:
                raise RuntimeError(f"{name} 종료 ({child.returncode})")
        state = check()
        if state:
            return state
        if time.monotonic() >= end:
            raise RuntimeError(label + " 대기 시간 초과")
        time.sleep(.4)


def start(name):
    role, ident = name.split(".", 1)
    cmd = ["ceph-" + role, "-c", str(cfg), "-i", ident, "-f"]
    if role == "rgw":
        cmd = ["radosgw", "-c", str(cfg), "-n", "client." + name, "-f",
               "--rgw-data", str(work / name), "--rgw-thread-pool-size", "6",
               "--rgw-frontends", "beast port=" + str(PORTS[ident])]
    with open(name + ".log", "ab") as log:
        children[name] = sp.Popen(cmd, stdout=log, stderr=log)


def stop(name):
    proc = children.pop(name)
    proc.terminate()
    proc.wait(timeout=35)
    if proc.returncode:
        raise RuntimeError(f"{name} 정상 종료 실패 {proc.returncode}")
    return proc.pid


def bootstrap():
    addresses = {key: f"[v2:127.0.0.1:{3300+i},v1:127.0.0.1:{6789+i}]"
                 for i, key in enumerate("abc")}
    cfg.write_text(f"""[global]
fsid = {fsid}
mon host = {','.join(addresses.values())}
mon initial members = a,b,c
public addr = 127.0.0.1
cluster addr = 127.0.0.1
run dir = {work}
admin socket = {work}/$name.asok
pid file = {work}/$name.pid
log file = {work}/$name.file
mon data = {work}/$name
mgr data = {work}/$name
mds data = {work}/$name
osd data = {work}/$name
keyring = {work}/$name.keyring
auth allow insecure global id reclaim = false
osd crush chooseleaf type = 0
osd pool default size = 3
osd pool default min size = 2
osd pool default pg autoscale mode = off
osd pool default pg num = 8
osd pool default pgp num = 8
osd memory target = 419430400
osd objectstore = memstore
osd fast shutdown = false
memstore device bytes = 2147483648
mon cluster log file = {work}/cluster.log
osd class dir = /usr/lib64/rados-classes
osd op num shards = 2
osd op num threads per shard = 2
mon allow pool delete = false
mgr initial modules =
""")
    params = ["monmaptool", "--create", "--enable-all-features", "--fsid", fsid]
    for name, address in addresses.items():
        params.extend(["--addv", name, address])
    run(*params, "monmap")
    seed = str(work / "mon.keyring")
    run("ceph-authtool", seed, "--create-keyring", "--gen-key", "-n", "mon.",
        "--cap", "mon", "allow *")
    admin = str(work / "client.admin.keyring")
    run("ceph-authtool", admin, "--create-keyring", "--gen-key", "-n", "client.admin",
        "--cap", "mon", "allow *", "--cap", "osd", "allow *",
        "--cap", "mgr", "allow *", "--cap", "mds", "allow *")
    run("ceph-authtool", seed, "--import-keyring", admin)
    for ident in addresses:
        name = "mon." + ident
        Path(name).mkdir()
        Path(name + ".keyring").symlink_to(seed)
        run("ceph-mon", "-c", str(cfg), "-i", ident, "--mkfs", "--monmap",
            str(work/"monmap"), "--keyring", seed)
        start(name)
    wait_for("MON", lambda: len(read("quorum_status")["quorum_names"]) == 3)
    print("MON 3 ready")
    for ident in "ab":
        name = "mgr." + ident
        Path(name).mkdir()
        command("auth", "get-or-create", name, "mon", "allow profile mgr",
                "osd", "allow *", "mds", "allow *", "-o", name+".keyring")
        start(name)
    for ident in map(str, range(OSDS)):
        name = "osd." + ident
        Path(name).mkdir()
        oid = str(uuid.uuid4())
        command("osd", "new", oid, ident)
        command("auth", "get-or-create", name, "mon", "allow profile osd",
                "osd", "allow *", "mgr", "allow profile osd", "-o", name+".keyring")
        run("ceph-osd", "-c", str(cfg), "-i", ident, "--mkfs", "--osd-uuid", oid)
        start(name)
    wait_for("OSD", lambda: read("osd", "stat")["num_up_osds"] == OSDS)
    command("osd", "pool", "create", "receipts", "8")
    command("osd", "pool", "application", "enable", "receipts", "rados")
    wait_for("초기 PG", clean)
    print("초기 PG", command("pg", "stat"))


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def clean():
    pg = read("pg", "stat")["pg_summary"]
    return pg["num_pgs"] >= 8 and all(s["name"] == "active+clean"
                                      for s in pg["num_pg_by_state"])


def managers():
    mgr = read("mgr", "dump")
    return mgr.get("active_name"), [m["name"] for m in mgr.get("standbys", [])]


def healthy():
    state = read("status")
    return (state["health"]["status"] == "HEALTH_OK" and
            len(state["quorum_names"]) == 3 and
            state["osdmap"]["num_up_osds"] == state["osdmap"]["num_in_osds"] == OSDS
            and clean())


class Probe:
    """기한은 제출 예정 시각부터 잰다. 늦은 요청도 끝까지 읽고 원문을 대조한다."""
    def __init__(self, client):
        self.io = client.open_ioctx("receipts")
        self.stop_event = threading.Event()
        self.phase = "전"
        self.samples = []
        self.pool = ThreadPoolExecutor(max_workers=3)
        self.worker = threading.Thread(target=self.schedule, daemon=True)

    def write(self, key, data):
        self.io.write_full(key, data)

    def get(self, key):
        return self.io.read(key)

    def request(self, key, due):
        data = key.encode()
        try:
            require(self.get("before") == b"old", "old")
            self.write(key, data)
            require(self.get(key) == data, "new")
            error = ""
        except Exception as e:
            error = type(e).__name__ + " " + str(e)[:90]
        return math.ceil((time.monotonic()-due) * 1000), error

    def schedule(self):
        due = time.monotonic()
        while not self.stop_event.wait(max(0, due-time.monotonic())):
            key = f"receipt-{len(self.samples):05d}"
            self.samples.append((self.phase, key, self.pool.submit(self.request, key, due)))
            due += .25

    def begin(self):
        self.write("before", b"old")
        self.worker.start()
        time.sleep(1.25)
        require(len(self.samples) >= 4 and all(f.done() and not f.result()[1] and
                f.result()[0] <= args.limit_ms for _, _, f in self.samples[:4]), "기준선 실패")
        self.phase = "중"

    def finish(self):
        self.phase = "후"
        time.sleep(1.25)
        self.stop_event.set()
        self.worker.join()
        self.pool.shutdown()
        passed = True
        for phase in ("전", "중", "후"):
            rows = [(k, f.result()) for s, k, f in self.samples if s == phase]
            require(rows, "관측 공백")
            errors = [k for k, (_, error) in rows if error]
            late = [k for k, (ms, _) in rows if ms > args.limit_ms]
            max_ms = max(ms for _, (ms, _) in rows)
            print(f"{phase} | {len(rows)}건 | 오류 {len(errors)} | {args.limit_ms}ms 초과 {len(late)} | 최대 {max_ms}ms")
            if errors or late:
                print("첫 사례", next(row for row in rows if row[0] in errors + late))
                passed = False
        wrong = 0
        for _, key, _ in self.samples:
            try:
                wrong += self.get(key) != key.encode()
            except Exception:
                wrong += 1
        print(f"사후 대조 | {len(self.samples)}건 | 불일치·미확인 {wrong}")
        return passed and wrong == 0


def change(name):
    before = stop(name)
    time.sleep(1)
    start(name)
    print(f"{name} PID {before} → {children[name].pid}")


def core(role, probe):
    if role == "mon":
        q = read("quorum_status")
        target = next(n for n in q["quorum_names"] if n != q["quorum_leader_name"])
        command("mon", "ok-to-stop", target)
        probe.begin()
        old = stop("mon." + target)
        wait_for("남은 과반", lambda: set(read("quorum_status")["quorum_names"]) == set("abc") - {target})
        print(target, "정지 중 MON 2/3")
        start("mon." + target)
        print(f"mon.{target} PID {old} → {children['mon.' + target].pid}")
        wait_for("MON 합류", lambda: len(read("quorum_status")["quorum_names"]) == 3)
    elif role == "mgr":
        old, reserve = managers()
        require(old and len(reserve) == 1, "MGR 대기 부족")
        probe.begin()
        command("mgr", "fail", old)
        wait_for("MGR 인계", lambda: managers() == (reserve[0], [old]))
        print(f"활성 MGR {old} → {reserve[0]}")
        change("mgr." + old)
        wait_for("MGR 대기 복귀", lambda: managers() == (reserve[0], [old]))
    elif role in ("osd", "osd-drain"):
        command("osd", "ok-to-stop", "0")
        probe.begin()
        if role == "osd-drain":
            require(command("fsid") == fsid, "실습 FSID 불일치")
            command("osd", "out", "0")
            wait_for("대상 비우기", lambda: read("osd", "stat")["num_in_osds"] == 3
                     and clean() and not read("pg", "ls-by-osd", "0").get("pg_stats", []))
            print("이동 완료 확인", command("osd", "safe-to-destroy", "0"))
            command("osd", "ok-to-stop", "0")
        old = stop("osd.0")
        wait_for("OSD 정지", lambda: read("osd", "stat")["num_up_osds"] == OSDS-1)
        print("osd.0 정지 중", command("pg", "stat"))
        start("osd.0")
        print(f"osd.0 PID {old} → {children['osd.0'].pid}")
        wait_for("OSD 합류", lambda: read("osd", "stat")["num_up_osds"] == OSDS)
        if role == "osd-drain":
            command("osd", "in", "0")


def experiment():
    cluster = rados.Rados(conffile=str(cfg))
    print("librados 연결")
    cluster.connect()
    require(cluster.get_fsid() == fsid, "FSID 불일치")
    probe = {"mds": FileProbe, "mds-replay": FileProbe, "rgw": GatewayProbe}.get(args.role, Probe)(cluster)
    wait_for("시작 조건", healthy)
    print("시작 조건 통과", args.role)
    if args.role in ("mon", "mgr", "osd", "osd-drain"):
        core(args.role, probe)
    else:
        probe.swap()
    wait_for("복귀", healthy)
    passed = probe.finish()
    print("종료 상태", command("pg", "stat"))
    if not passed:
        print("중단 | 다음 변경으로 넘어가지 않습니다.")
        sys.exit(2)
    print("통과 | 이 구간에서 관측한 요청에 한함")


def mds_state():
    fs = read("fs", "dump")
    active = [e for f in fs["filesystems"] for e in f["mdsmap"]["info"].values()
              if e["state"] == "up:active" and e["rank"] == 0]
    reserve = fs["standbys"]
    if args.role == "mds-replay":
        reserve = [e for f in fs["filesystems"] for e in f["mdsmap"]["info"].values()
                   if e["state"] == "up:standby-replay" and e["rank"] == 0]
    if len(active) != 1 or len(reserve) != 1:
        return None
    return active[0]["name"], str(active[0]["gid"]), reserve[0]["name"]


class FileProbe(Probe):
    def __init__(self, client):
        super().__init__(client)
        import cephfs
        for p in ["meta", "data"]:
            command("osd", "pool", "create", p, "8")
        command("fs", "new", "shopfs", "meta", "data")
        if args.role == "mds-replay":
            command("fs", "set", "shopfs", "allow_standby_replay", "true")
        for name in ("mds.a", "mds.b"):
            Path(name).mkdir()
            command("auth", "get-or-create", name, "mon", "allow profile mds",
                    "osd", "allow rwx", "mds", "allow", "mgr", "allow profile mds",
                    "-o", name+".keyring")
            start(name)
        print("MDS", wait_for("MDS active + standby", mds_state))
        command("fs", "subvolume", "create", "shopfs", "orders", "--uid", str(os.getuid()),
                "--gid", str(os.getgid()))
        self.root = command("fs", "subvolume", "getpath", "shopfs", "orders") + "/"
        self.fs = cephfs.LibCephFS(rados_inst=client)
        self.fs.mount()

    def write(self, key, data):
        tmp = self.root + key + ".tmp"
        fd = self.fs.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
        try:
            require(self.fs.write(fd, data, 0) == len(data), "short write")
            self.fs.fsync(fd, False)
        finally:
            self.fs.close(fd)
        self.fs.rename(tmp, self.root + key)

    def get(self, key):
        fd = self.fs.open(self.root + key, os.O_RDONLY)
        try:
            return self.fs.read(fd, 0, 4096)
        finally:
            self.fs.close(fd)

    def swap(self):
        old, gid, standby = mds_state()
        command("mds", "ok-to-stop", gid)
        self.begin()
        require(mds_state() == (old, gid, standby), "MDS changed")
        command("mds", "fail", gid)

        def switched():
            now = mds_state()
            return now and now[0] == standby and now[1] != gid and now[2] == old and now

        now = wait_for("MDS 인계와 대기 복귀", switched, 65)
        print(f"rank 0 | {old} GID {gid} → {now[0]} GID {now[1]} | 대기 {old}")


PORTS = {"a": 8111, "b": 8112}


class GatewayProbe(Probe):
    """실습용 클라이언트가 두 주소 중 한 곳으로 보낸다. 프록시와 VIP는 없다."""
    def __init__(self, client):
        super().__init__(client)
        self.gate = threading.Condition()
        self.current = "a"
        self.busy = {"a": 0, "b": 0}
        self.key = json.loads(run("radosgw-admin", "-c", str(cfg), "user", "create",
                                  "--uid=lab", "--display-name=lab"))["keys"][0]
        print("RGW 시험 사용자 준비")
        for name in ("rgw.a", "rgw.b"):
            Path(name).mkdir()
            command("auth", "get-or-create", "client."+name, "mon", "allow rw",
                    "osd", "allow rwx", "mgr", "allow rw", "-o", "client."+name+".keyring")
            start(name)
            wait_for(name, lambda: self.online(name[-1]), 36)
        wait_for("RGW 포트", lambda: self.online("a") and self.online("b"))
        self.call("a", "PUT", "/receipts", b"")
        self.call("a", "PUT", "/receipts/ready", b"ready")
        self.check("b")

    @staticmethod
    def online(node):
        import socket
        try:
            with socket.create_connection(("127.0.0.1", PORTS[node]), timeout=1):
                return True
        except OSError:
            return False

    def call(self, node, method, path, data=None):
        # 이 컨테이너의 임시 사용자와 단순한 ASCII 키만 이용하는 S3 요청
        import base64
        from email.utils import formatdate
        import hmac
        import http.client
        date = formatdate(usegmt=True)
        raw = f"{method}\n\n\n{date}\n{path}".encode()
        sig = base64.b64encode(hmac.digest(self.key["secret_key"].encode(), raw, "sha1")).decode()
        headers = {"Date": date, "Authorization": "AWS " + self.key["access_key"] + ":" + sig}
        http = http.client.HTTPConnection("127.0.0.1", PORTS[node], timeout=12)
        try:
            http.request(method, path, body=data, headers=headers)
            response = http.getresponse()
            body = response.read()
            require(response.status // 100 == 2, f"RGW {node} HTTP {response.status}")
            return body
        finally:
            http.close()

    def check(self, node):
        path = "/receipts/probe-" + uuid.uuid4().hex
        self.call(node, "PUT", path, b"check")
        require(self.call(node, "GET", path) == b"check", "S3 준비 검사")
        require(self.call(node, "GET", "/receipts/ready") == b"ready", "기존 객체 대조")

    def send(self, method, key, data=None):
        with self.gate:
            node = self.current
            self.busy[node] += 1
        try:
            return self.call(node, method, "/receipts/" + key, data)
        finally:
            with self.gate:
                self.busy[node] -= 1
                self.gate.notify_all()

    def write(self, key, data):
        self.send("PUT", key, data)

    def get(self, key):
        return self.send("GET", key)

    def swap(self):
        self.begin()
        self.check("b")
        with self.gate:
            self.current = "b"
            require(self.gate.wait_for(lambda: not self.busy["a"], timeout=10), "진행 중 요청")
        print("새 요청 → b, a 진행 중 0")
        self.check("b")
        change("rgw.a")
        wait_for("RGW 복귀", lambda: self.online("a"))
        self.check("a")
        with self.gate:
            self.current = "a"
        print("a 직접 쓰기·읽기 성공 후 복귀")


result = 1
try:
    bootstrap()
    experiment()
    result = 0
except SystemExit as end:
    result = end.code
except Exception as e:
    import traceback
    traceback.print_exc()
    for f in sorted(work.glob("mon.a.file")) + list(work.glob("client.admin.file")):
        print(f.name, f.read_text(errors="replace")[-680:])
    if args.role == "rgw":
        for f in list(work.glob("*rgw*.file")) + list(work.glob("rgw.*.log")):
            print(f.name, f.read_text(errors="replace")[-650:])
    print(e)
    for name, proc in children.items():
        if proc.poll() is not None:
            print(name, Path(name + ".log").read_text(errors="replace")[-450:])
    if not isinstance(e, sp.TimeoutExpired):
        try:
            print(command("-s"))
        except Exception:
            pass
finally:
    for child in children.values():
        if child.poll() is None:
            child.terminate()
    # 일회용 컨테이너의 PID 1. 종료된 클러스터에 대한 클라이언트의 재연결 대기를 막는다.
    os._exit(result)
