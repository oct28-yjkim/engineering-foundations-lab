#!/usr/bin/env python3
"""NATS 강의용 작은 CLI — nats-py 2.16.0 위에서 Core·JetStream·KV·Object Store를 한 줄 명령으로.

공식 `nats` CLI(natscli)와 같은 일을 하지만, 강의에서 비교할 값을 매번 같은 모양으로 출력합니다.
JetStream 관리 명령은 SDK 래퍼 대신 `$JS.API.*` subject에 JSON 요청을 직접 보냅니다.
JetStream 관리도 결국 Core NATS의 request/reply라는 것을 그대로 보여 주기 위해서입니다.

연결 대상: 환경 변수 NATS_URL(쉼표로 여러 서버, 기본 nats://127.0.0.1:4222),
NATS_USER/NATS_PASSWORD 또는 --user/--password.

  nt pub SUBJECT DATA [--count N] [--id MSGID] [--header K:V]
  nt sub SUBJECT [--queue Q] [--count N] [--timeout S] [--tag TAG] [--ready FILE]
  nt req SUBJECT DATA [--timeout S]
  nt reply SUBJECT [--count N] [--tag TAG] [--ready FILE] [--delay S]
  nt slow SUBJECT [--limit N] [--publish N]      느린 구독자 실험(클라이언트 쪽 버림)
  nt drain SUBJECT [--publish N] [--close]        drain과 close 비교
  nt js pub SUBJECT DATA [--id MSGID] [--count N]
  nt stream add|info|ls|rm|get|purge|backup|restore|stepdown ...
  nt consumer add|info|next|rm ...
  nt kv add|put|get|update|create|del|purge|history|keys|watch ...
  nt obj add|put|get|info|ls|rm ...
  nt account
  nt server
"""
import argparse
import asyncio
import base64
import hashlib
import json
import os
import sys
import time

try:
    import nats
    from nats.errors import NoRespondersError, TimeoutError as NatsTimeout, SlowConsumerError
except ImportError:  # pragma: no cover - lab_up이 준비
    sys.exit("nats-py가 없습니다. source streaming/nats/labs/env.sh && lab_up 후 nt 함수를 쓰세요.")

ERRORS = []


def out(*a):
    print(*a, flush=True)


def dur(ns):
    """나노초 → 사람이 읽는 초 단위."""
    if not ns:
        return "0s"
    s = ns / 1e9
    return f"{s:g}s" if s < 120 else f"{s/60:g}m"


def secs(text):
    """'30s' '2m' '1h' '500ms' → 나노초."""
    if text in (None, "", "0"):
        return 0
    units = (("ms", 1e6), ("s", 1e9), ("m", 60e9), ("h", 3600e9), ("d", 86400e9))
    for u, mul in units:
        if text.endswith(u) and text[: -len(u)].replace(".", "", 1).isdigit():
            return int(float(text[: -len(u)]) * mul)
    return int(float(text) * 1e9)


async def connect(args, **kw):
    servers = (args.server or os.environ.get("NATS_URL") or "nats://127.0.0.1:4222").split(",")
    user = args.user or os.environ.get("NATS_USER")
    password = args.password or os.environ.get("NATS_PASSWORD")

    async def on_error(e):
        # 노드가 꺼져 있을 때 생기는 접속 오류(목록의 다음 서버로 넘어감)는 무시, 느린 소비자는 세기만 함
        if isinstance(e, (OSError, nats.errors.UnexpectedEOF)):
            return
        ERRORS.append(e)
        if not isinstance(e, SlowConsumerError):
            out(f"비동기 오류: {e}")

    opts = dict(servers=servers, name=getattr(args, "conn_name", None) or "nt", error_cb=on_error,
                connect_timeout=2, max_reconnect_attempts=kw.pop("max_reconnect", 0),
                allow_reconnect=kw.pop("allow_reconnect", False))
    if user:
        opts.update(user=user, password=password)
    opts.update(kw)
    return await nats.connect(**opts)


async def jsapi(nc, subject, body=None, timeout=3):
    """$JS.API 요청. 오류 응답이면 예외 대신 메시지를 내고 종료."""
    data = json.dumps(body).encode() if body is not None else b""
    try:
        msg = await nc.request("$JS.API." + subject, data, timeout=timeout)
    except NoRespondersError:
        sys.exit("오류: JetStream 응답 없음(서버가 -js 없이 떴거나 쿼럼이 없음)")
    except NatsTimeout:
        sys.exit(f"오류: $JS.API.{subject} 시간 초과({timeout}s)")
    resp = json.loads(msg.data or b"{}")
    if "error" in resp:
        err = resp["error"]
        sys.exit(f"오류: {err.get('description')} (code={err.get('code')}, err_code={err.get('err_code')})")
    return resp


