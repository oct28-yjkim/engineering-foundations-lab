# OpenSearch — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 대문자와 소문자를 같게 찾는 일은 어디서 결정될까?

**Where does a search become case insensitive?**

**해설 / Reading**　입문 / Intro

검색어 Book과 책 제목 BOOK을 모두 book으로 바꾸는 분석기라면 같은 토큰을 찾습니다. 제목을 원문 그대로 인덱스에 넣으면 소문자로 바꾼 검색어가 일치하지 않을 수 있습니다.

An analyzer can turn both Book and BOOK into the token book. If a field stores the exact title, lowercasing only the query may miss it.

결과가 없을 때는 원문과 검색어가 각각 어떤 토큰이 됐는지 먼저 대조합니다. 아직 검색에 보이지 않는 새 문서라면 다른 문제입니다.

Compare the indexed tokens with the query tokens. A newly written document that is not yet searchable needs a different check.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

장애 이후 원본 문서와 검색에 보이는 문서의 차이를 확인한다.

After a failure, compare source documents with what the index returns.

[과제 자료 / Exercise material](lessons/07-incident-drills.md) · [원리 더 읽기 / Further reading](lessons/01-analysis-mapping.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

OpenSearch는 분석기·Lucene 세그먼트·샤드·클러스터 관리자가 함께 움직이는 검색 엔진입니다. 이 코스는 **구성 요소를 하나씩 파고드는 기본 트랙(강의 00~07)**과, 소스·논문·별도 환경 과제를 다루는 **심화 트랙(OS01~OS14)**으로 나뉩니다.

기본 트랙의 강의는 모두 같은 여덟 칸으로 되어 있습니다([강의 표준](../../foundations/lesson-standard.md)).

| 순서 | 칸 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어 · 비유 · 실제 뜻 표 |
| 2 | 구조 | 구성 요소 표 + 물리 구조 그림(어디서 실행·저장) + 논리 구조 그림(무엇과 무엇의 관계) |
| 3 | 동작 흐름 | 요청 하나가 처리되는 순서(시퀀스 그림), 상태가 핵심이면 상태 그림 |
| 4 | 기능 한눈에 | 하고 싶은 것 → API |
| 5 | LAB | 복사해 실행하는 bash 블록과 실제로 실행해 채운 예상 출력 |
| 6 | 제약사항과 주의점 | 제약 · 이유 · 대처, 기본값과 한도는 숫자로 |
| 7 | 문제 해결 | 증상 · 원인 · 확인 명령 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Docker Compose v2가 되는 Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu. `curl`, `jq`, `python3` |
| 자원 | 여유 메모리 3GiB, 디스크 2GiB(단일 노드 컨테이너 메모리 상한 2GiB, 힙 512MB) |
| 환경 | [compose.yaml](compose.yaml): OpenSearch 3.9.0(Lucene 10.5.1) 단일 노드, `127.0.0.1:19200`, 보안 플러그인 꺼짐, 스냅샷 리포지토리 볼륨 |
| 다중 노드 | [compose.cluster.yaml](compose.cluster.yaml): 3노드 + 확장 1노드. 호스트 `vm.max_map_count` 262144 이상, 파일 디스크립터 65535 이상 |
| 시작 | [00 강의 LAB 0-1](lessons/00-overview-first-search.md#lab-0-1-단일-노드-띄우기): `source search/opensearch/labs/env.sh` → `lab_up` |
| 비용 | 로컬 Docker만 사용, 클라우드·API 비용 없음 |

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-search.md) | 전체 구조 + 첫 검색 | 문서 하나가 어디에 어떻게 놓이고 검색되나? | 단일 노드 기동, 인덱스·샤드·세그먼트 확인 | 2시간 |
| [01](lessons/01-analysis-mapping.md) | 분석기·매핑 | 왜 이 단어로는 안 찾아지나? | `_analyze`, term과 match, 한국어 cjk, nested, 세그먼트 파일 | 4시간 |
| [02](lessons/02-write-refresh-durability.md) | 쓰기·새로 고침·트랜스로그 | 성공 응답 뒤 언제 보이고 언제 안전한가? | GET과 검색 차이, 재시작 후 트랜스로그 재생, OCC 409, 대량 요청 부분 실패 | 4시간 |
| [03](lessons/03-query-scoring.md) | 쿼리·점수·페이지 | 왜 이 순서이고, 끝까지 어떻게 넘기나? | bool 절 비교, BM25 손계산, 집계, PIT·`search_after` | 4시간 |
| [04](lessons/04-shards-replicas.md) | 샤드·복제본·분산 검색 | 샤드가 여러 개면 무엇이 달라지나? | yellow 원인, 라우팅, DFS 점수, `terms` 오차, `_split` | 4시간 |
| [05](lessons/05-operations-snapshot.md) | 운영·관측·스냅샷 | 무엇을 보고, 어떻게 되돌리나? | 힙·브레이커·스레드 풀, 쓰기 차단, Query Insights, 증분 스냅샷·복원 | 4시간 |
| [06](lessons/06-vector-hybrid.md) | 벡터·하이브리드 | 의미 검색과 키워드 검색을 어떻게 섞나? | k-NN 점수 계산, 필터 위치, min-max와 RRF 비교 | 3시간 |
| [07](lessons/07-incident-drills.md) | 장애 훈련 | 실제 장애를 어떤 순서로 좁히나? | red 인덱스, 디스크 flood stage, 매핑 폭발, text 집계 오류 | 3시간 |

00을 먼저 하고 01~03은 순서대로 진행합니다. 04~06은 관심 순서대로, 07은 마지막에 합니다. 강의마다 LAB 끝의 정리 블록이 그 강의의 인덱스를 지우므로 강의 사이에 노드를 내릴 필요는 없습니다. 모두 끝나면 `lab_down`으로 컨테이너와 볼륨을 지웁니다.

## 4. 시나리오 LAB

강의 LAB과 별도로, 장애를 단계별로 다루는 LAB 문서가 있습니다.

| LAB 문서 | 내용 | 이어지는 강의 |
| --- | --- | --- |
| [기본 LAB](labs/README.md) | 정상 기능 기준선(`engine_lab.py`: 인덱싱·검색·정렬·집계·OCC 정답 비교) | 00~02 |
| [관측 LAB](labs/observation.md) | 지표 수집 범위와 쿼리 비용 | 05 |
| [단계형 사건 LAB](labs/incidents.md) | 새로 고침·대량 요청 오류·쓰기 차단·복제본 미배치·깊은 페이지 5건 | 02·03·05·07 |
| [3→4노드 확장 LAB](labs/scaling-incidents.md) | 복제본 자리 부족, 새 인덱스 red, 노드 이탈과 과반, 라우팅 편중 | 04 |
| [벤치마크 LAB](labs/benchmark.md) | OpenSearch Benchmark로 처리량·지연 시간 포화 | 02·05 |
| [선택 원리 부록](labs/offline.md) | BM25·새로 고침·분산 top-k·하이브리드 필터의 오프라인 모형 | 03·04·06 |

저장소 루트에서 `python3 scripts/lab_run.py search/opensearch`를 실행하면 공통 러너가 위 LAB 문서(벤치마크 제외)와 강의 00~07의 블록을 차례로 실행해 예상 출력과 비교하고, 끝나면 `lab_down`까지 합니다.

## 5. 심화 트랙

기본 트랙을 마친 뒤 필요한 주제를 고릅니다. 토큰 그래프·외부 버전·평가 설계·투표 구성·보안·ANN 재현율·소스 추적을 다룹니다. [심화 강의 안내](advanced/README.md) · [28주 커리큘럼](curriculum.md)

## 6. 참고 문서

[운영 런북](operations.md) · [평가·완료 기준](assessment.md) · [소스·논문 지도](source-reading.md) · [검증 기록](labs/validation.md)

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 검색 결과 열두 건과 입력 오류 한 건을 어떻게 구별할까?](lessons/08-routing-and-ingest.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
