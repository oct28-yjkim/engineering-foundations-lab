// Sentry LAB 공용 도구 — 메모리 transport와 가짜 Relay(루프백 HTTP 수신기).
// lab_up이 lab-workspaces/sentry-sdk로 복사합니다. 외부 네트워크·실제 DSN·계정을 쓰지 않습니다.
import http from 'node:http';
import zlib from 'node:zlib';
import { parseEnvelope } from '@sentry/core';

// 1) 메모리 transport: SDK가 만든 envelope를 배열에 쌓기만 하고 HTTP를 보내지 않습니다.
export function memoryTransport(store) {
  return () => ({
    send(envelope) {
      store.push(structuredClone(envelope));
      return Promise.resolve({ statusCode: 200 });
    },
    flush: () => Promise.resolve(true),
  });
}

// envelope 배열 → item 목록, item type 목록
export const itemsOf = envelopes => envelopes.flatMap(([, items]) => items);
export const typesOf = envelopes => itemsOf(envelopes).map(([header]) => header.type);
export const countBy = list => list.reduce((acc, k) => ({ ...acc, [k]: (acc[k] ?? 0) + 1 }), {});

// 2) 가짜 Relay: 127.0.0.1의 빈 포트에서 envelope 요청을 받아 기록합니다.
//    respond(n, envelope) → { status, headers, delayMs }로 응답(429·지연 등)을 바꿀 수 있습니다.
export async function startRelay(respond = () => ({ status: 200 })) {
  const requests = [];
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on('data', c => chunks.push(c));
    req.on('end', () => {
      let body = Buffer.concat(chunks);
      if (req.headers['content-encoding'] === 'gzip') body = zlib.gunzipSync(body);
      const envelope = parseEnvelope(body);
      const url = new URL(req.url, 'http://relay');
      requests.push({ path: url.pathname, query: Object.fromEntries(url.searchParams), headers: req.headers, bytes: body, envelope });
      const r = respond(requests.length, envelope) ?? {};
      setTimeout(() => {
        res.writeHead(r.status ?? 200, r.headers ?? {});
        res.end('{}');
      }, r.delayMs ?? 0);
    });
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  return {
    port,
    dsn: `http://labpublickey@127.0.0.1:${port}/1`,
    requests,
    close: () => new Promise(resolve => { server.closeAllConnections?.(); server.close(resolve); }),
  };
}