# ---------------------------------------------------------------- Core

async def cmd_pub(args):
    nc = await connect(args)
    headers = dict(h.split(":", 1) for h in args.header) if args.header else None
    for i in range(1, args.count + 1):
        data = (b"x" * args.size) if args.size else args.data.replace("{i}", str(i)).encode()
        try:
            await nc.publish(args.subject, data, headers=headers)
        except nats.errors.MaxPayloadError:
            out(f"오류: 메시지 {len(data)} bytes가 서버 max_payload {nc.max_payload} bytes를 넘음(보내기 전에 클라이언트가 거부)")
            await nc.close()
            sys.exit(1)
    await nc.flush()
    await asyncio.sleep(0.2)  # 서버가 보낸 -ERR(권한 위반 등)를 받을 시간
    await nc.close()
    if ERRORS:
        sys.exit(1)
    out(f"보냄 {args.count}건 → {args.subject}")


async def cmd_sub(args):
    if args.reconnect:
        async def on_disc():
            if not nc.is_closed:
                out("연결 끊김")

        async def on_re():
            out(f"다시 연결: {nc.connected_url.netloc}")
        nc = await connect(args, allow_reconnect=True, max_reconnect=-1, reconnect_time_wait=0.5,
                           disconnected_cb=on_disc, reconnected_cb=on_re)
    else:
        nc = await connect(args)
    got = []
    done = asyncio.Event()
    tag = f"[{args.tag}] " if args.tag else ""

    async def cb(msg):
        got.append(msg)
        hdr = ""
        if msg.headers:
            hdr = " " + " ".join(f"{k}={v}" for k, v in sorted(msg.headers.items()))
        out(f"{tag}{msg.subject}: {msg.data.decode(errors='replace')}{hdr}")
        if args.count and len(got) >= args.count:
            done.set()

    await nc.subscribe(args.subject, queue=args.queue or "", cb=cb)
    await nc.flush()  # 서버가 SUB를 등록한 뒤에야 준비 완료
    if ERRORS:
        await nc.close()
        sys.exit(1)
    if args.ready:
        open(args.ready, "w").close()
    try:
        await asyncio.wait_for(done.wait(), timeout=args.timeout)
    except asyncio.TimeoutError:
        pass
    await nc.close()
    out(f"{tag}받음 {len(got)}건")


async def cmd_req(args):
    nc = await connect(args)
    t0 = time.perf_counter()
    try:
        msg = await nc.request(args.subject, args.data.encode(), timeout=args.timeout)
    except NoRespondersError:
        out("오류: no responders — 이 서브젝트를 구독한 응답자가 없음(서버가 즉시 503 상태로 알림)")
        await nc.close()
        sys.exit(1)
    except NatsTimeout:
        out(f"오류: 시간 초과 — {args.timeout}s 안에 응답 없음(응답자는 있었을 수도 있음)")
        await nc.close()
        sys.exit(1)
    ms = (time.perf_counter() - t0) * 1000
    out(f"응답: {msg.data.decode()}")
    if args.show_time:
        out(f"걸린 시간: {ms:.1f}ms")
    await nc.close()


async def cmd_reply(args):
    nc = await connect(args)
    n = 0
    done = asyncio.Event()
    tag = args.tag or "svc"

    async def cb(msg):
        nonlocal n
        n += 1
        if args.delay:
            await asyncio.sleep(args.delay)
        await msg.respond(f"{tag}:{msg.data.decode()}".encode())
        if args.count and n >= args.count:
            done.set()

    await nc.subscribe(args.subject, queue=args.queue or "", cb=cb)
    await nc.flush()
    if args.ready:
        open(args.ready, "w").close()
    try:
        await asyncio.wait_for(done.wait(), timeout=args.timeout)
    except asyncio.TimeoutError:
        pass
    await nc.drain()
    out(f"[{tag}] 응답 {n}건")


