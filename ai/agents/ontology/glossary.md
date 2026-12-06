# 온톨로지 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

## 전체 구조

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| 온톨로지 | 업무 용어·관계·규칙·허용된 행동을 기계가 읽게 적은 것 | [00](lessons/00-overview-first-graph.md) |
| 지식 그래프 | 트리플(사실)이 모인 그래프. 온톨로지는 이 그래프의 범례 | [00](lessons/00-overview-first-graph.md) |
| TBox / ABox | 스키마(클래스·관계 정의) / 데이터(개체·사실) | [00](lessons/00-overview-first-graph.md) |
| 클래스 / 개체 | 종류(고객) / 실제 하나(김하늘) | [00](lessons/00-overview-first-graph.md) |
| 속성 그래프 | Neo4j 방식. 노드·관계에 키-값 속성을 붙이는 모델 | [00](lessons/00-overview-first-graph.md) |

## RDF와 Turtle

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| RDF | 모든 사실을 주어-술어-목적어 세 칸으로 적는 W3C 표준 | [01](lessons/01-rdf-turtle.md) |
| 트리플 | 사실 하나. `ex:o-1002 shop:placedBy ex:c-lee .` | [01](lessons/01-rdf-turtle.md) |
| IRI | 전 세계에서 겹치지 않는 이름(웹 주소 모양) | [01](lessons/01-rdf-turtle.md) |
| 접두사 | IRI 줄임말. `shop:` = `https://example.org/shop#` | [01](lessons/01-rdf-turtle.md) |
| 리터럴 | 값. 데이터 타입(`xsd:integer`)이나 언어 태그(`@ko`)를 가짐 | [01](lessons/01-rdf-turtle.md) |
| 빈 노드 | 이름 없는 개체 `[ ... ]`. 파일 밖에서 가리킬 수 없음 | [01](lessons/01-rdf-turtle.md) |
| Turtle / N-Triples / JSON-LD | RDF를 적는 파일 형식들. N-Triples는 한 줄에 트리플 하나 | [01](lessons/01-rdf-turtle.md) |
| Named graph | 트리플 묶음에 붙인 이름. 출처·버전 구분 | [03](lessons/03-sparql-fuseki.md) |

## RDFS·OWL 추론

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| RDFS | 클래스 계층·domain·range를 적는 가장 기본 규칙 언어 | [02](lessons/02-rdfs-owl-reasoning.md) |
| OWL 2 / OWL 2 RL | 더 풍부한 규칙 언어 / 그중 규칙 엔진으로 빠르게 계산되는 부분 | [02](lessons/02-rdfs-owl-reasoning.md) |
| domain / range | 관계의 주어 / 목적어 타입. **검사가 아니라 추론** | [02](lessons/02-rdfs-owl-reasoning.md) |
| inverseOf / Transitive | 역관계 / 이어 읽기(a→b→c면 a→c) | [02](lessons/02-rdfs-owl-reasoning.md) |
| FunctionalProperty | 주어 하나에 값 하나. 값이 둘이면 두 값이 같다고 추론 | [02](lessons/02-rdfs-owl-reasoning.md) |
| disjointWith | 두 클래스에 공통 개체 없음. 어기면 모순 | [02](lessons/02-rdfs-owl-reasoning.md) |
| owl:sameAs | 두 IRI가 같은 대상 | [02](lessons/02-rdfs-owl-reasoning.md) |
| 열린 세계 가정(OWA) | 적혀 있지 않음 ≠ 거짓 | [02](lessons/02-rdfs-owl-reasoning.md) |
| 고유 이름 가정(UNA) | 이름이 다르면 다른 대상. SQL은 가정, OWL은 가정 안 함 | [02](lessons/02-rdfs-owl-reasoning.md) |
| 전방 추론 | 추론 결과를 미리 계산해 저장(materialization) | [02](lessons/02-rdfs-owl-reasoning.md) |

