# MCP 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-06 강의 표준 재작성 검증

기본 트랙 강의 00~07을 강의 표준 8칸으로 다시 쓰면서 강의 안 LAB 블록을 모두 실제로 실행했습니다. 환경은 클라우드 컨테이너 Ubuntu 24.04.5, CPython 3.13.18, Git ignore된 `lab-workspaces/mcp-sdk-2.3.0` venv의 `mcp==2.3.0`입니다. 모델·외부 API·실제 OAuth 서버에는 접속하지 않았고 비용은 0원입니다.

| 검사 | 결과 |
| --- | --- |
| `python3 scripts/lab_run.py ai-agents/mcp` | 강의 8개 블록 53개(00 4·01 6·02 7·03 9·04 7·05 8·06 6·07 6) 통과, up·check·down 통과, 약 1분 33초 |
| `lab_run.py --mode unit` | 151개 테스트 통과 |
| mermaid 렌더(mermaid 11, headless Chrome) | 그림 30개 모두 렌더 성공 |
| `content_lint.py ai-agents/mcp` | 경고 0, 강의 8개 모두 5요소·물리/논리 그림 충족 |
| `check_links.py` | 저장소 전체 깨진 링크 0 |

### 강의 LAB에서 실측한 SDK 2.3.0 동작

| 관측 | 강의 |
| --- | --- |
| 이중 시대 서버는 stdio 첫 메시지로 시대를 정함. envelope 없는 첫 메시지 뒤에는 그 연결이 handshake 시대로 고정 | 01 |
| JSON이 아닌 줄, 한 줄에 객체 두 개는 응답 없이 버려짐 | 01·03 |
| pydantic lax 변환: `"2"`·`true`가 정수로 통과, 스키마에 없는 인자는 무시 | 02 |
| 없는 도구는 RPC 오류가 아니라 `isError` 결과("Unknown tool"), 없는 리소스는 -32602 | 02 |
| HTTP: 버전 헤더 없음 → 옛 경로 400 "Missing session ID", Origin 불일치 403, Accept json만 406, Mcp-Name 불일치 400 -32020 | 03 |
| 인가: 401 + `WWW-Authenticate resource_metadata`, scope 부족 403 `insufficient_scope`, 다른 audience·만료·위조 토큰은 같은 401 문구 | 04 |
| `requestState`는 AES-GCM 봉인(`v1.` 접두, 약 300자), TTL 600초, 요청 인자·주체에 묶이지만 1회용은 아니고 `inputResponses`를 `requestedSchema`로 검증하지 않음 | 05 |
| SDK Client가 MRTR을 자동 진행하고 `ttlMs`로 캐시, 시간 초과 시 취소를 보내고 -32001 | 05·06 |
| stdout에 로그를 찍는 서버는 stdio 스트림을 깨뜨림(`--noisy` 실험) | 06 |

## 2026-10-04 기록 (이전 검증)

확인일 **2026-10-04**. Windows·CPython **3.12.14**에서 검사했습니다. Python 3.10+을 대상으로 하지만 모든 minor/OS 조합에서 실행한 것은 아닙니다.

### 실행한 검사

| 검사 | 결과 | 증거 범위 |
| --- | --- | --- |
| CPU `--lab all` | 4개 oracle 통과, 일반/`-O` 각각 | revision·tool 계약·요청 원장·principal cache의 제한된 모형 |
| `test_offline_lab.py` | 89개 PASS, 일반/`-O` 각각 | 독립 literal 기대값·schema 경계·불변성·인가 context·재시도 |
| `test_sdk_lab.py` | 62개 PASS, 일반/`-O` 각각 | mock SDK·순수 합성 handler·결과 검사·환경/opt-in·이중 version guard |
| 신규 전체 | 151개 PASS, 일반/`-O` 각각 | 같은 테스트 151개를 두 모드로 실행; 실제 SDK 결과와 구분 |
| 실제 SDK stdio | **10개 검사 통과**, 일반 및 `-O` runner 각각 | SDK/type 2.3.0, protocol 2026-07-28, owned child server와 실제 통신 |
| 격리 venv `pip check` | PASS | 설치된 의존성 요구사항 충돌 없음, 전체 supply-chain 보안 검증 아님 |
| 프로세스 종료 | 실행 후 해당 `sdk_server.py` process 0개 | 정상 종료 경로의 잔존 프로세스 확인, 강제 kill 모든 경우의 증명 아님 |
| 기존 security·LLM·IaC 회귀 | 각각 132·50·82개 PASS | 기존 CPU/mock 실습 유지 |
| 소스 링크 | 고정 파일 참조 35개 확인 | spec/SDK Git tree의 파일 존재; upstream test 실행 아님 |
| Markdown·내부 링크 | 225문서·1,357링크, 오류 0 | 파일/anchor·code fence, MCP 7강·14 module anchor 확인 |

