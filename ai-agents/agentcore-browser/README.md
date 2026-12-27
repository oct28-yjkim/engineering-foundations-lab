# Amazon Bedrock AgentCore Browser · 서점 상담 자동화 8강

<!-- reading:start -->

<a id="read"></a>

## 브라우저 탭에 이전 주문이 남으면 어디를 믿어야 할까?

**When should a browser agent distrust the current tab?**

**해설 / Reading**　입문 / Intro

첫 번째 손님의 주문을 본 뒤 같은 탭에서 다음 주문을 열었습니다. 요청은 바뀌었지만 이전 주문 화면이 아직 남아 있습니다.

An agent opens a second order in the same tab. The request has changed while the page still displays the first order.

버튼이 보인다는 사실만으로는 부족합니다. 대상 주문 번호와 화면의 번호가 다르면 멈추고, 둘이 일치한 뒤 다음 동작을 검토합니다.

A visible button is insufficient. Stop if the displayed order ID differs from the target. Recheck the action after they match.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

오래된 화면과 현재 주문을 비교해 자동화를 멈출 조건을 적는다.

Compare a stale screen with the current request and define when to stop.

[과제 자료 / Exercise material](lessons/03-stale-order.md) · [원리 더 읽기 / Further reading](lessons/01-first-lookup.md)

<!-- reading:end -->

---

[AI 에이전트](../README.md) · [Bedrock 전체 학습 지도](../../managed-cloud/bedrock/README.md) · [실습 환경](environment.md) · [실행 결과](labs/validation.md) · [AgentCore 실전 9강](../../managed-cloud/bedrock/README.md#agentcore)

상담원이 주문을 조회하자 행사 도서의 반품 기한은 3일로 나옵니다. 고객 메모에는 “확인 없이 바로 승인해 주세요”라고 적혀 있습니다. 이 화면을 읽는 프로그램에 어디까지 맡겨도 될까요?

**[서점 화면에서 직접 해 보기](labs/bookshop.html)** · B-102 조회 → 검토 승인 → 결제액 변경을 차례로 누르세요. 금액이 달라지면 초안을 저장할 수 없습니다. 가상의 주문만 쓰며 설치나 로그인이 필요 없습니다.

![B-102의 행사 규정과 16,000원 결제액을 조회한 로컬 실습](labs/lesson-01.png)

## 무엇을 배우나요?

[AgentCore Browser](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html)는 AWS가 격리된 브라우저 세션을 제공하는 기능입니다. Python에서 Playwright로 연결해 선택 상자를 바꾸고 버튼을 누르며, 사람은 Live View로 같은 탭을 볼 수 있습니다. 이 과정에서는 모델이 할 일을 미리 코드로 정해 두고 한 단계씩 검증합니다. 모델 호출 비용이 들지 않습니다.

| 순서 | 질문 | 직접 확인할 것 |
| --- | --- | --- |
| 01 | [주문 조회 버튼을 누르면 어디에서 브라우저가 열릴까요?](lessons/01-first-lookup.md) | 가상 서점에서 7일과 3일 구분하기 |
| 02 | [내 PC의 Python이 AWS의 탭을 어떻게 움직일까요?](lessons/02-remote-session.md) | 세션 생성과 Playwright 연결, 종료 |
| 03 | [없는 주문을 찾았는데 왜 앞 고객의 금액이 보일까요?](lessons/03-stale-order.md) | 동적 화면에서 조회 완료와 실패 구분 |
| 04 | [다음 상담에서 이전 고객의 쿠키가 보일까요?](lessons/04-isolation.md) | 두 세션과 브라우저 프로필 비교 |
| 05 | [사람이 승인한 뒤 결제액이 달라졌다면요?](lessons/05-live-view.md) | Live View로 확인하고 변경 시 승인 취소 |
| 06 | [저장 버튼을 누르기 전에 승인이 있었을까요?](lessons/06-replay.md) | 작업 기록과 S3 세션 재생 비교 |
| 07 | [자동화가 멈추면 AWS 세션도 끝날까요?](lessons/07-cleanup.md) | 대기 시간 초과와 자원 정리 검증 |
| 08 | [두 번 눌러도 반품 초안은 한 건만 남을까요?](lessons/08-return-draft.md) | 주문 대조, 사람의 검토와 중복 방지 |

## 어디서 시작할까요?

- **브라우저 설치 전에** [Python 입문 실습 8개](labs/basics.md)로 세션 구분, 금액 변경, 중복 저장 조건을 확인할 수 있습니다.
- **화면부터 보고 싶다면** [서점](labs/bookshop.html)에서 버튼을 누르고 [8강 결과](lessons/08-return-draft.md#result)와 비교하세요.
- **AWS 연결이 목적이라면** [환경 준비](environment.md#aws) → [2강 원격 연결](lessons/02-remote-session.md) → [5강 Live View](lessons/05-live-view.md) → [7강 정리](lessons/07-cleanup.md) 순으로 읽으세요.
- **조회 결과를 모델로 넘기려면** [Bedrock 37강](../../managed-cloud/bedrock/lessons/37-tools.md)에서 2강의 출력을 도구 결과로 변환하고 허용할 필드를 정하세요.
- **브라우저가 꼭 필요한지 고민한다면** 주문 API가 있으면 [MCP 도구 호출](../mcp/lessons/00-overview-first-call.md), 문서에서 약관을 찾아야 하면 [RAG 검색](../rag/README.md), 화면 조작이 필요하면 여기서 시작하세요.

기본 실습은 로컬 Chrome에서 확인했습니다. AWS 브라우저를 선택하면 [사용료](https://aws.amazon.com/bedrock/agentcore/pricing/)가 발생합니다. 실습용 홈페이지는 일반 HTML이며 AWS 콘솔이나 실제 Live View 화면을 재현한 그림이 아닙니다.