async def cmd_slow(args):
    """구독자의 대기열 한도(pending_msgs_limit)를 작게 두고 빠르게 보내면 클라이언트가 메시지를 버린다."""
    sub_nc = await connect(args, name="slow-sub")
    handled = 0

    async def cb(msg):
        nonlocal handled
        await asyncio.sleep(0.01)  # 처리 10ms: 초당 100건이 한계
        handled += 1

    sub = await sub_nc.subscribe(args.subject, cb=cb, pending_msgs_limit=args.limit)
    await sub_nc.flush()
    pub_nc = await connect(args, name="fast-pub")
    for i in range(args.publish):
        await pub_nc.publish(args.subject, b"x" * 16)
    await pub_nc.flush()
    await asyncio.sleep(1.5)
    slow = sum(isinstance(e, SlowConsumerError) for e in ERRORS)
    out(f"보냄 {args.publish}건, 대기열 한도 {args.limit}건")
    out(f"처리 {handled}건, 버림 {slow}건(버릴 때마다 SlowConsumerError 알림), 대기열에 남음 {sub.pending_msgs}건")
    out(f"처리+버림+남음 = {handled + slow + sub.pending_msgs} (보낸 수와 같아야 함)")
    await sub.unsubscribe()
    await sub_nc.close()
    await pub_nc.close()


async def cmd_drain(args):
    """처리 중인 메시지가 남았을 때 drain과 close의 차이."""
    nc = await connect(args, name="worker")
    handled = []

    async def cb(msg):
        await asyncio.sleep(0.05)
        handled.append(msg.data)

    await nc.subscribe(args.subject, cb=cb)
    await nc.flush()
    pub = await connect(args, name="pub")
    for i in range(args.publish):
        await pub.publish(args.subject, str(i).encode())
    await pub.flush()
    await asyncio.sleep(0.1)  # 메시지가 클라이언트 대기열에 도착할 시간
    if args.close:
        await nc.close()
        how = "close"
    else:
        await nc.drain()
        how = "drain"
    await asyncio.sleep(args.publish * 0.05 + 0.2)
    out(f"{how}: 보냄 {args.publish}건, 처리 완료 {len(handled)}건")
    await pub.close()


# ---------------------------------------------------------------- JetStream publish

async def cmd_js_pub(args):
    nc = await connect(args)
    js = nc.jetstream()
    for i in range(1, args.count + 1):
        data = args.data.replace("{i}", str(i))
        headers = {"Nats-Msg-Id": args.id.replace("{i}", str(i))} if args.id else None
        t0 = time.monotonic()
        try:
            ack = await js.publish(args.subject, data.encode(), headers=headers, timeout=args.timeout)
        except NoRespondersError:
            out(f"오류: no responders — {args.subject}를 담는 스트림이 없거나 쿼럼이 없음")
            await nc.close()
            sys.exit(1)
        except nats.js.errors.APIError as e:
            out(f"오류: {e.description} (err_code={e.err_code})")
            await nc.close()
            sys.exit(1)
        except (NatsTimeout, nats.js.errors.NoStreamResponseError):
            if time.monotonic() - t0 < args.timeout * 0.8:  # 즉시 실패 = 서버가 503 no responders를 보냄
                out(f"오류: no responders — {args.subject}를 받아 줄 스트림(리더)이 없음(서버가 즉시 503으로 알림)")
            else:
                out("오류: PubAck 없음 — 시간 안에 스트림 리더의 응답을 못 받음(저장됐는지 알 수 없음)")
            await nc.close()
            sys.exit(1)
        if not args.quiet:
            dup = " duplicate" if ack.duplicate else ""
            out(f"PubAck stream={ack.stream} seq={ack.seq}{dup}")
    await nc.close()
    if args.quiet:
        out(f"저장 요청 {args.count}건 완료 → {args.subject}")


# ---------------------------------------------------------------- stream

