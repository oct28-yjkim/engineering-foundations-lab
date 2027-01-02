// k6 포화점 찾기: 초당 요청 수(RPS)를 계단식으로 올리며 대기열이 갑자기 늘어나는 지점을 찾습니다.
// AWS 문서의 방법(워밍업 → 10·20·30… RPS 구간을 60초씩)을 실습용으로 줄였습니다.
//   k6 run -e TARGET=http://127.0.0.1:8000 -e MODEL=fake-llm -e STEP_SECONDS=20 saturation.js
import http from 'k6/http';
import { check } from 'k6';

const TARGET = __ENV.TARGET || 'http://127.0.0.1:8000';
const STEP = `${__ENV.STEP_SECONDS || 20}s`;
const RPS = (__ENV.RPS_STEPS || '2,4,6,8,10,12').split(',').map(Number);

export const options = {
  scenarios: {
    steps: {
      executor: 'ramping-arrival-rate',
      startRate: RPS[0],
      timeUnit: '1s',
      preAllocatedVUs: 50,
      maxVUs: 400,
      stages: RPS.flatMap((r) => [{ target: r, duration: '1s' }, { target: r, duration: STEP }]),
    },
  },
  thresholds: { http_req_failed: ['rate<0.01'] },
};

export default function () {
  const res = http.post(`${TARGET}/v1/completions`,
    JSON.stringify({ model: __ENV.MODEL || 'fake-llm', prompt: 'hello', max_tokens: 32 }),
    { headers: { 'Content-Type': 'application/json' }, timeout: '120s' });
  check(res, { 'status 200': (r) => r.status === 200 });
}
