# Amplitude LAB — 로컬 SDK 실측과 실제 테스트 프로젝트

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 사용자 행동, 이벤트, 네트워크 요청이 각각 몇 개인지 구분합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 행동 순서와 한 요청에 묶인 이벤트 수, 사용자 식별자를 대조합니다. 로컬 수집 결과와 실제 대시보드는 별개입니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 학습 순서](../learning-path.md) · [코스 개요](../README.md) · [HTTP 보조](http-lab.md) · [모바일](mobile-lab.md) · [검증 기록](validation.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 실제 Browser SDK가 이벤트를 언제·몇 번·어떤 ID로 보내는지 확인하고, 실제 테스트 프로젝트의 차트를 정답 집합과 비교 |
| 관련 강의 | [00](../lessons/00-overview-first-event.md)~[07](../lessons/07-research-capstone.md) 각 강의의 `## 5. LAB` |
| 구조 | [그림 0-1 물리 구조](../lessons/00-overview-first-event.md#2-구조): 헤드리스 Chrome의 SDK → 127.0.0.1:18091 기록 서버 → `/tmp/efl-amplitude/requests.jsonl` |
| 제약 | 기록 서버는 중복 제거·병합·차트를 하지 않음(정답은 `amp oracle`). 로컬 LAB 비용 0원, 실제 전송은 Free 플랜 안의 합성 3~10건 |

## 0. 로컬 LAB 명령 요약

저장소 루트에서 `source product-analytics/amplitude/labs/env.sh && lab_up` 뒤에 씁니다.

| 명령 | 하는 일 |
| --- | --- |
| `amp_sdk '단계;단계' [쿼리]` | 실제 SDK 실행. 단계: `track:이름{키=값,...}`, `user:ID`, `user:`(해제), `reset`, `identify:키=값`, `optout:1`·`optout:0`, `replay`, `wait:ms`, `flush` |
| 쿼리 | `qs=`(flushQueueSize), `iv=`(flushIntervalMillis), `retries=`(flushMaxRetries), `st=`(sessionTimeout), `gap=`(단계 간격 ms, 기본 50), `batch=1`, `device=` |
| `amp_mode 모드` | 기록 서버 응답: `ok`·`500`·`500-once`·`429`·`429-once`·`413`·`400`·`drop` |
| `amp steps` | SDK 단계별 사용자 ID·디바이스 ID·세션과 `track` 결과 code |
| `amp reqs` · `amp events [--fields ...]` | 받은 요청 한 줄씩 · 요청 안의 이벤트 표 |
| `amp ledger` | 앱 호출 → 건너뜀 → 전송 → 수락 → 거부 단계별 건수 |
| `amp validate PLAN [--strict]` | 트래킹 플랜 위반(플랜 밖 이벤트·속성, 필수 누락, 타입) |
| `amp oracle [--input F] [--funnel 'A>B>C'] [--retention S,R] ...` | 총수·고유 사용자·퍼널·리텐션 정답 계산(Amplitude ID 배정 규칙 단순화) |
| `lab_check` · `lab_down` | 정상 기능 한 묶음 확인 · 기록 서버 종료와 작업 폴더 삭제 |

`gap=0`이면 단계를 같은 자바스크립트 턴에서 연달아 실행합니다. 식별 정보가 처리 시점에 붙는 현상([LAB 3-2](../lessons/03-identity-sessions.md#lab-3-2-id는-전송-시점이-아니라-sdk-처리-시점에-붙는다))을 재현할 때만 씁니다.

## 1. 실제 테스트 프로젝트로 보내기

서버 쪽 동작(중복 제거·병합·차트)은 실제 프로젝트에서만 확인됩니다. 테스트 전용 프로젝트를 쓰고 회사 운영 프로젝트·실제 사용자 데이터는 쓰지 않습니다.

| 준비 | 내용 |
| --- | --- |
| 프로젝트 | Amplitude Free 플랜의 테스트 프로젝트(월 이벤트 200만 건까지 0원), 리전(US·EU) 확인 |
| API 키 | 화면의 password 칸에만 입력. 명령행·파일·스크린샷에 남기지 않음 |
| 앱 | [browser/index.html](browser/index.html): SDK 2.47.2를 공식 CDN에서 시작 버튼을 누를 때만 로드. 자동 수집·원격 설정 끔, 재시도 0, track 20회·5분 제한 |

<!-- lab: skip reason="실제 Amplitude 테스트 프로젝트·API 키와 브라우저 화면 필요" -->
```bash
python3 -m http.server 18765 --bind 127.0.0.1 --directory product-analytics/amplitude/labs/browser
# 브라우저에서 http://127.0.0.1:18765/ 열기, 종료는 Ctrl+C
```

1. 프로젝트 별칭(`lab-`로 시작)·리전·API 키를 넣고 허가 확인란을 체크한 뒤 시작합니다.
2. `합성 사용자 A 로그인` → `Product Viewed` → `Checkout Started` → `Purchase Completed` → `flush 요청`.
3. 화면 아래 원장의 `track_called` 3개와 `sdk_callback` code 200을 확인합니다.
4. 프로젝트의 **User Lookup**에서 합성 사용자의 이벤트 3개와 `lab_run_id`·`source=efl-browser-sdk`를 확인합니다.
5. Event Segmentation에서 각 이벤트 총수 1·고유 1, Funnel(This order, 고유 사용자, 전환 창 30분)에서 `1 → 1 → 1`을 확인합니다. 프로젝트 시간대는 바꾸지 않고 기록만 합니다.

## 2. 실제 프로젝트에서 해 볼 사건

각 사건은 새 페이지(새 run ID)에서 정상 3개를 먼저 확인한 뒤 진행합니다. 로컬 LAB에서 같은 현상을 먼저 본 강의를 함께 적었습니다.

| 사건 | 버튼 | 실제 프로젝트에서 확인할 것 | 로컬 LAB |
| --- | --- | --- | --- |
| 중복 계측 | `한 번의 View를 두 번 계측` | View 총수 +2, 고유는 그대로. 두 이벤트의 `insert_id`가 다름 | [LAB 7-1](../lessons/07-research-capstone.md#lab-7-1-사건-a-상품-조회가-두-배로-보인다) |
| 같은 ID 재전송 | `마지막 이벤트 같은 insert_id로 재전송` | 요청은 늘었지만 User Lookup의 이벤트는 그대로(서버 중복 제거) | [LAB 2-3](../lessons/02-sdk-delivery.md#lab-2-3-재시도는-같은-insert_id로-나간다) |
| 잘못된 로그아웃 | `user ID만 비우기` → View | 그 View가 A의 User Lookup에 들어감(마지막 사용자 귀속) | [LAB 3-1](../lessons/03-identity-sessions.md#lab-3-1-사용자-id만-비우면-다음-사람이-a로-세어진다) |
| 올바른 로그아웃 | `reset + 새 세션` → View | 새 디바이스의 익명 사용자로 들어감 | LAB 3-1 |
| opt-out | `opt-out 켜기` → View → `opt-out 끄기` → View | 켠 동안의 View는 없음(code 0), 끈 뒤 View는 들어옴 | [LAB 5-1](../lessons/05-quality-governance.md#lab-5-1-opt-out은-새-이벤트를-code-0으로-버린다) |
| 차트 정의 | 임시 차트에 잘못된 기간·필터 | 데이터는 그대로, 설정만 되돌리면 `1 → 1 → 1` | [LAB 7-3](../lessons/07-research-capstone.md#lab-7-3-사건-c-두-대시보드의-전환율이-다르다) |

결과는 [사건 기록 양식](../../../foundations/templates/incident-report.md)에 SDK 버전·리전·차트 정의·입력·관측·복구 검증 순서로 남깁니다.

## 3. 로컬 검사 한 번에 돌리기

```bash
python3 scripts/lab_run.py product-analytics/amplitude              # lab_up → 강의 00~07 LAB 실행·비교 → lab_check → lab_down
python3 scripts/lab_run.py product-analytics/amplitude 03           # 03 강의만
python3 scripts/lab_run.py product-analytics/amplitude --mode unit  # http_lab·웹 앱 단위 테스트
```
