// 실제 Amplitude Browser SDK를 로컬 기록 서버(capture_server.py)로 보내는 하네스.
// URL: /harness.html?steps=<단계;단계;...>&qs=<flushQueueSize>&iv=<flushIntervalMillis>&retries=<flushMaxRetries>&st=<sessionTimeout>&gap=<단계 간격 ms, 기본 50>&batch=1(Batch API 경로)
// 단계: track:<이벤트>[{키=값,...}]  user:<ID>(빈 값이면 해제)  reset  identify:<키>=<값>  optout:1|0
//       replay(마지막 이벤트를 같은 insert_id로 다시)  wait:<ms>  flush  session:<ms epoch>
const q = new URLSearchParams(location.search);
const num = (k, d) => (q.has(k) ? Number(q.get(k)) : d);
const log = [];
const amp = window.amplitude.createInstance();
const pending = [];
let last = null;
let seq = 0;

function state() {
  return { user_id: amp.getUserId() ?? null, device_id: amp.getDeviceId(), session_id: amp.getSessionId() ?? null };
}
function record(step, promise) {
  const n = ++seq;
  log.push({ n, step, ...state() });
  if (promise) {
    pending.push(Promise.resolve(promise).then(r => {
      Object.assign(log.find(x => x.n === n), { code: r?.code ?? null, message: r?.message ?? null });
    }));
  }
}
function props(text) {
  const out = {};
  for (const pair of (text || '').split(',').filter(Boolean)) {
    const [k, v] = pair.split('=');
    out[k] = /^-?\d+(\.\d+)?$/.test(v) ? Number(v) : v;
  }
  return out;
}

await amp.init('LAB_LOCAL_KEY_000', undefined, {
  serverUrl: `${location.origin}${q.get('batch') === '1' ? '/batch' : '/2/httpapi'}`, useBatch: q.get('batch') === '1',
  autocapture: false,
  fetchRemoteConfig: false, remoteConfig: { fetchRemoteConfig: false },
  identityStorage: 'none', deviceId: q.get('device') || 'lab-device-a',
  flushQueueSize: num('qs', 30), flushIntervalMillis: num('iv', 1000), flushMaxRetries: num('retries', 5),
  sessionTimeout: num('st', 1800000), logLevel: 0,
  trackingOptions: { ipAddress: false, language: false, platform: false },
}).promise;
record('init');

const gap = num('gap', 50); // 단계 사이 간격(ms). 사람이 버튼을 누르는 간격처럼 이벤트 루프에 차례를 줍니다
for (const step of (q.get('steps') || '').split(';').filter(Boolean)) {
  if (gap > 0) await new Promise(r => setTimeout(r, gap));
  const [cmd, ...rest] = step.split(':');
  const arg = rest.join(':');
  if (cmd === 'track') {
    const m = arg.match(/^([^{]+)(?:\{(.*)\})?$/);
    const name = m[1].trim();
    const p = m[2];
    const options = { insert_id: crypto.randomUUID() };
    last = { name, p: props(p), options };
    record(step, amp.track(name, props(p), { ...options }).promise);
  } else if (cmd === 'replay') {
    record(step, amp.track(last.name, last.p, { ...last.options }).promise);
  } else if (cmd === 'user') {
    amp.setUserId(arg || undefined); record(step);
  } else if (cmd === 'reset') {
    amp.reset(); record(step);
  } else if (cmd === 'identify') {
    const [k, v] = arg.split('=');
    const id = new window.amplitude.Identify(); id.set(k, v);
    record(step, amp.identify(id).promise);
  } else if (cmd === 'optout') {
    amp.setOptOut(arg === '1'); record(step);
  } else if (cmd === 'wait') {
    await new Promise(r => setTimeout(r, Number(arg))); record(step);
  } else if (cmd === 'flush') {
    record(step, amp.flush().promise);
  } else if (cmd === 'session') {
    amp.setSessionId(Number(arg)); record(step);
  } else {
    record(`unknown:${step}`);
  }
}
await Promise.race([Promise.all(pending), new Promise(r => setTimeout(r, num('budget', 60000)))]);
await fetch('/_result', { method: 'POST', body: JSON.stringify(log) });
document.getElementById('out').textContent = 'done';