`-O` native 검사는 runner를 최적화 모드로 실행한 것입니다. child는 고정 launcher의 `-I -B -u`로 실행하며 이 검사에서 child까지 `-O`로 실행했다고 주장하지 않습니다. 핵심 CPU/runner oracle은 `assert` 대신 예외를 사용합니다.

### 실제 SDK 환경과 결과

전역 Python에는 `mcp`가 없었습니다. 기존 환경을 바꾸지 않고 Git ignore된 `lab-workspaces/mcp-sdk-2.3.0` venv를 생성한 뒤 공식 PyPI의 binary wheel로 `mcp==2.3.0`을 설치했습니다. 설치는 네트워크를 사용했으며 실제 lab은 모델·외부 API·HTTP endpoint·OAuth 계정·업무 데이터에 접속하지 않았습니다. 가상환경은 재실험을 위해 로컬에 남겨 두었고 Git에 포함하지 않았습니다.

첫 제한 환경 실행은 Windows 로컬 pipe/subprocess 권한 문제로 `PermissionError`가 발생했습니다. 동일한 고정 합성 서버/클라이언트만 승인된 로컬 실행으로 재검증하여 통과했습니다. 실패한 첫 시도를 protocol 거부 oracle의 성공으로 집계하지 않았고, host 보안 설정이나 현재 앱 MCP 설정을 변경하지 않았습니다.

실측 정답은 tool `widget-a` 수량 7·`widget-b` 수량 0, JSON resource의 SKU 목록, 고정 prompt, 필수 인자/enum 오류, unknown tool의 SDK tool-error, missing resource의 RPC **-32602**, 오류 후 정상 호출입니다. unknown tool은 명세의 일반 규칙과 구별해야 하는 SDK 구현 관측이며 [실습 안내](README.md)에 차이를 기록했습니다.

다음은 이 실행 시점의 주요 의존성입니다. 직접 pin 외 의존성은 미래 설치 때 달라질 수 있으며 universal lockfile이나 보안 승인 목록이 아닙니다.

| 패키지 | 관측 버전 |
| --- | --- |
| mcp / mcp-types | 2.3.0 / 2.3.0 |
| anyio | 4.15.1 |
| pydantic / pydantic-core | 2.13.5 / 2.46.5 |
| jsonschema | 4.26.0 |
| httpx2 / httpcore2 | 2.13.1 / 2.13.1 |
| opentelemetry-api | 1.45.0 |
| starlette / sse-starlette | 1.7.0 / 3.5.0 |
| pywin32 | 312 |

자신의 환경에서는 [설치 지침](../environment.md)과 함께 `python -m pip freeze`로 전체 전이 의존성을 기록합니다. `mcp`와 `mcp-types` 중 하나라도 지정 버전과 다르면 runner/server guard가 거부합니다.

### 2026-12-06 공통 러너 실측(Linux)

Ubuntu 24.04 클라우드 컨테이너, CPython 3.13.18, PyPI wheel `mcp==2.3.0`(별도 venv `lab-workspaces/mcp-sdk-2.3.0`)에서 `python3 scripts/lab_run.py ai-agents/mcp`를 실행해 `lab_up`(설치·`--check` ready) → [README](README.md)·[offline.md](offline.md) 블록과 예상 출력 비교 → `lab_check`(`--run-local` 10개 검사) → `lab_down`(남은 서버 프로세스 0개)이 모두 통과했습니다. `--run-local`은 약 3초입니다.

이때 GitHub 러너에서 `--run-local`이 실패해 원인을 찾았습니다. 자식 서버를 띄울 때 `sys.executable`을 `resolve()`해서 venv 심볼릭 링크를 따라가 **venv 밖 기반 인터프리터**가 실행되었고, 그 인터프리터에는 SDK가 없었습니다(이 컨테이너는 전역에도 `mcp`가 있어 가려졌음). 링크를 따라가지 않는 절대 경로로 바꾸고, 전역 `mcp`가 없는 Python 3.12 venv에서 수정 전 실패·수정 후 통과를 확인했습니다.

### 검증하지 않은 것

실제 Streamable HTTP/SSE·TLS·proxy·Origin/Host·OAuth login/token/audience·SSRF 방어·MRTR 승인·Tasks/Apps·cross-SDK/host·classic 실제 wire·실제 모델 tool 선택·운영 부하/성능·crash durability·모든 OS cleanup·upstream 전체 tests·공식 conformance harness는 실행하지 않았습니다.

stdio 동일 SDK 양끝의 10개 검사로 이 항목들을 대신하지 않습니다. CPU·mock·실제 fixture·심화 과제·설계만 완료한 항목을 별도 표시합니다. [호환성 표](../compatibility.md)와 [소스 지도](../source-reading.md)의 기대/연구 질문을 실측 결과로 간주하지 않습니다.