def stream_line(info):
    c, s = info["config"], info["state"]
    line = (f"stream {c['name']}: subjects={','.join(c.get('subjects') or [])} storage={c['storage']} "
            f"retention={c['retention']} replicas={c.get('num_replicas', 1)}")
    out(line)
    lim = []
    for k, label in (("max_msgs", "max_msgs"), ("max_bytes", "max_bytes"), ("max_msgs_per_subject", "max_per_subject")):
        if c.get(k, -1) not in (-1, 0):
            lim.append(f"{label}={c[k]}")
    if c.get("max_age"):
        lim.append(f"max_age={dur(c['max_age'])}")
    lim.append(f"discard={c.get('discard', 'old')}")
    lim.append(f"dupe_window={dur(c.get('duplicate_window', 0))}")
    out("  limits: " + " ".join(lim))
    out(f"  state: messages={s['messages']} bytes={s['bytes']} first_seq={s['first_seq']} "
        f"last_seq={s['last_seq']} consumers={s['consumer_count']}"
        + (f" deleted={s.get('num_deleted')}" if s.get("num_deleted") else ""))
    cl = info.get("cluster")
    if cl and cl.get("leader") and c.get("num_replicas", 1) > 1:
        peers = " ".join(f"{p['name']}({'current' if p.get('current') else 'behind'}"
                         f"{',offline' if p.get('offline') else ''})" for p in sorted(cl.get("replicas") or [], key=lambda p: p["name"]))
        out(f"  cluster: leader={cl['leader']} followers={peers}")
    elif cl and c.get("num_replicas", 1) > 1:
        out("  cluster: leader=없음")


async def cmd_stream(args):
    nc = await connect(args)
    a = args
    if a.action == "add":
        cfg = {"name": a.name, "subjects": a.subjects.split(","), "storage": a.storage,
               "retention": a.retention, "num_replicas": a.replicas, "discard": a.discard,
               "max_msgs": a.max_msgs, "max_bytes": a.max_bytes, "max_age": secs(a.max_age),
               "max_msgs_per_subject": a.max_per_subject, "duplicate_window": secs(a.dupe_window)}
        info = await jsapi(nc, f"STREAM.CREATE.{a.name}", cfg, timeout=5)
        stream_line(info)
    elif a.action == "info":
        stream_line(await jsapi(nc, f"STREAM.INFO.{a.name}"))
    elif a.action == "subjects":
        info = await jsapi(nc, f"STREAM.INFO.{a.name}", {"subjects_filter": ">"})
        for subj, n in sorted((info["state"].get("subjects") or {}).items()):
            out(f"{subj}: {n}")
    elif a.action == "ls":
        resp = await jsapi(nc, "STREAM.NAMES", {})
        for n in sorted(resp.get("streams") or []):
            out(n)
        out(f"stream {resp.get('total', 0)}개")
    elif a.action == "rm":
        await jsapi(nc, f"STREAM.DELETE.{a.name}")
        out(f"삭제: stream {a.name}")
    elif a.action == "purge":
        body = {"filter": a.subject} if a.subject else {}
        if a.keep is not None:
            body["keep"] = a.keep
        resp = await jsapi(nc, f"STREAM.PURGE.{a.name}", body)
        out(f"purge: {resp.get('purged', 0)}건 지움")
    elif a.action == "get":
        body = {"seq": a.seq} if a.seq else {"last_by_subj": a.subject}
        resp = await jsapi(nc, f"STREAM.MSG.GET.{a.name}", body)
        m = resp["message"]
        data = base64.b64decode(m.get("data", "")).decode(errors="replace")
        hdr = ""
        if m.get("hdrs"):
            raw = base64.b64decode(m["hdrs"]).decode(errors="replace").split("\r\n")[1:]
            hdr = " " + " ".join(h.replace(": ", "=") for h in raw if h)
        out(f"seq={m['seq']} subject={m['subject']} data={data}{hdr}")
    elif a.action == "stepdown":
        before = (await jsapi(nc, f"STREAM.INFO.{a.name}"))["cluster"].get("leader")
        await jsapi(nc, f"STREAM.LEADER.STEPDOWN.{a.name}", timeout=5)
        for _ in range(50):
            await asyncio.sleep(0.2)
            after = (await jsapi(nc, f"STREAM.INFO.{a.name}"))["cluster"].get("leader")
            if after and after != before:
                break
        out(f"리더 변경: {before} → {after}")
    elif a.action == "backup":
        await stream_backup(nc, a.name, a.file)
    elif a.action == "restore":
        await stream_restore(nc, a.file, a.name)
    await nc.close()


async def stream_backup(nc, name, path):
    """$JS.API.STREAM.SNAPSHOT: 서버가 deliver subject로 조각을 보내고, 받는 쪽이 조각마다 응답(흐름 제어)."""
    inbox = nc.new_inbox()
    chunks, done = [], asyncio.Event()

    async def cb(msg):
        if not msg.data:  # 빈 메시지 = 끝
            done.set()
            return
        chunks.append(msg.data)
        if msg.reply:
            await nc.publish(msg.reply, b"")

    sub = await nc.subscribe(inbox, cb=cb)
    meta = await jsapi(nc, f"STREAM.SNAPSHOT.{name}", {"deliver_subject": inbox, "chunk_size": 64 * 1024})
    await asyncio.wait_for(done.wait(), timeout=30)
    await sub.unsubscribe()
    blob = b"".join(chunks)
    with open(path, "wb") as f:
        f.write(blob)
    with open(path + ".json", "w") as f:
        json.dump({"config": meta["config"], "state": meta["state"]}, f)
    out(f"백업: stream {name} → {os.path.basename(path)} (조각 {len(chunks)}개, 메시지 {meta['state']['messages']}건)")


