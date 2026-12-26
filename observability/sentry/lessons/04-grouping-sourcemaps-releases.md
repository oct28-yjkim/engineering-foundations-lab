# 04. 그룹화·소스 맵·릴리스 딥다이브 — 어떤 오류가 한 이슈가 되고, 어느 줄을 가리키나

[← 03 전송과 속도 제한](03-transport-rate-limits.md) · [학습 순서](../learning-path.md) · [다음: 05 트레이싱·샘플링 →](05-tracing-sampling.md)

[용어 사전](../glossary.md) · [공식 문서: 이벤트 그룹화](https://docs.sentry.io/concepts/data-management/event-grouping/) · [공식 문서: 소스 맵 문제 해결](https://docs.sentry.io/platforms/javascript/sourcemaps/troubleshooting_js/) · [공식 문서: 릴리스](https://docs.sentry.io/product/releases/)

같은 오류가 어느 이슈에 묶이는지는 이벤트를 구별하는 값인 **핑거프린트**에 달려 있습니다. 원본 코드에서 오류가 난 줄을 찾으려면 배포한 빌드와 일치하는 소스 맵도 필요합니다.

이 강의를 마치면:

- 기본·고정·동적 핑거프린트를 이벤트에 넣어 보고, 각각이 이슈를 어떻게 합치거나 쪼갤지 설명합니다.
- esbuild로 축소한 코드의 오류 위치를 소스 맵으로 원본 줄에 되돌립니다.
- 다른 빌드의 소스 맵을 쓰면 틀린 줄이 나오고, 디버그 ID 비교로 그 불일치를 잡는 것을 확인합니다.
- 릴리스·환경·dist가 이벤트와 엔벌로프 헤더의 어디에 실리는지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 그룹화(grouping) | 비슷한 서류를 같은 철에 넣기 | 관련된 오류 기록을 하나의 이슈로 묶는 과정 |
| 핑거프린트(fingerprint) | 서류철 라벨 | 어떤 이벤트를 같은 이슈에 넣을지 결정하는 값. 앱이 지정하거나 서버가 오류 발생 위치 등을 보고 계산합니다. |
| `{{ default }}` | "원래 라벨 + 덧붙임" | 핑거프린트 배열에서 기본 계산값 자리. `['{{ default }}', 'tenant-a']`처럼 쪼갤 때 씀 |
| 앱 코드 프레임(in-app) | 우리 회사 서류 | 스택 프레임 중 내 코드로 표시된 것. 그룹화는 이 프레임만 봄 |
| 축소(minify) | 압축 포장 | 변수 이름을 줄이고 줄을 합친 배포용 코드. 오류 위치가 `1줄 30열`처럼 나옴 |
| 소스 맵(source map) | 압축 전후 대응표 | 축소 코드의 줄·열 → 원본 파일·줄·열 대응 JSON(`.map`) |
| 디버그 ID(Debug ID) | 빌드 일련번호 | 번들과 그 소스 맵에 같이 새기는 UUID. 파일 이름 대신 이 값으로 짝을 찾음 |
| 심볼리케이션(symbolication) | 대응표로 원래 위치 찾기 | 서버(Symbolicator 등)가 스택을 원본 위치로 되돌리는 작업 |
| 릴리스(release) | 배포 버전 이름 | `shop@2.0.0`처럼 코드 버전을 가리키는 문자열 |
| dist | 같은 버전의 변형 | 같은 릴리스 안의 빌드 구분(예: 모바일 빌드 번호) |
| 환경(environment) | 무대 이름 | `production`, `staging` 등 실행 환경 |

## 2. 구조

**그림 4-1. 물리 구조: 빌드 산출물과 오류 이벤트가 만나는 곳**

```mermaid
flowchart TB
    subgraph CI["빌드 호스트 (LAB: 같은 컨테이너)"]
        SRC[("src/app.js<br/>원본")]
        ESB["esbuild<br/>축소 + 소스 맵 + 디버그 ID"]
        MIN[("dist/app.min.mjs<br/>//# debugId=UUID")]
        MAP[("dist/app.min.mjs.map<br/>debug_id=UUID")]
    end
    subgraph RUN["실행 호스트"]
        NODE["Node 프로세스<br/>app.min.mjs + SDK"]
    end
    subgraph SERVER["Sentry 서버"]
        ART[("아티팩트 저장소<br/>업로드된 .map")]
        SYM["심볼리케이션<br/>디버그 ID로 맵 찾기"]
        GRP["그룹화<br/>이슈 결정"]
    end
    SRC -->|"입력"| ESB
    ESB -->|"출력"| MIN
    ESB -->|"출력"| MAP
    MIN -->|"배포"| NODE
    MAP -.->|"업로드 (sentry-cli 등)"| ART
    NODE -->|"이벤트 + debug_meta"| SYM
    SYM -->|"조회"| ART
    SYM -->|"원본 프레임"| GRP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class ESB,NODE,SYM,GRP proc
    class SRC,MIN,MAP,ART store
```

LAB은 서버 대신 Node 내장 `node:module`의 `SourceMap`으로 같은 대응을 직접 계산합니다. 업로드·서버 심볼리케이션은 실제 프로젝트가 필요해 실행하지 않습니다.

**그림 4-2. 논리 구조: 이벤트에서 이슈와 원본 위치로**

```mermaid
flowchart LR
    EV["이벤트"] -->|"있으면 최우선"| FP["fingerprint 배열"]
    EV -->|"없으면"| ST["스택의 앱 코드 프레임<br/>모듈·정규화 파일명·문맥 줄"]
    ST -->|"없으면"| EX["예외 type·value"]
    EX -->|"없으면"| MSG["메시지"]
    FP -->|"해시"| ISSUE["이슈"]
    ST -->|"해시"| ISSUE
    EX -->|"해시"| ISSUE
    MSG -->|"해시"| ISSUE
    EV -->|"debug_meta.images"| DID["디버그 ID"]
    DID -->|"같은 ID의 맵"| MAPX["소스 맵"]
    MAPX -->|"줄·열 변환"| ST
    EV -->|"태그"| REL["release · dist · environment"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class ISSUE,MAPX store
```

| 구성 요소 | 하는 일 | 주의 |
| --- | --- | --- |
| 핑거프린트 | 이슈 키를 직접 정함 | 고정 문자열은 서로 다른 원인을 합치고, 사용자 ID 같은 값은 끝없이 쪼갬 |
| 스택 그룹화 | 앱 코드 프레임의 모듈·정규화 파일명·문맥 줄로 계산 | 축소 코드 그대로면 빌드마다 파일명·줄이 바뀌어 이슈가 쪼개짐 |
| 그룹화 설정 버전 | 기본 규칙 변경을 버전으로 배포 | 바꾼 규칙은 새 이벤트부터 적용, 기존 이슈는 그대로 |
| 디버그 ID | 번들 ↔ 소스 맵 짝짓기 | 파일 이름이 같아도 빌드가 다르면 ID가 다름 |
| 릴리스 | 회귀 판단·커밋 연결의 기준 | 시각·호스트 이름을 넣으면 실행마다 새 릴리스가 생김 |

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 축소 코드 오류가 원본 위치의 이슈가 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant B as 빌드 (esbuild)
    participant A as 앱 (app.min.mjs)
    participant S as SDK
    participant Y as 심볼리케이션
    participant G as 그룹화
    B->>B: 축소 + .map 생성, 둘에 같은 디버그 ID 기록
    B->>Y: .map 업로드 (배포 전에)
    A->>S: throw → captureException
    S->>S: 스택 파싱(1줄 30열), _sentryDebugIds로 debug_meta 첨부
    S->>Y: 이벤트 전송
    Y->>Y: 디버그 ID로 맵 찾기, 줄·열 → 원본 4줄
    alt 맵 없음 또는 ID 불일치
        Y->>G: 축소된 프레임 그대로
    else 맵 일치
        Y->>G: 원본 프레임
    end
    G->>G: 핑거프린트 계산 → 기존 이슈에 붙이거나 새 이슈
```

1. 빌드가 번들과 소스 맵에 같은 디버그 ID를 새깁니다. 번들 안의 작은 코드 조각이 실행될 때 `globalThis._sentryDebugIds`에 "이 파일 = 이 ID"를 등록합니다.
2. 맵은 **오류가 나기 전에** 업로드해야 합니다. 이미 처리된 이벤트에 나중에 올린 맵이 소급 적용되지 않을 수 있습니다.
3. SDK는 스택의 파일명으로 `_sentryDebugIds`를 찾아 이벤트의 `debug_meta.images`에 디버그 ID를 붙입니다(LAB 4-2).
4. 서버는 그 ID의 맵으로 줄·열을 원본으로 바꾼 뒤 그룹화합니다. 맵이 틀리면 원본처럼 보이지만 틀린 위치가 되고, 그룹화도 그 틀린 위치로 계산됩니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 방법 | 효과 |
| --- | --- | --- |
| 서로 다른 원인을 갈라 놓기 | `scope.setFingerprint(['{{ default }}', 결제사])` | 기본 키 + 추가 값으로 쪼갬 |
| 메시지 속 숫자 때문에 쪼개진 이슈 합치기 | `beforeSend`에서 `event.fingerprint = ['payment-timeout']` | 하나로 합침(다른 원인도 합쳐질 위험) |
| 프로젝트 전체 규칙 | 서버의 핑거프린트 규칙·스택 트레이스 규칙 | SDK 수정 없이 적용, 새 이벤트부터 |
| 소스 맵 연결 | 번들러 플러그인 또는 `sentry-cli sourcemaps inject` + `upload` | 디버그 ID 삽입·업로드 |
| 버전 표시 | `release: 'shop@2.0.0'`, `dist`, `environment` | 회귀·릴리스 헬스·커밋 연결의 기준 |
| 스택 없는 메시지 | `attachStacktrace: false` | 기본(`true`)과 그룹화 결과가 달라짐 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　오류 위치와 릴리스 정보 → 그룹과 원본 소스의 연결

1. **Skydive에 요청** “이 실습에서 ‘오류 위치와 릴리스 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 4-1. 핑거프린트 세 가지’입니다.
3. **결과 확인** **그룹과 원본 소스의 연결**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** beforeSend에서 모든 이벤트에 fingerprint = &#91;'all-errors'&#93;를 넣으면 어떤 일이 생기나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 핑거프린트 세 가지

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > fingerprint.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes) });

function pay(provider, orderId) { throw new Error(`timeout provider=${provider} order=${orderId}`); }
const cases = [
  ['기본(서버가 계산)', null],
  ['고정 문자열', () => ['payment-timeout']],
  ['기본 + 결제사', p => ['{{ default }}', p]],
  ['주문 ID(나쁜 예)', (p, o) => ['payment', o]],
];
for (const [label, fp] of cases) {
  for (const [p, o] of [['toss', 101], ['kakao', 102]]) {
    Sentry.withScope(scope => {
      scope.setTag('case', label);
      if (fp) scope.setFingerprint(fp(p, String(o)));
      try { pay(p, o); } catch (e) { Sentry.captureException(e); }
    });
  }
}
await Sentry.close(2000);
const byCase = {};
for (const [, e] of itemsOf(envelopes)) (byCase[e.tags.case] ??= []).push(JSON.stringify(e.fingerprint ?? null));
for (const [label, fps] of Object.entries(byCase)) {
  console.log(label.padEnd(14), fps.join('  '), `→ 서로 다른 값 ${new Set(fps).size}개`);
}
EOF
node fingerprint.mjs
```

<!-- lab: expect -->
```text
기본(서버가 계산)     null  null → 서로 다른 값 1개
고정 문자열         ["payment-timeout"]  ["payment-timeout"] → 서로 다른 값 1개
기본 + 결제사       ["{{ default }}","toss"]  ["{{ default }}","kakao"] → 서로 다른 값 2개
주문 ID(나쁜 예)    ["payment","101"]  ["payment","102"] → 서로 다른 값 2개
```

| 경우 | 이슈 수(서버) | 판단 |
| --- | --- | --- |
| 기본 | 스택이 같으므로 1개 | 결제사별 원인이 달라도 합쳐짐 |
| 고정 문자열 | 1개 | 앞으로 생길 다른 원인의 타임아웃도 모두 여기로 |
| 기본 + 결제사 | 2개 | 스택은 기본대로, 결제사만 추가로 구분 |
| 주문 ID | 주문마다 1개 | 이슈가 끝없이 늘어 알림·할당량을 망침 |

서버의 기본 계산값은 이 LAB에서 볼 수 없습니다(SDK는 `fingerprint`를 비워 둠). 표의 "이슈 수"는 공식 문서의 규칙(핑거프린트가 같으면 한 이슈)에 따른 예상이며, 실제 확인은 시험 프로젝트에서 합니다.

### LAB 4-2. 축소 코드의 오류를 원본 줄로 되돌리기

```bash
mkdir -p src dist
cat > src/app.js <<'EOF'
// 원본 소스: 카드 결제 함수
export function chargeCard(amount) {
  if (amount > 100) {
    throw new Error('한도 초과: ' + amount);
  }
  return 'ok';
}
EOF
build() {   # build <출력 이름> <디버그 ID> — esbuild로 축소하고 번들·맵에 디버그 ID를 넣음
  npx esbuild src/app.js --bundle --minify --format=esm --sourcemap --log-level=warning \
    --outfile="dist/$1.mjs" \
    --banner:js="!function(){var e=new Error().stack;globalThis._sentryDebugIds=globalThis._sentryDebugIds||{};globalThis._sentryDebugIds[e]='$2'}();"
  echo "//# debugId=$2" >> "dist/$1.mjs"
  node -e "const f='dist/$1.mjs.map',m=JSON.parse(require('fs').readFileSync(f));m.debug_id='$2';require('fs').writeFileSync(f,JSON.stringify(m))"
}
build app-v1 11111111-1111-4111-8111-111111111111
wc -l < dist/app-v1.mjs
cat > symbolicate.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { readFileSync } from 'node:fs';
import { SourceMap } from 'node:module';
import { memoryTransport, itemsOf } from './kit.mjs';

const [bundle, mapFile] = process.argv.slice(2);       // 실행한 번들, 되돌릴 때 쓸 맵
const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes) });
const { chargeCard } = await import(`./dist/${bundle}.mjs`);
try { chargeCard(500); } catch (e) { Sentry.captureException(e); }
await Sentry.close(2000);

const [, ev] = itemsOf(envelopes)[0];
const frame = ev.exception.values[0].stacktrace.frames.at(-1);
const eventDebugId = ev.debug_meta.images[0].debug_id;
const map = JSON.parse(readFileSync(`dist/${mapFile}.mjs.map`, 'utf8'));
console.log(`축소 위치: ${bundle}.mjs ${frame.lineno}줄 ${frame.colno}열, 함수 이름 '${frame.function}'`);
console.log('디버그 ID 일치:', eventDebugId === map.debug_id, `(이벤트 ${eventDebugId.slice(0, 8)} / 맵 ${map.debug_id.slice(0, 8)})`);
const o = new SourceMap(map).findEntry(frame.lineno - 1, frame.colno - 1);
const inMap = map.sourcesContent[0].split('\n')[o.originalLine].trim();
const deployed = readFileSync('src/app.js', 'utf8').split('\n')[o.originalLine].trim();  // 실제로 배포한 v1 원본
console.log(`원본 위치: ${o.originalSource} ${o.originalLine + 1}줄`);
console.log(`  맵에 든 원본의 그 줄: ${inMap}`);
console.log(`  실제 배포 코드의 그 줄: ${deployed}`);
EOF
node symbolicate.mjs app-v1 app-v1
```

<!-- lab: expect -->
```text
4
축소 위치: app-v1.mjs 2줄 30열, 함수 이름 'e'
디버그 ID 일치: true (이벤트 11111111 / 맵 11111111)
원본 위치: ../src/app.js 4줄
  맵에 든 원본의 그 줄: throw new Error('한도 초과: ' + amount);
  실제 배포 코드의 그 줄: throw new Error('한도 초과: ' + amount);
```

- 축소 코드는 배너 1줄 + 코드 1줄이라 오류가 `2줄 30열`, 함수 이름은 `e`로 보입니다. 이 상태로 그룹화하면 빌드마다 위치가 바뀌어 이슈가 쪼개집니다.
- 이벤트의 `debug_meta`에 실린 디버그 ID가 맵의 `debug_id`와 같으므로 이 맵을 써도 됩니다.
- 맵으로 되돌리면 원본 4줄의 `throw` 문이 나오고, 맵 안의 원본과 실제 배포 코드가 같은 줄을 가리킵니다.

### LAB 4-3. 다른 빌드의 맵을 쓰면

원본 앞에 주석 두 줄을 넣은 v2를 만듭니다. 축소 결과의 위치는 같지만 원본 줄 번호가 달라집니다. v1 번들의 오류를 v2 맵으로 되돌려 봅니다.

```bash
{ printf '// v2: 로깅 추가 예정\n// v2: 리뷰 반영\n'; cat src/app.js; } > src/app.v2.js
mv src/app.js src/app.v1.js && cp src/app.v2.js src/app.js
build app-v2 22222222-2222-4222-8222-222222222222
mv src/app.v1.js src/app.js
node symbolicate.mjs app-v1 app-v2
```

<!-- lab: expect -->
```text
축소 위치: app-v1.mjs 2줄 30열, 함수 이름 'e'
디버그 ID 일치: false (이벤트 11111111 / 맵 22222222)
원본 위치: ../src/app.js 6줄
  맵에 든 원본의 그 줄: throw new Error('한도 초과: ' + amount);
  실제 배포 코드의 그 줄: return 'ok';
```

틀린 맵을 쓰자 줄 번호가 4가 아니라 6으로 나왔습니다. 맵 안에 들어 있는 v2 원본으로 보면 6줄이 `throw`라서 화면은 그럴듯해 보이지만, 실제로 배포된 v1 코드의 6줄은 예외를 낼 수 없는 `return 'ok';`입니다. 개발자가 리포지토리에서 v1의 6줄을 열면 엉뚱한 곳을 보게 됩니다. 파일 이름만으로 맵을 고르면 이런 일이 생기고, 디버그 ID를 비교하면 `false`로 바로 드러납니다.

### LAB 4-4. 릴리스·환경·dist가 실리는 곳

```bash
cat > release.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const relay = await startRelay();
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true,
  release: 'shop@2.0.0', dist: 'build-42', environment: 'staging' });
Sentry.captureException(new Error('회귀?'));
await Sentry.close(2000);
await relay.close();
const [header, [[, event]]] = relay.requests[0].envelope;
console.log('이벤트:', JSON.stringify({ release: event.release, dist: event.dist, environment: event.environment }));
console.log('엔벌로프 헤더 trace:', JSON.stringify({ release: header.trace.release, environment: header.trace.environment }));
EOF
node release.mjs
```

<!-- lab: expect -->
```text
이벤트: {"release":"shop@2.0.0","dist":"build-42","environment":"staging"}
엔벌로프 헤더 trace: {"release":"shop@2.0.0","environment":"staging"}
```

릴리스와 환경은 이벤트 본문에도, 엔벌로프 헤더의 `trace`(동적 샘플링 문맥, 05강)에도 실립니다. Relay는 본문을 풀기 전에 헤더만 보고 샘플링 규칙을 적용할 수 있습니다. `dist`는 헤더에는 없습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 그룹화 규칙 변경은 새 이벤트부터 | 기존 이슈는 다시 묶지 않음(공식 문서) | 규칙을 바꾼 시각을 기록하고 전후 이슈를 따로 봄 |
| 그룹화는 앱 코드 프레임만 봄 | 라이브러리 프레임 차이는 무시 | `in_app` 판정이 틀리면 스택 트레이스 규칙으로 고침 |
| 늦게 올린 소스 맵은 이미 처리된 이벤트에 소급되지 않을 수 있음 | 심볼리케이션은 처리 시점에 한 번 | CI에서 배포 전에 업로드 |
| 파일 이름이 같아도 맵이 맞다는 보장 없음 | 빌드마다 내용이 다름(LAB 4-3) | 디버그 ID로 짝짓기 |
| 메시지 이벤트에도 기본으로 스택이 붙음 | `attachStacktrace` 기본 `true`(11.x) | 바꾸면 그룹화가 달라져 새 이슈가 생김 |
| 릴리스에 시각·호스트 이름 금지 | 실행마다 새 릴리스가 되어 비교 불가 | 커밋 SHA나 시맨틱 버전 |
| 해결(resolve)한 이슈의 재발 = 원인 재발이 아닐 수 있음 | 옛 버전 인스턴스가 남아 있거나 늦게 도착한 이벤트 | 이벤트의 `release`와 발생 시각을 함께 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 같은 오류가 배포마다 새 이슈 | 축소 코드로 그룹화(맵 없음) | 이벤트 JSON의 프레임 `lineno`가 1·2처럼 작은지 |
| 스택이 엉뚱한 원본 줄 | 다른 빌드의 맵 | `debug_meta.images[].debug_id`와 업로드한 맵의 `debug_id` 비교 |
| 서로 다른 원인이 한 이슈 | 고정 핑거프린트, 공통 래퍼 함수 | 이벤트의 `fingerprint` 값, `{{ default }}` 사용 여부 |
| 이슈가 수천 개로 폭증 | 핑거프린트에 ID·시각 | 이슈 제목의 공통 패턴, SDK 코드의 `setFingerprint` |
| 릴리스 헬스에 버전이 너무 많음 | 릴리스 문자열에 실행마다 바뀌는 값 | `Sentry.getClient().getOptions().release` |

## 확인 문제

1. `beforeSend`에서 모든 이벤트에 `fingerprint = ['all-errors']`를 넣으면 어떤 일이 생기나요?
2. 소스 맵을 배포 30분 뒤에 업로드했습니다. 그 30분 동안의 이벤트는 어떻게 보일 수 있나요?
3. LAB 4-3에서 화면(맵 안의 원본)만 보고 틀린 맵이라는 것을 알 수 있었을까요?

<details>
<summary>답</summary>

1. 모든 오류가 이슈 하나로 합쳐집니다. 새 원인이 생겨도 "새 이슈" 알림이 오지 않습니다.
2. 축소된 위치 그대로 처리되어 원본 위치가 안 보이고, 그 위치로 그룹화되어 맵 적용 뒤의 이벤트와 다른 이슈로 갈릴 수 있습니다.
3. 어렵습니다. 맵 안의 원본으로는 6줄이 `throw`라서 정상처럼 보입니다. 실제 배포한 커밋의 같은 줄과 대조하거나, 디버그 ID를 비교해야 드러납니다.

</details>
