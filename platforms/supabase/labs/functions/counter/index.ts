// 워커 전역 변수는 워커가 살아 있는 동안만 남습니다(영속 저장소가 아님).
let calls = 0;
const startedAt = new Date().toISOString();
Deno.serve(() => Response.json({ calls: ++calls, worker_started_at: startedAt }));