async def stream_restore(nc, path, name=None):
    meta = json.load(open(path + ".json"))
    cfg = meta["config"]
    if name:
        cfg["name"] = name
    resp = await jsapi(nc, f"STREAM.RESTORE.{cfg['name']}", {"config": cfg, "state": meta["state"]})
    subj = resp["deliver_subject"]
    data = open(path, "rb").read()
    step = 64 * 1024
    for i in range(0, len(data), step):
        await nc.request(subj, data[i:i + step], timeout=5)
    final = json.loads((await nc.request(subj, b"", timeout=30)).data)
    if "error" in final:
        sys.exit(f"오류: {final['error'].get('description')}")
    out(f"복원: stream {cfg['name']} 메시지 {final['state']['messages']}건 last_seq={final['state']['last_seq']}")


# ---------------------------------------------------------------- consumer

def consumer_line(ci):
    c = ci["config"]
    out(f"consumer {ci['name']}: ack={c.get('ack_policy')} ack_wait={dur(c.get('ack_wait'))} "
        f"max_deliver={c.get('max_deliver', -1)} filter={c.get('filter_subject') or '-'} "
        f"deliver={c.get('deliver_policy')}")
    d, f = ci.get("delivered", {}), ci.get("ack_floor", {})
    out(f"  delivered: stream_seq={d.get('stream_seq', 0)} consumer_seq={d.get('consumer_seq', 0)}")
    out(f"  ack_floor: stream_seq={f.get('stream_seq', 0)} consumer_seq={f.get('consumer_seq', 0)}")
    out(f"  num_ack_pending={ci.get('num_ack_pending', 0)} num_redelivered={ci.get('num_redelivered', 0)} "
        f"num_pending={ci.get('num_pending', 0)}")


async def cmd_consumer(args):
    nc = await connect(args)
    a = args
    if a.action == "add":
        cfg = {"durable_name": a.name, "ack_policy": a.ack, "deliver_policy": a.deliver,
               "max_deliver": a.max_deliver, "ack_wait": secs(a.ack_wait), "replay_policy": "instant"}
        if a.filter:
            cfg["filter_subject"] = a.filter
        if a.start_seq:
            cfg["deliver_policy"], cfg["opt_start_seq"] = "by_start_sequence", a.start_seq
        if a.backoff:
            cfg["backoff"] = [secs(x) for x in a.backoff.split(",")]
        if a.max_ack_pending:
            cfg["max_ack_pending"] = a.max_ack_pending
        ci = await jsapi(nc, f"CONSUMER.CREATE.{a.stream}.{a.name}", {"stream_name": a.stream, "config": cfg})
        consumer_line(ci)
    elif a.action == "info":
        consumer_line(await jsapi(nc, f"CONSUMER.INFO.{a.stream}.{a.name}"))
    elif a.action == "rm":
        await jsapi(nc, f"CONSUMER.DELETE.{a.stream}.{a.name}")
        out(f"삭제: consumer {a.stream}/{a.name}")
    elif a.action == "next":
        js = nc.jetstream()
        psub = await js.pull_subscribe_bind(durable=a.name, stream=a.stream)
        try:
            msgs = await psub.fetch(a.count, timeout=a.timeout)
        except NatsTimeout:
            msgs = []
        for m in msgs:
            md = m.metadata
            out(f"msg stream_seq={md.sequence.stream} consumer_seq={md.sequence.consumer} "
                f"delivered={md.num_delivered} pending={md.num_pending} "
                f"subject={m.subject} data={m.data.decode(errors='replace')} → {a.act.upper()}")
            if a.hold:  # 오래 걸리는 처리 흉내. --wpi면 1초마다 "아직 처리 중"(+WPI)을 보냄
                for _ in range(int(a.hold)):
                    await asyncio.sleep(1)
                    if a.wpi:
                        await m.in_progress()
                out(f"  {a.hold:g}초 처리 끝" + (" (1초마다 in_progress 보냄)" if a.wpi else ""))
            if a.act == "ack":
                await m.ack_sync()
            elif a.act == "nak":
                await m.nak(delay=a.nak_delay or None)
            elif a.act == "term":
                await m.term()
            elif a.act == "wpi":
                await m.in_progress()
        if not msgs:
            out("가져온 메시지 없음")
        await nc.flush()
    await nc.close()


