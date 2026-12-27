# MCP Gateway & Registry · 서버 등록과 도구 호출

<!-- reading:start -->

<a id="read"></a>

## 이름이 같은 두 재고 도구를 어떻게 구별할까?

**How do you distinguish two tools with the same name?**

**해설 / Reading**　기초 / Basic

동쪽과 서쪽 창고가 모두 재고 조회라는 이름을 씁니다. 이름만 남기면 재고 0권이 어느 창고의 답인지 알 수 없습니다.

East and West both expose an inventory lookup. A result of zero is ambiguous if the warehouse identity is lost.

앱에 보이는 별칭과 실제 백엔드의 연결을 기록합니다. 별칭을 바꿔도 같은 창고로 간다면 등록과 전달을 따로 확인하세요.

Record the mapping from public alias to backend. If both aliases reach one warehouse, check registration and forwarding separately.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

백엔드 두 개의 별칭과 전달 헤더를 확인해 어느 창고로 갔는지 판정한다.

Trace both aliases through their headers to the responding warehouses.

[과제 자료 / Exercise material](backend-onboarding.md) · [원리 더 읽기 / Further reading](lessons/00-virtual-tools.md) · [관련 글 / Related · MCP](../mcp/learning-path.md#read)

<!-- reading:end -->

---

[서울과 부산의 수량을 조회한 뒤 언제 멈춰야 할까요?](../ai-engineering/lessons/06-agent-loop.md) · [재고 예약 승인 실습](../ai-engineering/lessons/07-approval.md)

[전체 학습 지도](../../STUDY_GUIDE.md) · [AI 에이전트](../README.md) · [GitHub 원본 프로젝트](https://github.com/agentic-community/mcp-gateway-registry)

레지스트리는 서버와 도구의 목록을 관리합니다. 게이트웨이는 앱을 사용하는 사람의 권한을 확인하고 요청을 해당 서버로 보냅니다. 이 과정에서는 서울과 부산의 재고를 조회하는 예제로 두 역할을 살펴봅니다.

## 목적에 맞는 문서 찾기

| 지금 하려는 일 | 읽을 문서 | 필요한 준비 |
| --- | --- | --- |
| MCP로 도구 하나를 처음 호출합니다. | [MCP 첫 호출](../mcp/lessons/00-overview-first-call.md) | Bash와 Python 3.10 이상, curl, jq |
| 같은 이름의 도구를 한 주소에 묶습니다. | [00. 이름이 같은 재고 조회 도구 두 개를 어떻게 구별할까요?](lessons/00-virtual-tools.md) | Python 3.9 이상, 약 15분 |
| 이미 배포한 서버를 게이트웨이에 연결합니다. | [백엔드 온보딩 가이드 초안](backend-onboarding.md) | 테스트 서버, 레지스트리, 등록·권한 설정 담당자 |
| 요청별 헤더를 전달하고 로그인한 사용자를 확인합니다. | [MCP 요청 헤더 전달과 사용자 확인](request-headers.md) | 로컬 HTTP 실습은 Python 3.9 이상, 원본 필터 검증은 Linux와 Nginx |
| 팀에 등록을 요청하고 결과를 남깁니다. | [등록 신청서와 검증표](onboarding-checklist.md) | 백엔드 주소, 도구 목록, 테스트 계정 |

## 실습 준비

[실습 파일을 내려받고](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 저장소 최상위 폴더에서 실행합니다. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

```bash
python3 ai-agents/mcp-gateway-registry/labs/inventory.py
python3 ai-agents/mcp-gateway-registry/labs/inventory.py --call seoul_stock
python3 ai-agents/mcp-gateway-registry/labs/inventory.py --call busan_stock
```

첫 명령은 도구 이름 두 개를 출력합니다. 다음 두 명령에서는 같은 상품을 조회합니다. 출력의 경로와 수량을 함께 읽어 보세요.

| 앱이 선택한 별칭 | 선택한 창고 | 창고가 받은 이름 | `widget-a` 수량 |
| --- | --- | --- | --- |
| `seoul_stock` | `/seoul` | `lookup_inventory` | 7개 |
| `busan_stock` | `/busan` | `lookup_inventory` | 2개 |

[짧은 예제](labs/basics.md)에서 이름을 세어 보고 [강의 실습](lessons/00-virtual-tools.md#5-lab)에서 별칭을 없애 보세요. [예제 설정](labs/warehouses.json)과 [Python 코드](labs/inventory.py)는 내 컴퓨터에서만 동작합니다. 모델, 계정과 Docker가 필요 없고 따로 정리할 서버도 없습니다.

## 실제 서버를 연결할 때

먼저 서울 창고 한 곳만 등록합니다. [조회 성공과 권한 거부](backend-onboarding.md#test)를 확인한 뒤 부산 창고도 같은 방식으로 검증하세요. 두 창고를 한 주소로 제공할 때 가상 서버와 별칭이 필요합니다. 게이트웨이 설치부터 시작한다면 [원본 프로젝트의 설치 안내](https://github.com/agentic-community/mcp-gateway-registry#quick-start)를 참고하세요.

[용어 사전](glossary.md) · [로컬 실습 검증 기록](labs/validation.md) · [도구 호출 권한](../mcp/lessons/04-authorization-trust.md)
