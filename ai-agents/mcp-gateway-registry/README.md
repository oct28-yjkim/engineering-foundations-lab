# MCP Gateway & Registry · 두 창고의 재고를 한곳에서 조회하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [AI 에이전트](../README.md) · [GitHub 원본 프로젝트](https://github.com/agentic-community/mcp-gateway-registry)

서울 창고에는 상품이 7개, 부산 창고에는 2개 있습니다. 두 창고가 모두 `lookup_inventory`라는 이름으로 재고를 알려 준다면, 챗봇은 어떻게 서울 창고를 골라야 할까요?

[**00. 이름이 같은 재고 조회 도구 두 개를 어떻게 구별할까요?**](lessons/00-virtual-tools.md)

[MCP 첫 호출](../mcp/lessons/00-overview-first-call.md)에서 도구 하나를 불러 본 독자를 위한 15분 실습입니다. [MCP Gateway & Registry](https://github.com/agentic-community/mcp-gateway-registry)는 여러 서버와 도구를 등록해 두고, 앱이 게이트웨이를 통해 필요한 도구를 호출할 수 있게 합니다. 이번에는 **가상 MCP 서버** 하나에 두 창고의 조회 도구를 묶습니다.

## 실습 준비

[실습 파일을 내려받고](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 저장소 최상위 폴더에서 Python 3.9 이상으로 실행하세요. Windows에서는 `py -3`을 써도 됩니다.

```bash
python3 ai-agents/mcp-gateway-registry/labs/inventory.py
```

화면에 `seoul_stock`과 `busan_stock`이 보이면 [강의 실습](lessons/00-virtual-tools.md#5-lab)에서 같은 상품을 두 번 조회하세요. 한 줄의 결과에서 **앱이 부른 이름, 실제 창고 경로, 창고가 받은 도구 이름**을 짚을 수 있으면 됩니다.

[가상 서버 설정 예제](labs/warehouses.json)와 Python 표준 라이브러리만 사용합니다. 실제 게이트웨이와 창고 서버를 띄우지 않으며 모델, 계정, Docker가 필요 없습니다. [실제 배포 절차](https://github.com/agentic-community/mcp-gateway-registry#quick-start)는 원본 프로젝트에서 확인하세요.

[짧은 예제](labs/basics.md) · [용어 사전](glossary.md) · [검증 기록](labs/validation.md) · [다음 질문 · 조회할 수 있으면 예약도 할 수 있을까요?](../mcp/lessons/04-authorization-trust.md)
