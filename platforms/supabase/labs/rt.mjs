// Supabase Realtime 최소 클라이언트(Node 22 내장 WebSocket, 외부 패키지 없음). Phoenix 채널 프로토콜 1.0.0.
//
// 사용(env.sh의 sbrt가 node로 실행):
//   sbrt listen 채널 [--table T] [--event INSERT|UPDATE|DELETE|*] [--private] [--presence 이름] [--seconds N] [--max N]
//     --seconds: 최대 대기 시간(기본 5초), --max: postgres_changes를 N개 받으면 바로 종료
//   sbrt send   채널 이벤트 'JSON'  [--private]      # WebSocket으로 Broadcast 한 번 보내고 종료
// 공통: --token JWT (기본: TOKEN 환경 변수, 없으면 anon 키)
// 출력: 받은 이벤트를 한 줄씩. postgres_changes는 "change 타입 테이블 record", broadcast는 "broadcast 이벤트 payload"
const [cmd, channel, ...rest] = process.argv.slice(2);
const opt = { table: null, event: "*", private: false, presence: null, seconds: 5, max: 0, token: null };
let changes = 0;
const pos = [];
for (let i = 0; i < rest.length; i++) {
  const a = rest[i];
  if (a === "--private") opt.private = true;
  else if (a.startsWith("--")) opt[a.slice(2)] = rest[++i];
  else pos.push(a);
}
const ANON = process.env.SB_ANON_KEY;
const token = opt.token || process.env.TOKEN || ANON;
const base = (process.env.SB_URL || "http://127.0.0.1:8000").replace(/^http/, "ws");
const ws = new WebSocket(`${base}/realtime/v1/websocket?apikey=${ANON}&vsn=1.0.0`);
const topic = `realtime:${channel}`;
let ref = 0;
let joined = false;
const systemSeen = new Set();
const send = (event, payload, t = topic) => ws.send(JSON.stringify({ topic: t, event, payload, ref: String(++ref), join_ref: "1" }));
const out = (...a) => console.log(a.map((x) => (typeof x === "string" ? x : JSON.stringify(x))).join(" "));

ws.onopen = () => {
  const config = { broadcast: { self: true, ack: true }, presence: { key: opt.presence || "" }, private: opt.private };
  if (opt.table) config.postgres_changes = [{ event: opt.event, schema: "public", table: opt.table }];
  send("phx_join", { config, access_token: token });
  setInterval(() => send("heartbeat", {}, "phoenix"), 20000).unref();
};

ws.onmessage = (m) => {
  const { event, payload } = JSON.parse(m.data);
  if (event === "phx_reply" && payload.status !== "ok") { out("join_error", payload.response); process.exit(1); }
  if (event === "phx_reply" && payload.response?.postgres_changes !== undefined && cmd === "listen") {
    joined = true;
    out("joined", channel, opt.private ? "private" : "public");
    if (opt.presence) send("presence", { type: "presence", event: "track", payload: { name: opt.presence } });
    if (opt.table) return; // postgres_changes는 system 메시지(subscribed)를 기다림
    out("ready");
  }
  if (event === "phx_reply" && cmd === "send" && payload.response?.postgres_changes !== undefined) {
    send("broadcast", { type: "broadcast", event: pos[0], payload: JSON.parse(pos[1] || "{}") });
    setTimeout(() => { out("sent", pos[0]); process.exit(0); }, 500);
  }
  if (event === "system" && payload.extension === "postgres_changes" && !systemSeen.has(payload.status)) {
    systemSeen.add(payload.status); // 같은 상태 알림이 반복되면 한 번만 출력
    out("system", payload.status, payload.message);
    if (payload.status === "ok") out("ready");
  }
  if (event === "postgres_changes") {
    const d = payload.data;
    out("change", d.type, d.table, d.record ?? {}, d.type !== "INSERT" ? { old: d.old_record } : "");
    if (Number(opt.max) && ++changes >= Number(opt.max)) process.exit(0);
  }
  if (event === "broadcast") out("broadcast", payload.event, payload.payload);
  if (event === "presence_state") out("presence_state", Object.keys(payload).sort());
  if (event === "presence_diff") out("presence_diff", { joins: Object.keys(payload.joins).sort(), leaves: Object.keys(payload.leaves).sort() });
  if (event === "phx_error" || event === "phx_close") { out(event, payload); process.exit(1); }
};
ws.onerror = (e) => { out("ws_error", e.message || String(e)); process.exit(1); };
if (cmd === "listen") setTimeout(() => { if (!joined) out("not_joined"); process.exit(0); }, Number(opt.seconds) * 1000);
else setTimeout(() => { out("timeout"); process.exit(1); }, 10000);
