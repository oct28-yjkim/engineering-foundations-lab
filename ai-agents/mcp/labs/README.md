# MCP 실습 — 실제 SDK·요청 관측·문제 진단

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 클라이언트가 쓸 수 있는 도구를 찾고 입력을 구성해 결과를 받는 과정을 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 도구 목록, 입력 스키마, 호출 결과와 잘못된 입력의 오류를 대조합니다. 기본은 로컬 통신입니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[트랙](../README.md) · [환경·설치](../environment.md) · [호환성](../compatibility.md) · [검증 기록](validation.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 공식 Python SDK 2.3.0으로 합성 MCP 서버를 stdio·HTTP로 불러 프로토콜·권한·복구 동작을 실측 |
| 관련 강의 | [00](../lessons/00-overview-first-call.md)~[07](../lessons/07-interop-migration-research.md). 실행 블록은 강의 `## 5. LAB`에 있음 |
| 구조 | [그림 0-1. 물리 구조](../lessons/00-overview-first-call.md#2-구조): 클라이언트 프로세스 → stdio 자식 서버, curl → 127.0.0.1:18765 HTTP 서버 |
| 제약 | 서버 데이터는 메모리뿐, 토큰은 서명 없는 합성 표, TLS·프록시·실제 모델 없음. 비용 $0, 강의당 1~2분 |

모든 명령은 저장소 루트에서 실행합니다. 필요한 것은 bash, Python 3.10 이상, curl, jq입니다. 모델·API 키·Docker·외부 계정은 쓰지 않습니다.

## 어떤 서버를 실행하나요?

| 실행 방법 | 대상 | 결과를 읽는 법 |
| --- | --- | --- |
| `sdkdemo discover` | `course_server.py` | 강의용 도구 네 개의 이름을 확인합니다. |
| `wire`로 `tools/call` 전송 | `course_server.py` | [첫 호출](../lessons/00-overview-first-call.md#5-lab)에서 테넌트 A의 `widget-a` 재고 7개를 읽습니다. |
| `lab_check` | `sdk_lab.py`와 `sdk_server.py` | 별도 회귀 검사에서 `widget-a`는 7개, `widget-b`는 0개입니다. |
| [게이트웨이 실습](../../mcp-gateway-registry/README.md#실습-준비) | `inventory.py` | 같은 상품을 두 창고에서 조회합니다. 서울 7개, 부산 2개입니다. |

세 예제의 데이터는 독립적입니다. 검증할 서버와 입력을 먼저 고르세요.

## 0. 이 폴더의 파일과 단축 함수

| 파일·함수 | 하는 일 | 쓰는 강의 |
| --- | --- | --- |
| `env.sh` | `source`하면 아래 함수와 `lab_up`·`lab_down`·`lab_check` 정의 | 전부 |
| `course_server.py` | 강의용 합성 서버. 도구 4개(`lookup_inventory`·`reserve_item`·`confirm_shipping`·`slow_report`), 리소스 2개, 프롬프트 1개. `--stdio`·`--http PORT`·`--auth`·`--noisy`·`--public-cache` | 00~07 |
| `mcpwire.py` → `wire` | stdio 서버에 JSON-RPC 줄을 보내고 받은 내용을 요약(`--raw` 원문, `--json` jq용, `--time` 왕복 시간) | 00·01·02·03·05·06·07 |
| `sdk_demo.py` → `sdkdemo` | SDK `Client` 동작: `discover`·`legacy`·`cache`·`mrtr`·`timeout`·`errors`·`noisy` | 00·02·03·05·06·07 |
| `mcp_http_up [--auth]`, `mcp_http_down` | HTTP 서버를 127.0.0.1:`$MCP_PORT`(기본 18765)에 띄우고 내림 | 03·04·06·07 |
| `mbody`, `mpost` | 2026-07-28 요청 본문 생성, MCP 헤더를 붙인 curl POST | 03·04·07 |
| `sdk_server.py`, `sdk_lab.py` | 고정 정답 10개를 비교하는 회귀 검사(`lab_check`) | 00·06 |
| `offline_lab.py`, `offline.md` | 네트워크 없는 원리 모형 4개(선택 보충) | 06 |
| `test_*.py` | 원리 모형·SDK 실습 코드 단위 테스트(CI `checks.unit`) | 06 |

전체 강의 LAB을 한 번에 실행·비교하려면 `python3 scripts/lab_run.py ai-agents/mcp`를 씁니다. 아래 1~3절은 회귀 검사(`sdk_lab.py`)의 정답과 안전 설계 설명입니다.

## 1. 공식 SDK로 실제 stdio 실행

[환경 안내](../environment.md)에 따라 **별도 venv**에 `requirements-sdk.txt`를 설치합니다. 전역 설치·host/앱 설정·현재 연결된 MCP 서버는 변경하지 않습니다. 네트워크가 필요한 것은 패키지 설치이며 fixture 자체는 외부 서버/API/모델을 호출하지 않습니다.

Ubuntu·Amazon Linux·macOS·WSL2(저장소 루트):

```bash
source ai-agents/mcp/labs/env.sh
mcp_setup                                         # 별도 venv에 mcp==2.3.0 설치(한 번, 이미 있으면 건너뜀)
mcpy -B ai-agents/mcp/labs/sdk_lab.py --check
mcpy -B ai-agents/mcp/labs/sdk_lab.py --run-local
```

출력 예시:

```text
"ready": true
...
"tools/list: exact schema and hints",
"tools/call: widget-a",
"tools/call: widget-b",
"missing argument: tool error",
"invalid enum: tool error",
"unknown tool: SDK tool error",
"resource: fixed synthetic JSON",
"missing resource: JSON-RPC -32602",
"prompt: template only, no model",
"valid call after errors"
...
"transport": "stdio"
```

Windows PowerShell에서는 같은 venv의 `Scripts\python.exe`로 `sdk_lab.py --check`, `--run-local`을 실행합니다([환경 안내](../environment.md)). `--check`는 dependency metadata만 읽고 서버를 시작하지 않습니다. 인자 없는 실행·`--help`도 안내만 출력합니다. 실제 실행은 `--run-local`로 명시하며 고정 sibling `sdk_server.py`를 현재 Python의 child process로 시작합니다. 임의 URL·실행 파일·서버 경로를 받지 않습니다.

기준은 **SDK 2.3.0 / protocol 2026-07-28 / stdio**입니다. 자동 fallback 모드가 아니라 명시한 revision으로 실행하며 예전 `initialize` 예제를 섞지 않습니다. SDK와 `mcp-types`의 정확한 버전이 준비돼야 합니다. interpreter/OS/전이 의존성은 [검증 기록](validation.md)과 비교합니다.

## 2. 합성 fixture와 실제 정답

| 검사 | 실제 기대값 |
| --- | --- |
| tools/list | `lookup_inventory` 한 개, required `sku`, enum `widget-a`/`widget-b`, output schema와 hints |
| tools/call A | SKU `widget-a`, quantity **7**, warehouse `synthetic-east` |
| tools/call B | SKU `widget-b`, quantity **0**, warehouse `synthetic-west` |
| 필수 인자 누락 | `is_error=True`, `sku` 관련 tool error, 성공 structured content 없음 |
| enum 밖 인자 | `is_error=True`, `sku` 관련 tool error |
| unknown tool | 고정 SDK 구현의 `is_error=True`, `Unknown tool` 오류 |
| resource | URI `inventory://lab/catalog`, JSON `{"synthetic":true,"skus":["widget-a","widget-b"]}` |
| 없는 resource | SDK `MCPError`, RPC code **-32602** |
| prompt | `review_inventory` template 한 개, user message; 모델 호출 없음 |
| 오류 뒤 정상 호출 | A의 7개 재고를 다시 정확하게 읽음 |

구조화된 tool 결과와 JSON text fallback은 각각 literal 정답에 대조합니다. resource URI는 파일 경로나 외부 주소가 아니라 fixture 내부의 이름입니다. read-only hint를 믿어 안전한 것이 아니라, handler 구현이 오직 고정 합성 데이터를 읽기 때문에 이 실습의 쓰기 효과가 없습니다.

**unknown tool 오류는 구현 차이의 학습 사례입니다.** 현행 [tools 명세](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)는 unknown tool 같은 protocol 오류와 실행/입력 오류의 tool result를 구별합니다. 이 fixture가 사용하는 SDK 2.3.0 `MCPServer` 경로는 unknown tool을 tool error로 반환합니다. 이 관측을 명세의 일반 규칙으로 바꾸지 않고, 공식 conformance PASS라고 부르지 않습니다. wire·SDK 객체·호스트 UI가 같은 오류 표현을 쓰는지도 별도로 확인해야 합니다.

성공 출력은 `sdk`, `protocol`, `transport:"stdio"`와 **10개 `checks`**를 포함하고 exit code 0입니다. 하나라도 정답이 다르면 nonzero로 종료합니다. 임의 오류·timeout을 “거부 테스트 성공”으로 집계하지 않습니다.

## 3. 안전·장애·제한

runner는 child를 `-I -B -u`로 시작하고 환경을 allowlist로 제한합니다. 외부 OTel exporter를 구성하지 않으며 해당 자동 설정도 끕니다. stdout은 SDK가 관리하는 JSON-RPC 전용이고 사용자 payload나 비밀을 로그로 내보내지 않습니다. 최종 실패는 exception 종류만 출력하며 원문 peer 오류·환경·token은 출력하지 않습니다.

요청 timeout과 전체 실험 budget을 두고 context manager로 stdio를 닫습니다. SDK의 cleanup도 별도 유예/종료 시간이 있으므로 전체 wall-clock을 정확히 같은 초로 보장하지 않습니다. terminal 강제 종료·OS 강제 kill·malicious process의 완전한 격리는 이 fixture가 검증하지 않습니다. stdio는 OS sandbox가 아닙니다.

Windows에서 제한된 실행 환경이 로컬 pipe/subprocess를 막으면 `PermissionError`로 실패할 수 있습니다. 사용자가 통제하는 일반 터미널이나 승인된 동일 로컬 실행에서 검증하고, 이를 schema/권한 oracle의 성공으로 세지 않습니다. 보안 도구를 끄거나 임의 서버를 실행하는 방식으로 우회하지 않습니다.

HTTP/SSE·TLS·OAuth·issuer discovery·SSRF 방어·Origin·proxy·MRTR 사용자 승인·Tasks/Apps·cross-SDK/host·실제 LLM 판단·운영 성능은 기본 smoke 범위 밖입니다. [강의](../curriculum.md)와 [8주 연구](../../../capstones/mcp-tool-boundary-recovery.md)에서 별도 환경을 준비합니다.

## 선택 부록: 네트워크 없는 원리 모형

```bash
python3 -B ai-agents/mcp/labs/offline_lab.py --list
python3 -B ai-agents/mcp/labs/offline_lab.py --lab all
python3 -B -m unittest discover -s ai-agents/mcp/labs -p "test_*.py" -v
python3 -B -O -m unittest discover -s ai-agents/mcp/labs -p "test_*.py" -v
```

| 모형 | 질문 | 경계 |
| --- | --- | --- |
| `revision-gate` | modern 요청별 metadata와 classic handshake를 섞으면 어디서 거부해야 하는가? | 두 revision의 제한된 판정, 전체 negotiation/transport 구현 아님 |
| `tool-contract` | schema 오류·tool error·RPC error·structured result가 어떻게 다른가? | 명시한 JSON Schema 부분집합, 일반 schema validator 아님 |
| `request-ledger` | 응답 순서·timeout·취소·RPC ID와 업무 key를 어떻게 분리하는가? | explicit clock·합성 원장, 실제 동시 실행·transaction·network 아님 |
| `principal-cache` | principal·authorization context·tenant·policy/catalog 변경 후 cache가 새면 어떻게 찾는가? | 신뢰된 synthetic identity 입력, 실제 OAuth/서명 검증 아님 |

[offline.md](offline.md)에 독립 정답과 반례가 있습니다. runtime oracle은 Python `-O`에서도 제거되지 않는 예외를 사용합니다. 테스트의 SDK 부분은 외부 의존성 없이 mock과 합성 함수로 검사하며, 모형은 실제 SDK 운영 실습을 대체하지 않습니다.
