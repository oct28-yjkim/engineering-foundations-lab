# 온톨로지 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 같은 주문 번호가 두 줄이면 주문도 두 건일까?

**Do two rows with one order number mean two orders?**

**해설 / Reading**　입문 / Intro

서로 다른 판매자가 각각 주문 42를 발급했습니다. 번호가 판매자 안에서만 고유하면 두 줄을 합치는 순간 주문 하나가 사라집니다.

Two merchants each issue order 42. Merging on a merchant-local number loses an order.

판매자와 번호의 조합으로 대상을 구분한 뒤 필요한 속성을 검증하세요. 같은 대상을 가리킨다는 판단과 빠진 값을 찾는 검사는 별개입니다.

Identify an order by merchant and number, then validate its properties. Identity resolution and missing-field checks answer different questions.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

규칙 하나를 바꿔 새로 추론한 관계와 검증 위반을 구별한다.

Change one rule and separate inferred facts from validation failures.

[과제 자료 / Exercise material](lessons/04-shacl-validation.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-graph.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

먼저 사실을 적는 법(01)과 규칙으로 사실을 채우는 법(02), 그래프에 묻는 법(03)을 익힌 뒤, 데이터가 규칙을 지키는지 검사하고(04), 업무 행동을 정의해(05), 그 위에 에이전트를 올립니다(06). 마지막으로 운영 사고를 재현합니다(07). 00~07 모두 같은 상점 데이터(고객 3명, 주문 4건)를 계속 씁니다.

모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 구성 요소와 파일 (다이어그램) |
| 3 | 동작 흐름 | 요청 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 명령 |
| 5 | LAB | 복사해서 실행하는 bash, 예상 결과 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| 8 | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [LAB 환경 준비](labs/README.md) | 파이썬 가상환경 + rdflib·owlrl·pySHACL (5분). Fuseki(03·07강)는 Docker 필요 |

모든 bash 블록은 **저장소 루트**에서 `source ai-agents/ontology/labs/env.sh` 후 실행합니다.

## 3. 강의

| 강의 | 계층 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-graph.md) | 전체 구조 | 온톨로지·지식 그래프·에이전트는 어떻게 쌓이나? | 첫 쿼리, 추론 맛보기 | 1.5시간 |
| [01](lessons/01-rdf-turtle.md) | 데이터 모델 | 사실을 어떤 값 종류로 적어야 사고가 없나? | 문자열 숫자, 빈 노드 중복 | 2시간 |
| [02](lessons/02-rdfs-owl-reasoning.md) | 추론 | 규칙이 무엇을 채우고, 무엇을 잘못 채우나? | domain 오용, sameAs | 3시간 |
| [03](lessons/03-sparql-fuseki.md) | 쿼리·서버 | 업무 질문을 어떻게 쿼리로 바꾸고 서버로 제공하나? | 지연 배송, Fuseki HTTP | 3시간 |
| [04](lessons/04-shacl-validation.md) | 검증 | 데이터가 규칙을 지키는지 어떻게 검사하나? | 추론 모드 비교 | 2시간 |
| [05](lessons/05-business-ontology.md) | 업무 모델 | 객체·링크·행동으로 업무를 어떻게 옮기나? | CSV 관문, 행동 거절 4종 | 3시간 |
| [06](lessons/06-ontology-agent.md) | 에이전트 | 온톨로지에서 도구를 만들어 LLM을 어떻게 안전하게 쓰나? | 승인 흐름, Claude 실행 | 3시간 |
| [07](lessons/07-operations.md) | 운영 | 저장·변경·성능 사고를 어떻게 막나? | sameAs 폭증, 경로식 폭발 | 3시간 |

합계 약 20시간. 06강 LAB 6-5(실제 Claude)만 유료이고, 나머지는 무료입니다.

## 4. 완료 기준

- 실습 상점 온톨로지에 새 클래스(예: 반품 `shop:Return`)와 관계를 추가하고, 그에 맞는 셰이프와 행동(`RequestReturn`)을 정의해 `act run`으로 실행·거절을 모두 보여 줄 수 있다.
- 에이전트에게 "반품 요청 처리" 요청을 주었을 때 도구 호출 순서와 거절 사유를 설명할 수 있다.
- 02강·07강의 sameAs 사고를 다른 사람에게 재현해 보이고, 막는 셰이프를 제시할 수 있다.