## SPARQL과 Fuseki

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| SPARQL | 트리플 패턴에 변수를 넣어 그래프를 질의하는 W3C 언어 | [00](lessons/00-overview-first-graph.md) |
| OPTIONAL / FILTER NOT EXISTS | 있으면 붙이기(LEFT JOIN) / ~가 없는 것만 | [03](lessons/03-sparql-fuseki.md) |
| 경로식 | `p+`(1번 이상), `^p`(역방향), `p/q`(이어서) | [03](lessons/03-sparql-fuseki.md) |
| CONSTRUCT / ASK | 결과를 트리플로 / 예·아니오 | [03](lessons/03-sparql-fuseki.md) |
| SPARQL Update | `INSERT DATA`, `DELETE/INSERT ... WHERE` | [03](lessons/03-sparql-fuseki.md) |
| Apache Jena Fuseki | SPARQL을 HTTP로 제공하는 서버 | [03](lessons/03-sparql-fuseki.md) |
| Graph Store Protocol | 그래프 단위로 파일을 올리고 받는 HTTP 규칙 | [03](lessons/03-sparql-fuseki.md) |
| rdflib | 파이썬 RDF 라이브러리. 이 코스의 메모리 엔진 | [00](lessons/00-overview-first-graph.md) |

## SHACL 검증

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| SHACL | 데이터가 지켜야 할 규칙을 적고 검사하는 W3C 언어 | [04](lessons/04-shacl-validation.md) |
| NodeShape / PropertyShape | 개체 전체 규칙 / 속성 하나 규칙 | [04](lessons/04-shacl-validation.md) |
| target | 검사 대상(`sh:targetClass`, `sh:targetSubjectsOf`) | [04](lessons/04-shacl-validation.md) |
| 닫힌 세계 가정(CWA) | 없는 건 없는 것. SHACL의 기준 | [04](lessons/04-shacl-validation.md) |
| 위반 보고서 | 어떤 개체가 어떤 규칙을 어겼는지(그 자체도 RDF) | [04](lessons/04-shacl-validation.md) |
| 관문 검증 | 외부 데이터를 받아들이기 전, 추론 없이 하는 검증 | [04](lessons/04-shacl-validation.md) |

## 비즈니스 온톨로지

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| Object / Link type | 객체 유형 / 링크 유형(Palantir 용어). 클래스 / 객체 관계에 해당 | [05](lessons/05-business-ontology.md) |
| Action type (행동 유형) | 정해진 입력·조건으로 객체·링크를 함께 바꾸는 변경 묶음 | [05](lessons/05-business-ontology.md) |
| 실행 조건 | 행동을 지금 해도 되는지 묻는 SPARQL ASK | [05](lessons/05-business-ontology.md) |
| Function | 객체로 계산하는 로직. 이 코스에서는 SPARQL 질의 | [05](lessons/05-business-ontology.md) |
| 매핑 계층 | 표의 열 → 온톨로지 속성 대응. 표준은 R2RML·RML | [05](lessons/05-business-ontology.md) |
| PROV-O | 누가·언제·무엇을 했는지 적는 W3C 어휘. 감사 기록에 사용 | [05](lessons/05-business-ontology.md) |

## 온톨로지 기반 에이전트

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| 에이전트 | LLM이 도구를 골라 여러 번 호출하며 일을 끝내는 프로그램 | [06](lessons/06-ontology-agent.md) |
| tool use | 모델이 함수 호출(이름 + JSON 입력)을 요청하는 기능 | [06](lessons/06-ontology-agent.md) |
| 그라운딩 | 모델이 추측 대신 실제 정의·데이터에 근거하게 하기 | [06](lessons/06-ontology-agent.md) |
| 시맨틱 레이어 | 사람 말과 데이터 구조를 잇는 층. 온톨로지가 이 역할 | [06](lessons/06-ontology-agent.md) |
| NL→SPARQL | 자연어 질문을 모델이 SPARQL로 번역 | [06](lessons/06-ontology-agent.md) |
| 사람 승인(HITL) | 실제 변경 직전에 사람이 확인 | [06](lessons/06-ontology-agent.md) |
| GraphRAG | 문서에서 LLM으로 그래프를 뽑아 검색·요약에 쓰는 방식 | [06](lessons/06-ontology-agent.md) |

## 운영

| 용어 | 쉬운 뜻 | 처음 나오는 강의 |
| --- | --- | --- |
| TDB2 | Jena의 디스크 저장소(트랜잭션 지원) | [07](lessons/07-operations.md) |
| N-Quads | 트리플 + 그래프 이름. 데이터셋 백업 형식 | [07](lessons/07-operations.md) |
| 영향 분석 | 바꿀 단어를 쓰는 행동·셰이프·질의를 찾기 | [07](lessons/07-operations.md) |
| sameAs 폭증 | 같다고 추론된 개체끼리 속성이 복제되어 트리플이 n²로 증가 | [07](lessons/07-operations.md) |
