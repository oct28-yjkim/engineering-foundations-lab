// 사용자 JWT를 그대로 넘겨 Data API를 부르는 함수.
// 같은 코드라도 어떤 Authorization으로 불렀는지에 따라 RLS 결과가 달라지는 것을 보여 줍니다.
const URL_ = Deno.env.get("SUPABASE_URL")!;          // 게이트웨이 내부 주소(http://gateway:8000)
const ANON = Deno.env.get("SUPABASE_ANON_KEY")!;

Deno.serve(async (req: Request) => {
  const auth = req.headers.get("authorization") ?? `Bearer ${ANON}`;
  const claims = JSON.parse(atob(auth.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
  const r = await fetch(`${URL_}/rest/v1/notes?select=id,title&order=id`, {
    headers: { apikey: ANON, authorization: auth },
  });
  return Response.json({ role: claims.role, sub: claims.sub ?? null, status: r.status, notes: await r.json() });
});
