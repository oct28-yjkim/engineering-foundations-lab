# 서점 챗봇으로 배우는 RAG · 입문부터 운영까지 60편

<!-- reading:start -->

<a id="read"></a>

## 반품 규정을 찾아도 환불액이 틀릴 수 있는 이유는?

**Why can the right return policy lead to the wrong refund?**

**해설 / Reading**　입문 / Intro

상담원이 주문 B17의 반품을 처리합니다. 검색된 영수증 합계 24,000원은 정확합니다. 그런데 영수증의 주문 번호가 B71입니다. 같은 책을 산 다른 고객의 금액까지 답변에 섞일 수 있습니다.

An agent is handling a return for order B17. The retrieved receipt adds up to ₩24,000, but its order ID is B71. Another customer bought the same book. Their receipt could slip into the answer.

규정은 반품 가능 여부에, 같은 주문의 검산 기록은 금액에 연결합니다. 불일치가 남으면 확인된 부분까지만 답합니다.

Cite the policy for eligibility and the verified order for the amount. If they cannot be reconciled, state only what you can support.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

영수증의 합계와 규정을 따로 검증한 뒤 답변을 보류할 근거를 고른다.

Separate the evidence for eligibility from the evidence for the amount.

[과제 자료 / Exercise material](lessons/59-receipt.md) · [원리 더 읽기 / Further reading](lessons/01-first.md) · [관련 글 / Related · RAG 평가 / RAG evaluation](../rag-evaluation/README.md#read)

<!-- reading:end -->

---

검색 증강 생성(RAG)은 질문에 맞는 자료를 찾아 언어 모델이 그 자료를 읽고 답하도록 만드는 방식입니다. 가상 서점의 규정 세 줄로 시작해 검색이 놓친 문장, 모델에 전달되지 않은 문장, 잘못 인용한 문장을 각각 찾아봅니다.

[01편부터 읽기](lessons/01-first.md) · [Python으로 바로 만들기](lessons/03-python.md) · [어디서 틀렸는지 찾기](#debug) · [실습 검증 기록](labs/validation.md)

## 관심사별로 읽기

- **처음 만드는 챗봇**　[01](lessons/01-first.md) → [02](lessons/02-cards.md) → [03](lessons/03-python.md) → [04](../rag-evaluation/lessons/00-retrieval-and-answer.md) → [08](../ai-engineering/lessons/03-chunking.md) → [10](../rag-evaluation/lessons/01-metadata.md) → [13](lessons/13-vectors.md) → [17](lessons/17-recall.md) → [23](../ai-engineering/lessons/04-reranking.md) → [29](lessons/29-abstain.md)
- **검색 품질 개선**　[11](lessons/11-korean.md) → [12](lessons/12-bm25.md) → [15](lessons/15-rrf.md) → [16](lessons/16-dataset.md) → [18](lessons/18-ranking.md) → [22](lessons/22-hyde.md) → [24](lessons/24-cross.md) → [25](lessons/25-mmr.md) → [35](lessons/35-bench.md)
- **논문과 수학**　[13](lessons/13-vectors.md) → [31](lessons/31-exact.md) → [32](lessons/32-hnsw.md) → [38](lessons/38-graph.md) → [39](lessons/39-raptor.md) → [40](lessons/40-pages.md) → [41](lessons/41-original.md) → [42](lessons/42-negatives.md) → [43](lessons/43-colbert.md) → [44](lessons/44-critique.md)
- **운영과 장애 대응**　[46](lessons/46-access.md) → [48](lessons/48-updates.md) → [49](lessons/49-deletion.md) → [50](lessons/50-cache.md) → [51](lessons/51-deploy.md) → [52](lessons/52-trace.md) → [54](lessons/54-fallback.md) → [55](lessons/55-rollout.md) → [57](lessons/57-incidents.md) → [60](lessons/60-finale.md)

<a id="run"></a>

## 실습 준비

- **실행 결과 보기**　먼저 코드를 실행한 뒤 코드 아래의 **실행 결과** 또는 **예상 출력**을 눌러 비교하세요. 글 끝의 **실습 설명과 실행 결과**에서 제목을 누르면 조건별 비교표와 해설이 펼쳐지고, 다시 누르면 접힙니다. 글 위의 **실습 결과 바로 보기**를 누르면 해설이 바로 열립니다.
- **종이로 먼저**　01·02편은 가상의 규정을 직접 읽고 숫자에 표시하는 것부터 시작합니다. 예제에 나오는 기간과 금액은 학습용입니다.
- **Python으로 검산**　새 실습은 Python 3.9 이상에서 표준 라이브러리만 씁니다. Bash나 WSL에서는 명령 블록 전체를 실행하세요. Windows에서는 첫 줄의 Python 호출과 마지막 줄의 PY를 빼고 그 사이를 UTF-8 파일로 저장해 Python으로 실행할 수 있습니다.
- **실제 모델과 서버**　03편의 선택 실습은 이미 설치한 로컬 모델을 사용합니다. 35편은 검색 서버 실험 절차와 합성 기록의 계산을 나눴습니다. 본문의 가상 점수와 시간은 제품 성능 측정값이 아닙니다.

04·08·10·23편은 같은 서점 예제를 다루는 다른 과정의 원문입니다. 해당 글에서는 상단과 하단의 **서점 챗봇으로 배우는 RAG** 링크로 이 순서를 이어갈 수 있습니다.

## 1부 · 첫 질문과 근거

일반 상품 7일, 행사 상품 3일, 배송 2일. 서점의 세 문장 중 답에 쓸 문장을 직접 고릅니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 01 | [챗봇은 우리 서점의 반품 규정을 어떻게 알까요?](lessons/01-first.md) | 검색 증강 생성 · RAG |
| 02 | [종이에 쓴 문장 세 개로 RAG를 해 볼까요?](lessons/02-cards.md) | 문서 ID와 검색 점수 |
| 03 | [벡터 DB 없이 Python으로 첫 RAG 만들기](lessons/03-python.md) | Python · 프롬프트 |
| 04 | [반품 규정을 찾았는데 챗봇은 왜 기한을 틀릴까요?](../rag-evaluation/lessons/00-retrieval-and-answer.md) | 검색·인용·정답 구분 |
| 05 | [규정이 매주 바뀐다면 모델도 매주 다시 학습해야 할까요?](lessons/05-choices.md) | 긴 문맥과 미세 조정 |

## 2부 · 문서 수집과 분할

공지를 고치거나 표를 옮길 때 어떤 정보가 사라지는지 원문과 대조합니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 06 | [웹 공지와 PDF에 같은 규정이 있으면 두 번 저장할까요?](lessons/06-ingest.md) | 수집과 중복 제거 |
| 07 | [PDF에서는 3일인데 추출한 글에는 왜 30일로 보일까요?](lessons/07-pdf.md) | OCR과 표 복원 |
| 08 | [반품 기한이 왜 제목과 다른 조각에 들어갔을까요?](../ai-engineering/lessons/03-chunking.md) | 청크와 조항 경계 |
| 09 | [한 문장으로 찾고 한 절을 통째로 읽히면 어떨까요?](lessons/09-parent.md) | 부모와 자식 조각 |
| 10 | [행사 도서의 반품 기한이 왜 다시 7일로 나올까요?](../rag-evaluation/lessons/01-metadata.md) | 메타데이터 필터 |

## 3부 · 한국어 검색과 임베딩

“할인받은 책을 돌려보낼래요”와 “BK-031 반품”을 같은 방식으로 찾을 수 있을까요?

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 11 | [‘반품기한’과 ‘반품 기한’은 같은 단어일까요?](lessons/11-korean.md) | 한국어 분석과 역인덱스 |
| 12 | [모든 문서에 ‘반품’이 있다면 무엇으로 순위를 매길까요?](lessons/12-bm25.md) | BM25와 길이 보정 |
| 13 | [‘돌려보내다’와 ‘반품하다’가 가깝다는 말은 무슨 뜻일까요?](lessons/13-vectors.md) | 임베딩과 코사인 유사도 |
| 14 | [한국어 임베딩 모델은 무엇을 기준으로 고를까요?](lessons/14-model.md) | 임베딩 모델 비교 |
| 15 | [상품 코드는 정확히, 고객 말투는 유연하게 찾을 수 있을까요?](lessons/15-rrf.md) | 하이브리드 검색 · RRF |

## 4부 · 검색과 답변 평가

같은 후보를 두고도 검색 성공, 인용의 적합성, 정답 여부가 다르게 나오는 이유를 계산합니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 16 | [챗봇 시험 문제 30개를 어떻게 만들까요?](lessons/16-dataset.md) | 정답표와 평가 누수 |
| 17 | [필요한 조항 둘 중 하나만 찾았다면 검색에 성공한 걸까요?](lessons/17-recall.md) | Hit · Precision · Recall |
| 18 | [정확한 규정이 뒤로 밀려도 검색 점수는 같을까요?](lessons/18-ranking.md) | MRR과 nDCG |
| 19 | [출처 하나로 답변 속 세 가지 주장을 모두 뒷받침할 수 있을까요?](lessons/19-claims.md) | 정확성과 근거 충실성 |
| 20 | [AI가 채점한 답을 어디까지 믿을 수 있을까요?](lessons/20-judge.md) | LLM 평가자와 RAGAS |

## 5부 · 검색어 개선과 재순위

정답이 후보 밖에 있을 때와 두 번째 줄에 있을 때를 나눠 고칩니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 21 | [“그럼 이건요?”를 검색창에 그대로 넣어도 될까요?](lessons/21-rewrite.md) | 대화형 질문 재작성 |
| 22 | [고객의 짧은 질문을 여러 방식으로 바꾸면 더 잘 찾을까요?](lessons/22-hyde.md) | Multi-Query와 HyDE |
| 23 | [정답이 검색됐는데 왜 두 번째 줄에 있을까요?](../ai-engineering/lessons/04-reranking.md) | 후보 깊이와 재순위 |
| 24 | [후보 50개를 다시 읽히는 비용을 들일 만할까요?](lessons/24-cross.md) | 교차 인코더 |
| 25 | [검색한 두 문장이 같은 공지의 사본이라면요?](lessons/25-mmr.md) | 다양성 · MMR |

## 6부 · 문맥과 인용 설계

검색에 성공한 다음부터 모델이 답을 내놓기까지 실제로 어떤 근거가 남았는지 살펴봅니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 26 | [검색한 문서 열 개 중 몇 개가 모델에 전달됐을까요?](lessons/26-budget.md) | 컨텍스트와 토큰 예산 |
| 27 | [같은 조항을 맨 앞, 가운데, 끝에 넣으면 답이 달라질까요?](lessons/27-position.md) | Lost in the Middle |
| 28 | [“단, 개봉한 경우는 제외”가 요약에서 사라졌다면요?](lessons/28-compress.md) | 문맥 압축과 예외 조건 |
| 29 | [규정이 없을 때와 주문 정보가 빠졌을 때, 어떻게 답해야 할까요?](lessons/29-abstain.md) | 답변 보류와 되묻기 |
| 30 | [각 문장 옆의 출처를 누르면 정확한 조항이 열릴까요?](lessons/30-citations.md) | 출처 추적 |

## 7부 · 벡터 검색의 내부 구조

전수 검색을 기준으로 삼아 속도와 저장 공간을 아끼는 과정에서 어떤 이웃을 잃는지 확인합니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 31 | [모든 벡터를 비교한 결과가 왜 필요할까요?](lessons/31-exact.md) | 전수 검색과 ANN |
| 32 | [전체를 보지 않고도 가까운 문서를 찾는 HNSW의 원리](lessons/32-hnsw.md) | HNSW 그래프 탐색 |
| 33 | [벡터를 압축하면 어떤 문서가 순위에서 밀릴까요?](lessons/33-compression.md) | IVF와 곱 양자화 |
| 34 | [조건에 맞는 문서가 있는데 검색 결과가 왜 0건일까요?](lessons/34-filters.md) | 필터 적용 순서 |
| 35 | [Qdrant와 OpenSearch를 같은 조건에서 비교하려면](lessons/35-bench.md) | 벤치마크 설계 |

## 8부 · 여러 자료를 연결하는 검색

한 주문의 수령일에서 전체 상담 기록의 공통 주제까지, 질문마다 필요한 자료 구조를 고릅니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 36 | [“어제 산 책을 오늘 반품할 수 있나요?”에 답하려면](lessons/36-sql.md) | SQL과 문서 검색 |
| 37 | [선물로 받은 책에 어떤 판매자의 규정이 적용될까요?](lessons/37-hops.md) | 다단계 검색 |
| 38 | [상담 기록 전체에서 반복되는 불만을 어떻게 찾을까요?](lessons/38-graph.md) | GraphRAG |
| 39 | [수백 쪽 약관에서 전체 원칙과 세부 예외를 함께 찾으려면](lessons/39-raptor.md) | RAPTOR |
| 40 | [글자로 풀면 망가지는 요금표를 이미지로 검색할 수 있을까요?](lessons/40-pages.md) | 멀티모달 검색 · ColPali |

## 9부 · 논문에서 에이전트까지

논문에서 한 가지 연산이나 의사 결정을 꺼내 작은 숫자로 검산합니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 41 | [RAG를 제안한 논문은 검색과 생성을 어떻게 묶었을까요?](lessons/41-original.md) | RAG-Sequence와 RAG-Token |
| 42 | [검색 모델에 왜 헷갈리는 오답을 가르칠까요?](lessons/42-negatives.md) | DPR과 어려운 오답 |
| 43 | [문서 하나를 벡터 하나로 표현하면 무엇을 놓칠까요?](lessons/43-colbert.md) | ColBERT와 MaxSim |
| 44 | [언제 검색하고, 찾은 근거가 부실하면 어떻게 할까요?](lessons/44-critique.md) | Self-RAG와 CRAG |
| 45 | [검색을 반복하는 에이전트는 언제 멈춰야 할까요?](lessons/45-agent.md) | Agentic RAG |

## 10부 · 접근 권한과 데이터 관리

다른 고객의 정보와 오래된 조항이 나타나는 경로를 찾아봅니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 46 | [고객에게 상담원 전용 메모가 보이지 않게 하려면](lessons/46-access.md) | 접근 제어 |
| 47 | [검색된 PDF에 챗봇을 향한 지시가 적혀 있다면요?](lessons/47-injection.md) | 간접 프롬프트 주입 |
| 48 | [어제 고친 공지가 오늘도 예전 문구로 검색되는 이유](lessons/48-updates.md) | 증분 갱신 |
| 49 | [삭제한 상담 기록은 검색 인덱스와 로그에서도 사라질까요?](lessons/49-deletion.md) | 삭제 전파 |
| 50 | [질문이 같으면 이전 고객의 답을 재사용해도 될까요?](lessons/50-cache.md) | 캐시 격리 |

## 11부 · 배포와 장애 대응

응답 시간, 비용, 권한, 품질을 같이 보며 새 버전을 유지할지 판단합니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 51 | [내 PC에서 만든 챗봇을 여러 사람이 쓰게 하려면](lessons/51-deploy.md) | 배포 구조 |
| 52 | [답변까지 8초, 검색과 생성 중 어디가 느릴까요?](lessons/52-trace.md) | 분산 추적과 TTFT |
| 53 | [더 많이 찾아서 더 길게 답하면 한 달 비용은 얼마나 늘까요?](lessons/53-cost.md) | 서비스 비용 |
| 54 | [검색 서버가 멈춰도 챗봇은 계속 대답해야 할까요?](lessons/54-fallback.md) | 장애 대응 |
| 55 | [임베딩 모델을 바꾼 뒤 일부 질문만 틀리기 시작했다면](lessons/55-rollout.md) | 카나리 배포와 복귀 |

## 12부 · 분야별 프로젝트

업무별로 작은 검증 프로그램을 작성한 뒤, 첫 서점 예제로 돌아와 개선 기능을 하나씩 빼 봅니다.

| 편 | 질문 | 핵심 개념 |
| --- | --- | --- |
| 56 | [사내 위키 챗봇은 부서 이동을 어떻게 반영할까요?](lessons/56-wiki.md) | 사내 위키 |
| 57 | [장애 대응 챗봇이 예전 버전의 복구 절차를 추천한다면](lessons/57-incidents.md) | Kubernetes 운영 문서 |
| 58 | [코드베이스에서 반품 기한을 실제로 계산하는 함수 찾기](lessons/58-code.md) | 코드 검색과 AST |
| 59 | [영수증과 반품 규정을 함께 읽고 환불액을 설명할 수 있을까요?](lessons/59-receipt.md) | 영수증과 규정 결합 |
| 60 | [서점 챗봇을 다시 채점하면, 어떤 기능을 남겨야 할까요?](lessons/60-finale.md) | 기능별 효과 검증 |

<a id="debug"></a>

## 증상에서 원인 찾기

| 증상 | 확인할 기록 | 관련 글 |
| --- | --- | --- |
| 정답 조항이 후보에 없습니다 | 추출된 원문, 조각 경계, 필터와 검색어 | [07](lessons/07-pdf.md) · [08](../ai-engineering/lessons/03-chunking.md) · [10](../rag-evaluation/lessons/01-metadata.md) · [11](lessons/11-korean.md) · [21](lessons/21-rewrite.md) · [34](lessons/34-filters.md) |
| 정답이 검색됐지만 모델 입력에 없습니다 | 재순위 결과와 최종 문서 ID | [23](../ai-engineering/lessons/04-reranking.md) · [24](lessons/24-cross.md) · [26](lessons/26-budget.md) |
| 근거를 줬는데 예외를 무시합니다 | 문서 위치, 요약 전후의 조건 | [27](lessons/27-position.md) · [28](lessons/28-compress.md) · [29](lessons/29-abstain.md) |
| 숫자는 맞지만 출처가 틀립니다 | 주장별 인용과 적용 버전 | [04](../rag-evaluation/lessons/00-retrieval-and-answer.md) · [19](lessons/19-claims.md) · [30](lessons/30-citations.md) |
| 다른 사용자에게만 보여야 할 문서가 보입니다 | 권한과 캐시 범위 | [46](lessons/46-access.md) · [50](lessons/50-cache.md) · [56](lessons/56-wiki.md) |
| 배포 뒤 일부 질문만 틀립니다 | 유형별 점수와 모델·인덱스 쌍 | [14](lessons/14-model.md) · [55](lessons/55-rollout.md) · [60](lessons/60-finale.md) |

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>검색 범위에 따라 답할 수 있는 질문</summary>

처음 질문으로 돌아가 보겠습니다. 고객은 행사 상품의 반품 기한과 배송비를 물었습니다. 기한은 P2에, 배송비는 P4에 있습니다. [17편의 코드](lessons/17-recall.md#4-lab)에서 검색 결과를 세 건까지 읽을 때와 네 건까지 읽을 때를 비교했습니다.

| 검색 범위 | 찾은 근거 | 답할 수 있는 내용 |
| --- | --- | --- |
| 상위 3건 | P2 한 건 · 재현율 50% | 기한은 확인했지만 배송비는 알 수 없습니다. |
| 상위 4건 | P2와 P4 두 건 · 재현율 100% | 두 질문에 각각 출처를 붙일 수 있습니다. |

두 경우 모두 검색은 적중했습니다. 고객의 질문에 빠짐없이 답할 수 있는 쪽은 두 번째입니다. [실제 출력 다섯 칸 읽기](lessons/17-recall.md#rag-results) · [마지막 실험에서 기능별 차이 보기](lessons/60-finale.md#rag-results)

</details>

[AI 에이전트 과정](../README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
