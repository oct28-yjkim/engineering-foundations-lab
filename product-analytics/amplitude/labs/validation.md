# Amplitude LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[기본 LAB](README.md) · [lab.yaml](lab.yaml)

## 2026-12-06 — 강의 표준 재작성과 로컬 SDK LAB

| 항목 | 값 |
| --- | --- |
| 환경 | Ubuntu 24.04 클라우드 컨테이너, Python 3.13.18, Node 22.23.5, Google Chrome for Testing 158 |
| SDK | `@amplitude/analytics-browser` 2.47.2(npm 레지스트리 tarball, SHA-1 `dbedbbf8d1c36ae4038b6bd5b5ecbf866495c6ef`), UMD 빌드 `lib/scripts/amplitude-min.umd.js` |
| 소스 대조 | Amplitude-TypeScript 고정 커밋 `21b55e2576a33ca7b64d0136bc83e0389a9098ad`의 `context.ts`·`timeline.ts`·`destination.ts` |
| 러너 | `python3 scripts/lab_run.py product-analytics/amplitude` → 강의 00~07 블록 47개 통과, 실패·불일치 0, 건너뜀 1(실제 프로젝트 전송), `lab_check`·`lab_down` 정상, 약 18초 |
| 단위 테스트 | `--mode unit` → Python 29개(`test_http_lab.py` 22 + `test_amp.py` 7), Node `test_core.mjs` 통과 |
| 정적 검사 | `scripts/lab_lint.py` 경고 0, `scripts/content_lint.py product-analytics/amplitude` 경고 0 |

### 실제 SDK로 확인한 동작

| 강의 LAB | 확인한 동작 |
| --- | --- |
| 0-2·0-3 | `track` 3번 → 요청 1개(기본 `flushIntervalMillis` 1초 대기 후 배치) |
| 2-1 | `flushQueueSize=2`, 이벤트 5개 → 요청 3개(2·2·1) |
| 2-2 | `flushIntervalMillis` 10분이면 `flush()` 전 이벤트만 전송 |
| 2-3·6-1 | 500·429 다음 재시도에 같은 `insert_id` |
| 2-4 | 계속 500이면 요청 5개 뒤 code 500 "Event rejected due to exceeded retry count" |
| 2-5 | 413마다 `flushQueueSize` 절반 → 4개 배치 4번, 2개 배치 2번, 이후 500 |
| 2-6 | `missing_field` 400이면 재시도 없이 code 400 |
| 3-1 | `setUserId(undefined)`는 디바이스 ID 유지, `reset()`은 새 UUID·세션 유지 |
| 3-2 | 같은 턴(`gap=0`)에서 `reset()`하면 앞 이벤트까지 새 디바이스 ID·사용자 ID 없음 |
| 3-3 | `sessionTimeout` 1초에서 2초 쉬면 새 `session_id` |
| 5-1·5-2 | opt-out 중 이벤트 code 0, opt-out 직전 큐에 있던 이벤트는 opt-out 뒤 전송 |
| 6-2 | `useBatch: true` → `/batch` 경로 |

### 하지 않은 것

- 실제 Amplitude 프로젝트 전송(웹 앱·`http_lab.py --send-to-test-project`): API 키가 없어 실행하지 않았습니다. 서버 쪽 중복 제거·병합·차트 숫자는 `amp oracle`의 계산(공식 문서 규칙)이고 실측이 아닙니다.
- 모바일 SDK(iOS·Android), `autocapture` 세션 이벤트(`session_start`), 탭 종료 뒤 `localStorage` 미전송 이벤트 재전송.
- 재시도 사이 대기 시간(헤드리스 Chrome 가상 시간이라 실제 간격은 측정하지 않음, 소스상 시도 횟수 × 1초).

## 2026-10-04 — 최초 검증(옛 형식)

HTTP fixture 단위 테스트 22개, 웹 controller 테스트 11개, `node --check`, 공식 문서 URL 38개 HTTP 200, Browser SDK 2.47.2 CDN·태그 SHA 확인. 실제 수집 엔드포인트로는 보내지 않았습니다.
