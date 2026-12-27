# Sentry — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 오류 번호를 받은 뒤에도 사건이 화면에 없을 수 있을까?

**Why can an error ID exist without a visible issue?**

**해설 / Reading**　입문 / Intro

앱이 오류에 번호를 붙이고 전송을 기다리는 사이 종료됐습니다. 번호가 있다는 사실만으로 서버가 받았다고 말할 수 없습니다.

An app assigns an event ID and exits before sending the event. The ID alone cannot prove receipt.

수집 확인이 있다면 기존 이슈에 묶였는지 확인하세요. 이벤트가 세 건 늘어도 새 이슈가 하나도 생기지 않을 수 있습니다.

If ingestion succeeded, check grouping. Three events can arrive without creating a new issue.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

릴리스와 그룹 기준을 바꾸고 이벤트 수와 이슈 수를 구분한다.

Compare event and issue counts under different releases and grouping rules.

[과제 자료 / Exercise material](lessons/04-grouping-sourcemaps-releases.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-event.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

Sentry는 SDK(앱 안), Relay(수집 입구), Kafka와 소비자(처리), 저장소(PostgreSQL·ClickHouse·SeaweedFS), web(UI)이 이어진 시스템입니다. 그래서 이 코스는 **신호 하나가 지나는 순서대로 구성 요소를 하나씩 파고드는 기본 트랙(00~07)**과, 그 위에서 계약·반례·소스를 다루는 **심화 트랙(S01~S14)**으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀입니다([강의 표준](../../foundations/lesson-standard.md)).

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 실제 뜻으로 정리한 표 |
| 2 | 구조 | 물리 구조(어디서 실행되나)와 논리 구조(무엇이 무엇과 연결되나) 그림, 구성 요소 표 |
| 3 | 동작 흐름 | 요청 하나가 처리되는 순서(시퀀스 그림)와 단계 설명 |
| 4 | 기능 한눈에 | 주요 기능과 대표 API·설정 |
| 5 | LAB | 복사해 실행하는 bash 블록과 실제 실행으로 확인한 예상 출력 |
| 6 | 제약사항과 주의점 | 제약 · 이유 · 대처 |
| 7 | 문제 해결 | 증상 · 원인 · 확인 명령 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | bash가 되는 Ubuntu·Amazon Linux·macOS, Windows는 WSL2 Ubuntu |
| 도구 | Node.js 20.19 이상과 npm(Ubuntu는 [NodeSource](https://github.com/nodesource/distributions) 또는 `nvm`, Amazon Linux 2023은 `sudo dnf install -y nodejs20`), git |
| 설치 | 저장소 루트에서 `source observability/sentry/labs/env.sh && lab_up` → `lab-workspaces/sentry-sdk`에 `@sentry/node` 11.23.0, esbuild 0.28.2 고정 설치(약 30MB) |
| 계정 | 필요 없음. LAB은 메모리 트랜스포트와 127.0.0.1 가짜 Relay([kit.mjs](labs/kit.mjs))로 실행 |
| 비용 | 0원 |
| 정리 | `lab_down`(작업 폴더 삭제) |

모든 LAB은 저장소 루트에서 시작합니다. 각 강의 첫 블록이 `lab_up`과 `cd "$SENTRY_SDK_DIR"`을 실행하므로 강의를 아무 순서로 열어도 됩니다. 자동 검증은 `python3 scripts/lab_run.py observability/sentry`(전체 약 1분)입니다.

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-event.md) | 전체 구조 + 첫 이벤트 | 오류 하나는 어떤 구성 요소를 거쳐 화면에 뜨나? | 메모리 트랜스포트, 가짜 Relay로 HTTP 요청 받기, DSN 분해 | 2시간 |
| [01](lessons/01-data-model.md) | 데이터 모델 | 이벤트·이슈·세션·스팬·로그는 무엇이 다른가? | 신호 6종 항목 세기, 세션 `errors`=1, `trace_id` 연결 | 2시간 |
| [02](lessons/02-sdk-pipeline.md) | SDK 내부 | 스코프와 훅은 어떤 순서로 붙고, 왜 요청끼리 섞이나? | 스코프 우선순위, 사용자 섞임 재현·수리, 처리 순서, 바이트 길이 | 3시간 |
| [03](lessons/03-transport-rate-limits.md) | 전송·속도 제한 | 보냈는데 왜 안 들어왔나? | 429·200+헤더·503 비교, `sampleRate`, flush 시간 초과 | 3시간 |
| [04](lessons/04-grouping-sourcemaps-releases.md) | 그룹화·소스 맵·릴리스 | 어떤 오류가 한 이슈가 되고, 스택은 어느 줄을 가리키나? | 핑거프린트, 축소 코드 → 원본 줄, 틀린 맵 탐지 | 3시간 |
| [05](lessons/05-tracing-sampling.md) | 트레이싱·샘플링 | 서비스 사이를 어떻게 잇고, 남긴 표본은 무엇을 대표하나? | 스팬 트리, 트레이스 이어받기, 샘플러, 가중 계산 | 3시간 |
| [06](lessons/06-ingestion-pipeline.md) | 서버 파이프라인 | Relay 200 뒤에 무슨 일이 일어나고, 어디서 사라지나? | self-hosted 26.11.0 구성 분석, 소비자(consumer) 정지 손실 계산 | 3시간 |
| [07](lessons/07-operations-privacy.md) | 운영·개인정보·복구 | 무엇이 새 나가고, 무엇이 조용히 사라지나? | 신호별 누출 검사, 스크러빙 결함 회복, 숨은 손실 찾기 | 3시간 |

## 4. 기본 트랙 다음

| 다음 단계 | 문서 | 필요한 것 |
| --- | --- | --- |
| 실제 프로젝트로 확인 | [운영 실습](operations.md), [실습 준비](labs/local-lab.md) | 시험용 Sentry 프로젝트(SaaS 무료 플랜 또는 self-hosted) |
| SDK 첫 실습을 한 번 더 천천히 | [SDK 첫 실습](labs/sdk-walkthrough.md) | 없음 |
| 연구형 과제 | [심화 트랙 S01~S14](advanced/README.md), [28주 커리큘럼](curriculum.md) | 과제마다 다름 |
| 소스·평가 | [소스 읽기](source-reading.md), [평가](assessment.md) | 없음 |

실제 프로젝트로 넘어갈 때는 LAB의 `memoryTransport`·`startRelay`를 빼고 프로젝트 DSN을 환경 변수로 넣습니다. 합성 오류 하나를 보내고 capture가 돌려준 `event_id`가 화면에서 같은 ID로 검색되는지, 200 응답부터 검색 가능까지 몇 초 걸렸는지를 기록합니다([00강 동작 흐름](lessons/00-overview-first-event.md#3-동작-흐름)).
