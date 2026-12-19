// 가장 작은 Edge Function. 외부 모듈 없이 Deno 표준 API만 씁니다.
Deno.serve(async (req: Request) => {
  const body = req.method === "POST" ? await req.json().catch(() => ({})) : {};
  return Response.json({ message: `hello ${body.name ?? "world"}`, runtime: "edge-runtime", deno: Deno.version.deno });
});