# ---------------------------------------------------------------- KV / Object Store

async def cmd_kv(args):
    nc = await connect(args)
    js = nc.jetstream()
    a = args
    if a.action == "add":
        kv = await js.create_key_value(bucket=a.bucket, history=a.history, ttl=(secs(a.ttl) / 1e9) or None,
                                       replicas=a.replicas)
        st = await kv.status()
        out(f"bucket {a.bucket}: history={st.history} ttl={a.ttl or '0s'} stream=KV_{a.bucket}")
        await nc.close()
        return
    kv = await js.key_value(a.bucket)
    try:
        if a.action == "put":
            rev = await kv.put(a.key, a.value.encode())
            out(f"{a.key} = {a.value} (revision {rev})")
        elif a.action == "create":
            rev = await kv.create(a.key, a.value.encode())
            out(f"{a.key} = {a.value} (revision {rev}, 새로 만듦)")
        elif a.action == "update":
            rev = await kv.update(a.key, a.value.encode(), last=a.last)
            out(f"{a.key} = {a.value} (revision {rev}, 기대 revision {a.last} 일치)")
        elif a.action == "get":
            e = await kv.get(a.key)
            out(f"{a.key} = {e.value.decode()} (revision {e.revision})")
        elif a.action == "del":
            await kv.delete(a.key)
            out(f"삭제 표식: {a.key}")
        elif a.action == "purge":
            await kv.purge(a.key)
            out(f"purge: {a.key}의 이전 값 모두 제거")
        elif a.action == "history":
            for e in await kv.history(a.key):
                op = e.operation or "PUT"
                val = e.value.decode() if e.value else ""
                out(f"revision {e.revision}: {op} {val}".rstrip())
        elif a.action == "keys":
            try:
                keys = await kv.keys()
            except nats.js.errors.NoKeysError:
                keys = []
            out(" ".join(sorted(keys)) or "(키 없음)")
        elif a.action == "watch":
            w = await kv.watch(a.key, include_history=False)
            n = 0
            if a.ready:
                open(a.ready, "w").close()
            async for e in w:
                if e is None:  # 초기 값 전달 끝 표식
                    continue
                op = e.operation or "PUT"
                out(f"watch: {e.key} {op} {e.value.decode() if e.value else ''} (revision {e.revision})".replace("  ", " "))
                n += 1
                if n >= a.count:
                    break
            await w.stop()
    except nats.js.errors.KeyNotFoundError:
        out(f"오류: 키 없음 — {a.key}")
        await nc.close()
        sys.exit(1)
    except nats.js.errors.KeyWrongLastSequenceError as e:
        out(f"오류: revision 불일치 — {e.description}")
        await nc.close()
        sys.exit(1)
    except nats.js.errors.APIError as e:
        out(f"오류: {e.description} (err_code={e.err_code})")
        await nc.close()
        sys.exit(1)
    await nc.close()


async def cmd_obj(args):
    nc = await connect(args)
    js = nc.jetstream()
    a = args
    if a.action == "add":
        await js.create_object_store(bucket=a.bucket)
        out(f"object store {a.bucket}: stream=OBJ_{a.bucket}")
        await nc.close()
        return
    obs = await js.object_store(a.bucket)
    if a.action == "put":
        data = open(a.file, "rb").read()
        meta = nats.js.api.ObjectMeta(name=a.name or os.path.basename(a.file),
                                      options=nats.js.api.ObjectMetaOptions(max_chunk_size=a.chunk))
        info = await obs.put(meta.name, data, meta=meta)
        out(f"put {info.name}: size={info.size} chunks={info.chunks} digest={info.digest}")
    elif a.action == "get":
        res = await obs.get(a.name)
        data = res.data
        with open(a.file, "wb") as f:
            f.write(data)
        sha = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode()
        out(f"get {a.name}: {len(data)} bytes → {os.path.basename(a.file)} SHA-256={sha}")
    elif a.action == "info":
        info = await obs.get_info(a.name)
        out(f"{info.name}: size={info.size} chunks={info.chunks} digest={info.digest}")
    elif a.action == "ls":
        try:
            items = await obs.list()
        except nats.js.errors.NotFoundError:
            items = []
        for i in sorted(items, key=lambda x: x.name):
            out(f"{i.name} {i.size} bytes")
    elif a.action == "rm":
        await obs.delete(a.name)
        out(f"삭제: {a.name}")
    await nc.close()


