// Edge Functions 메인 서비스(라우터). 공식 self-hosted의 functions/main/index.ts를 줄인 것.
// 요청 경로 /<함수 이름>/... 를 보고 /home/deno/functions/<함수 이름> 을 사용자 워커(격리된 V8 isolate)로 띄워 넘깁니다.
// VERIFY_JWT=true 이면 Authorization: Bearer <JWT> 의 HS256 서명과 만료를 먼저 검사합니다.
const JWT_SECRET = Deno.env.get("JWT_SECRET") ?? "";
const VERIFY_JWT = Deno.env.get("VERIFY_JWT") === "true";

function b64url(s: string): Uint8Array {
  const b = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (s.length % 4)) % 4));
  return Uint8Array.from(b, (c) => c.charCodeAt(0));
}

async function verify(token: string): Promise<string | null> {
  const [h, p, s] = token.split(".");
  if (!h || !p || !s) return "형식 오류";
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(JWT_SECRET),
    { name: "HMAC", hash: "SHA-256" }, false, ["verify"]);
  const ok = await crypto.subtle.verify("HMAC", key, b64url(s), new TextEncoder().encode(`${h}.${p}`));
  if (!ok) return "서명 불일치";
  const claims = JSON.parse(new TextDecoder().decode(b64url(p)));
  if (claims.exp && claims.exp < Date.now() / 1000) return "만료";
  return null;
}

const json = (body: unknown, status: number) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

Deno.serve(async (req: Request) => {
  const name = new URL(req.url).pathname.split("/")[1];
  if (!name) return json({ msg: "함수 이름이 없습니다" }, 400);
  if (VERIFY_JWT) {
    const token = (req.headers.get("authorization") ?? "").replace(/^Bearer /i, "");
    const why = token ? await verify(token).catch(() => "형식 오류") : "Authorization 헤더 없음";
    if (why) return json({ msg: `Invalid JWT: ${why}` }, 401);
  }
  try {
    const worker = await EdgeRuntime.userWorkers.create({
      servicePath: `/home/deno/functions/${name}`,
      memoryLimitMb: 150,
      workerTimeoutMs: 60_000,
      noModuleCache: false,
      envVars: Object.entries(Deno.env.toObject()),
    });
    return await worker.fetch(req);
  } catch (e) {
    return json({ msg: `함수 실행 실패: ${e}` }, 500);
  }
});
