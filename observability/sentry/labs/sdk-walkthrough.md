# Sentry SDK — 첫 이벤트부터 hook 오류와 회복까지

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 훅의 반환값과 오류 → 수집기에 도착한 이벤트와 누락된 ID

1. **Skydive에 요청** “이 문서에서 ‘훅의 반환값과 오류’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **수집기에 도착한 이벤트와 누락된 ID**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 이벤트가 전송되기 전에 훅에서 누락됐는지 어느 기록으로 확인할 수 있나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[학습 순서](../learning-path.md) · [관련 강의: 02 SDK 내부 →](../lessons/02-sdk-pipeline.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 실제 `@sentry/node`가 capture → 스코프 → `beforeSend` → 엔벌로프 → 트랜스포트를 거치는 것을 확인하고, 스크러빙 결함을 진단·회복 |
| 관련 강의 | [00 개요](../lessons/00-overview-first-event.md)(LAB 0-2), [02 SDK 내부](../lessons/02-sdk-pipeline.md), [07 운영·개인정보](../lessons/07-operations-privacy.md)(LAB 7-2) |
| 구조 | [02강 그림 2-1](../lessons/02-sdk-pipeline.md#2-구조): Node 프로세스 하나 안의 SDK와 메모리 트랜스포트 |
| 제약 | 서버 저장·그룹화·검색은 확인하지 않음. 비용 0원, npm 다운로드 약 30MB, 실행 10초 이내 |

## 1. 무엇이 실행되는가

실제 `@sentry/node` SDK가 `captureException → scope 적용 → beforeSend → envelope → transport`를 수행합니다. 제공 transport는 envelope를 메모리에 보관합니다. DSN 모양의 합성 문자열은 SDK 초기화용이며 이 transport는 HTTP를 보내지 않습니다. Sentry 서버·계정 없이 SDK 처리 경계부터 확인할 수 있습니다.

준비: Node.js 20.19 이상과 npm. SDK는 **11.23.0**으로 고정합니다. 설치 때 패키지 다운로드가 발생하며 실행 때는 합성 이벤트 두 개만 처리합니다. [SDK 옵션](https://docs.sentry.io/platforms/javascript/guides/node/configuration/options/)의 `transport`, `beforeSend`, `sampleRate` 설명과 대조합니다.

## 2. 새 실행 폴더 준비

저장소 루트의 bash(Ubuntu·Amazon Linux·WSL2)에서 수행합니다. Node.js 20.19 이상이 필요합니다(Ubuntu는 [NodeSource](https://github.com/nodesource/distributions) 또는 `nvm`, Amazon Linux 2023은 `sudo dnf install -y nodejs20`). [env.sh](env.sh)의 `lab_up`이 `lab-workspaces/sentry-sdk`에 SDK를 고정 버전으로 설치하고 예제를 복사합니다. 이미 설치돼 있으면 건너뜁니다.

```bash
source observability/sentry/labs/env.sh
lab_up
cd lab-workspaces/sentry-sdk
npm ls @sentry/node
```

예상 출력:

<!-- lab: expect -->
```text
...
└── @sentry/node@11.23.0
```

SDK는 복사한 script 옆의 node_modules에서 읽습니다. package-lock.json과 버전을 결과와 함께 보존합니다. 끝나면 `lab_down`으로 작업 폴더를 지웁니다.

## 3. 정상 이벤트를 예측하고 실행

먼저 [소스](sdk-memory.mjs)를 읽습니다. alpha/beta 두 scope는 같은 합성 비밀 표식을 넣지만 `beforeSend`가 제거합니다. scope 태그는 서로 섞이지 않아야 합니다.

```bash
node sdk-memory.mjs
```

예상 출력:

<!-- lab: expect -->
```text
{
  "status": "SDK_MEMORY_PASS",
  "sdk": "11.23.0",
  "events": 2,
  "checks": {
    "flushed": true,
    "countOK": true,
    "idsOK": true,
    "scopesOK": true,
    "scrubbed": true
  },
  "serverIngestionVerified": false
}
```

`SDK_MEMORY_PASS`, events=2, `flushed/countOK/idsOK/scopesOK/scrubbed` 모두 true, exit 0입니다. 무작위 event ID 자체의 값은 고정하지 않고 capture 반환 ID와 envelope ID가 일치하는지 확인합니다.

| 관측 | 의미 | 아직 확인하지 않은 것 |
| --- | --- | --- |
| events=2 | SDK transport에 event 두 개 도착 | 서버에 저장된 event 두 개 |
| scopesOK | alpha/beta 요청 맥락이 별도로 적용 | 웹앱의 모든 비동기 context 격리 |
| scrubbed | 이 fixture의 알려진 표식이 envelope에 없음 | 임의 개인정보·attachment·replay의 완전한 제거 |
| flushed | 이 SDK/메모리 transport의 처리가 끝남 | 서버 grouping·symbolication·검색 완료 |

## 4. hook 누락을 진단하고 회복

<!-- lab: expect-fail -->
```bash
node sdk-memory.mjs --keep-marker
```

예상 출력:

<!-- lab: expect -->
```text
{
  "status": "SDK_MEMORY_FAIL",
  "sdk": "11.23.0",
  "events": 2,
  "checks": {
    "flushed": true,
    "countOK": true,
    "idsOK": true,
    "scopesOK": true,
    "scrubbed": false
  },
  "serverIngestionVerified": false
}
```

`SDK_MEMORY_FAIL`, events=2, scrubbed=false, exit 1입니다. 입력 생성과 전송은 됐지만 제거 hook가 표식을 남겼습니다. 서버 장애나 이벤트 누락으로 오진하지 않습니다. payload 자체는 stdout에 출력하지 않습니다.

다시 인자 없이 실행하면 scrubbed=true와 exit 0으로 회복해야 합니다.

```bash
node sdk-memory.mjs | grep -E '"status"|"scrubbed"'
```

예상 출력:

<!-- lab: expect -->
```text
  "status": "SDK_MEMORY_PASS",
    "scrubbed": true
```

실패 출력만 얻는 것이 아니라 원인인 hook를 설명하고 정상 정답으로 돌아왔음을 확인합니다.

## 5. 실제 프로젝트로 넘어가는 순서

1. [local-lab](local-lab.md)의 PROJECT-LAB 조건에 맞는 테스트 프로젝트를 준비합니다.
2. 별도 앱 사본에 해당 프로젝트의 공식 Node 설치 예제를 적용하고 DSN을 환경 설정으로 전달합니다. 이 메모리 예제의 transport를 그대로 두면 서버로 전송되지 않습니다.
3. 합성 오류 하나를 capture하고 반환 event ID를 기록합니다. SDK flush 뒤 프로젝트에서 **같은 ID**의 event와 issue·release 연결을 확인합니다.
4. 2xx/flush와 조회 가시성의 시간 차이를 기록합니다. 이후 grouping·tracing·source map은 각 강의의 별도 실험으로 추가합니다.

이 코스의 SDK 기본 관문과 실제 서버 수집 관문은 따로 기록합니다. 전체 서버 설치는 [공식 self-hosted 준비](local-lab.md)를 따르는 추가 단계입니다. 샘플링은 [05강](../lessons/05-tracing-sampling.md)에서 원본 분모와 함께 배웁니다.