async def cmd_account(args):
    nc = await connect(args)
    info = await jsapi(nc, "INFO")
    lim = info.get("limits", {})
    out(f"JetStream 계정: streams={info.get('streams')} consumers={info.get('consumers')} "
        f"memory={info.get('memory')} storage={info.get('storage')}")
    out(f"  한도: max_memory={lim.get('max_memory')} max_storage={lim.get('max_storage')} "
        f"max_streams={lim.get('max_streams')} max_consumers={lim.get('max_consumers')}")
    await nc.close()


async def cmd_server(args):
    nc = await connect(args)
    out(f"연결: {nc.connected_url.netloc} server_name={nc._server_info.get('server_name')} "
        f"version={nc._server_info.get('version')} jetstream={nc._server_info.get('jetstream', False)} "
        f"max_payload={nc.max_payload}")
    await nc.close()


# ---------------------------------------------------------------- parser

def build():
    p = argparse.ArgumentParser(prog="nt", description=__doc__.split("\n")[0])
    p.add_argument("--server", help="nats://host:port[,...] (기본 NATS_URL)")
    p.add_argument("--user")
    p.add_argument("--password")
    p.add_argument("--conn-name", dest="conn_name", help="서버에 보일 연결 이름")
    sp = p.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("pub")
    s.add_argument("subject"); s.add_argument("data")
    s.add_argument("--count", type=int, default=1)
    s.add_argument("--header", action="append")
    s.add_argument("--size", type=int, default=0, help="DATA 대신 이 크기(bytes)의 본문")
    s.set_defaults(fn=cmd_pub)

    s = sp.add_parser("sub")
    s.add_argument("subject")
    s.add_argument("--queue"); s.add_argument("--count", type=int, default=0)
    s.add_argument("--timeout", type=float, default=5); s.add_argument("--ready")
    s.add_argument("--tag", help="출력 앞에 붙일 이름")
    s.add_argument("--reconnect", action="store_true", help="끊기면 다시 연결(서버 목록 순회)")
    s.set_defaults(fn=cmd_sub)

    s = sp.add_parser("req")
    s.add_argument("subject"); s.add_argument("data")
    s.add_argument("--timeout", type=float, default=2)
    s.add_argument("--show-time", action="store_true")
    s.set_defaults(fn=cmd_req)

    s = sp.add_parser("reply")
    s.add_argument("subject")
    s.add_argument("--queue"); s.add_argument("--count", type=int, default=0)
    s.add_argument("--timeout", type=float, default=10); s.add_argument("--ready")
    s.add_argument("--delay", type=float, default=0); s.add_argument("--tag")
    s.set_defaults(fn=cmd_reply)

    s = sp.add_parser("slow")
    s.add_argument("subject")
    s.add_argument("--limit", type=int, default=10); s.add_argument("--publish", type=int, default=1000)
    s.set_defaults(fn=cmd_slow)

    s = sp.add_parser("drain")
    s.add_argument("subject")
    s.add_argument("--publish", type=int, default=5); s.add_argument("--close", action="store_true")
    s.set_defaults(fn=cmd_drain)

    js = sp.add_parser("js").add_subparsers(dest="jscmd", required=True)
    s = js.add_parser("pub")
    s.add_argument("subject"); s.add_argument("data")
    s.add_argument("--id"); s.add_argument("--count", type=int, default=1)
    s.add_argument("--timeout", type=float, default=3); s.add_argument("--quiet", action="store_true")
    s.set_defaults(fn=cmd_js_pub)

    st = sp.add_parser("stream").add_subparsers(dest="action", required=True)
    s = st.add_parser("add")
    s.add_argument("name"); s.add_argument("--subjects", required=True)
    s.add_argument("--storage", choices=["file", "memory"], default="file")
    s.add_argument("--retention", choices=["limits", "interest", "workqueue"], default="limits")
    s.add_argument("--replicas", type=int, default=1)
    s.add_argument("--discard", choices=["old", "new"], default="old")
    s.add_argument("--max-msgs", type=int, default=-1); s.add_argument("--max-bytes", type=int, default=-1)
    s.add_argument("--max-age", default="0"); s.add_argument("--max-per-subject", type=int, default=-1)
    s.add_argument("--dupe-window", default="2m")
    for name in ("info", "rm", "stepdown", "subjects"):
        st.add_parser(name).add_argument("name")
    st.add_parser("ls")
    s = st.add_parser("purge"); s.add_argument("name"); s.add_argument("--subject"); s.add_argument("--keep", type=int)
    s = st.add_parser("get"); s.add_argument("name"); s.add_argument("--seq", type=int); s.add_argument("--subject")
    s = st.add_parser("backup"); s.add_argument("name"); s.add_argument("file")
    s = st.add_parser("restore"); s.add_argument("file"); s.add_argument("--name")
    p._subparsers._group_actions[0].choices["stream"].set_defaults(fn=cmd_stream)

    co = sp.add_parser("consumer").add_subparsers(dest="action", required=True)
    s = co.add_parser("add")
    s.add_argument("stream"); s.add_argument("name")
    s.add_argument("--ack", choices=["explicit", "all", "none"], default="explicit")
    s.add_argument("--deliver", choices=["all", "new", "last", "last_per_subject"], default="all")
    s.add_argument("--start-seq", type=int); s.add_argument("--filter")
    s.add_argument("--ack-wait", default="30s"); s.add_argument("--max-deliver", type=int, default=-1)
    s.add_argument("--backoff"); s.add_argument("--max-ack-pending", type=int)
    for name in ("info", "rm"):
        s = co.add_parser(name); s.add_argument("stream"); s.add_argument("name")
    s = co.add_parser("next")
    s.add_argument("stream"); s.add_argument("name")
    s.add_argument("--count", type=int, default=1); s.add_argument("--timeout", type=float, default=1)
    s.add_argument("--act", choices=["ack", "nak", "term", "wpi", "none"], default="ack")
    s.add_argument("--nak-delay", type=float, default=0)
    s.add_argument("--hold", type=float, default=0); s.add_argument("--wpi", action="store_true")
    p._subparsers._group_actions[0].choices["consumer"].set_defaults(fn=cmd_consumer)

    kv = sp.add_parser("kv").add_subparsers(dest="action", required=True)
    s = kv.add_parser("add"); s.add_argument("bucket")
    s.add_argument("--history", type=int, default=1); s.add_argument("--ttl", default="")
    s.add_argument("--replicas", type=int, default=1)
    for name in ("put", "create"):
        s = kv.add_parser(name); s.add_argument("bucket"); s.add_argument("key"); s.add_argument("value")
    s = kv.add_parser("update"); s.add_argument("bucket"); s.add_argument("key"); s.add_argument("value")
    s.add_argument("--last", type=int, required=True)
    for name in ("get", "del", "purge", "history"):
        s = kv.add_parser(name); s.add_argument("bucket"); s.add_argument("key")
    kv.add_parser("keys").add_argument("bucket")
    s = kv.add_parser("watch"); s.add_argument("bucket"); s.add_argument("key", nargs="?", default=">")
    s.add_argument("--count", type=int, default=1); s.add_argument("--ready")
    p._subparsers._group_actions[0].choices["kv"].set_defaults(fn=cmd_kv)

    ob = sp.add_parser("obj").add_subparsers(dest="action", required=True)
    ob.add_parser("add").add_argument("bucket")
    s = ob.add_parser("put"); s.add_argument("bucket"); s.add_argument("file")
    s.add_argument("--name"); s.add_argument("--chunk", type=int, default=128 * 1024)
    s = ob.add_parser("get"); s.add_argument("bucket"); s.add_argument("name"); s.add_argument("file")
    for name in ("info", "rm"):
        s = ob.add_parser(name); s.add_argument("bucket"); s.add_argument("name")
    ob.add_parser("ls").add_argument("bucket")
    p._subparsers._group_actions[0].choices["obj"].set_defaults(fn=cmd_obj)

    sp.add_parser("account").set_defaults(fn=cmd_account)
    sp.add_parser("server").set_defaults(fn=cmd_server)
    return p


def main(argv=None):
    args = build().parse_args(argv)
    try:
        asyncio.run(args.fn(args))
    except nats.errors.NoServersError:
        sys.exit("오류: 서버에 연결할 수 없음(nats_up을 먼저 실행했나요?)")
    except nats.errors.Error as e:
        sys.exit(f"오류: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
