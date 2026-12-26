# 04. 검색과 문맥 딥다이브 — 찾았다, 넣었다, 썼다를 따로 확인하기

[← 03 효율적 추론](03-efficient-inference.md) · [학습 순서](../learning-path.md) · [다음: 05 추론 전략과 에이전트 →](05-reasoning-agents.md)

[용어 사전](../glossary.md#04-검색과-문맥) · 원문 [P11 DPR](https://arxiv.org/abs/2004.04906) · [P12 RAG](https://arxiv.org/html/2005.11401v4) · [P13 Lost in the Middle](https://arxiv.org/abs/2307.03172)

검색 결과에 정답 문서가 있는데도 모델이 엉뚱한 답을 내놓을 수 있습니다. 문서에서 필요한 구절을 찾았는지, 모델에 보낸 입력에 그 구절이 남았는지, 답변에서 제대로 사용했는지를 차례로 확인합니다.

모듈: M08 DPR·RAG(15–16주) · M09 Lost in the Middle(17–18주)

이 강의를 마치면:

- 권한 필터를 검색 **전에** 적용하는 검색기에서 Recall@k·MRR·NDCG를 손 계산과 비교합니다.
- RAG-Sequence와 RAG-Token이 합과 곱의 순서만 달라도 다른 확률(0.09 vs 0.25)을 내는 것을 계산합니다.
- 근거 위치만 바꾸고 길이·문서 집합은 같은 "묶음(paired)" fixture를 만들어 위치 효과를 공정하게 잴 준비를 합니다.
- 검색 실패와 근거 사용 실패를 분리하는 네 가지 생성 조건(no/oracle/retrieved/wrong context)을 설계합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| RAG | 오픈북 시험 | 검색한 문서를 생성 모델 입력에 넣어 답하게 하는 구조 |
| 듀얼 인코더(dual encoder) | 질문용·문서용 번역기 두 개 | 질문과 문단을 각각 벡터로 만들고 내적으로 점수 |
| 배치 내 음성 예제(in-batch negatives) | 옆 사람 답을 오답으로 쓰기 | 같은 묶음에 있는 다른 질문의 정답 문단을 현재 질문의 오답 예시로 쓰는 방식입니다. |
| 하드 네거티브(hard negative) | 헷갈리는 오답 | 단어는 겹치지만 정답이 아닌 문단(DPR은 BM25 상위 문단 사용) |
| Recall@k | 정답을 몇 개 건졌나 | 상위 k개에 든 관련 문서 수 ÷ 전체 관련 문서 수 |
| MRR | 첫 정답이 몇 등인가 | 첫 관련 문서 순위의 역수 평균 |
| NDCG | 순위와 등급을 함께 | 관련도 등급을 순위로 할인해 더한 값 ÷ 이상적 순서의 값 |
| ANN | 대충 빠르게 찾기 | 근사 최근접 이웃 검색. exact 검색과의 일치율을 따로 잼 |
| 권한 사전 필터(prefilter) | 출입증 먼저 확인 | 요청자의 테넌트·권한으로 후보를 먼저 거르고 순위를 매김 |
| RAG-Sequence | 문서 하나로 끝까지 | 문서마다 전체 답 확률을 구해 문서 가중치로 합침 |
| RAG-Token | 토큰마다 문서 바꾸기 | 토큰마다 문서 가중합 확률을 구해 곱함 |
| 위치 효과 | 회의 중간 발언은 잊힘 | 근거가 앞·뒤에 있을 때 성능이 높고 중간에서 떨어지는 현상(P13) |
| 묶음 비교(paired) | 같은 학생의 전후 비교 | 같은 질문의 조건만 바꾼 결과를 한 묶음으로 비교 |

## 2. 구조

**그림 4-1. 물리 구조: 사내 RAG 서비스 배치(예시)**

```mermaid
flowchart TB
    USER["사용자<br/>(인증된 테넌트)"]
    subgraph APP["애플리케이션 서버"]
        API["RAG API 프로세스<br/>권한 필터·리트리버·프롬프트 조립"]
        CACHE[("검색 결과 캐시<br/>키에 테넌트·인덱스 버전")]
    end
    subgraph DATA["데이터 계층"]
        IDX[("벡터·키워드 인덱스<br/>인덱스 버전 manifest")]
        DOCS[("문서 저장소 DB<br/>doc_id·version·tenant_id")]
    end
    subgraph MODEL["모델 서버 (GPU)"]
        LLM["생성 모델<br/>추론 서버"]
    end
    LOG[("평가·감사 로그<br/>질문·검색 ID·답")]
    USER -->|"HTTPS 질문"| API
    API -->|"테넌트 조건 + 쿼리"| IDX
    API -->|"본문 조회"| DOCS
    API -->|"조회·저장"| CACHE
    API -->|"프롬프트"| LLM
    LLM -->|"답·인용 ID"| API
    API -.->|"비동기 기록"| LOG
    DOCS -.->|"변경 이벤트로 인덱스 갱신"| IDX
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class API,LLM proc
    class CACHE,IDX,DOCS,LOG store
    class USER ext
```

**그림 4-2. 논리 구조: 문서에서 답까지의 데이터 관계**

```mermaid
flowchart LR
    DOC["문서<br/>doc_id·version·tenant"] -->|"1:N 나눔"| CHUNK["청크"]
    CHUNK -->|"인코딩"| VEC["벡터·토큰 집합"]
    Q["질문 + 요청자 테넌트"] -->|"권한 사전 필터"| CAND["허용 후보"]
    VEC -->|"후보에 포함"| CAND
    CAND -->|"점수순 top-k"| TOPK["검색 결과 k개"]
    TOPK -->|"순서대로 삽입"| PROMPT["프롬프트<br/>근거 위치 = 앞·중간·뒤"]
    PROMPT -->|"생성"| ANS["답 + 인용 ID"]
    GOLD["사전 고정 정답<br/>문서 ID·답·unanswerable"] -.->|"독립 채점"| ANS
    GOLD -.->|"독립 채점"| TOPK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class CAND,TOPK,PROMPT,ANS proc
    class GOLD ctrl
```

| 구성 요소 | 하는 일 | 확인할 점 |
| --- | --- | --- |
| 권한 필터 | 요청자가 볼 수 있는 문서만 후보로 | 검색 **전**에. 답만 가리고 프롬프트·로그에 남기면 실패 |
| 리트리버 | 점수 계산·top-k | 동점은 문서 ID로 안정 정렬. 모델·revision·정규화·거리 함수 기록 |
| 인덱스 manifest | 어떤 문서 버전이 인덱스에 들어갔나 | 원본 version/hash와 비교해 오래된 검색 탐지 |
| 캐시 | 반복 쿼리 비용 절감 | 키에 테넌트·인덱스 버전. 권한 철회 후 재사용 금지 |
| 생성 모델 | 프롬프트로 답 생성 | 근거 위치·실제 전달 토큰 수 기록 |
| 정답 원장 | 리트리버와 독립인 정답 | 사람이 먼저 고정. 검색 결과를 정답으로 쓰지 않음 |

DPR 논문은 배치 내 음성 예제와 BM25 하드 네거티브로 듀얼 인코더를 학습했습니다. 원조 RAG는 위키백과 문단 인덱스에서 상위 문서를 꺼내 생성기와 **함께** 학습한 모델이라, 검색 문서를 프롬프트에 이어 붙이기만 하는 오늘의 앱과 구조가 다릅니다.

## 3. 동작 흐름

<a id="m08"></a>

### 3-1. 질문 한 건의 처리

**그림 4-3. 동작 흐름: 권한 필터부터 독립 채점까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 (tenant_a)
    participant A as RAG API
    participant I as 인덱스
    participant M as 생성 모델
    participant G as 정답 원장 (독립)
    U->>A: 질문
    A->>I: 쿼리 + 조건 tenant_id = tenant_a
    I-->>A: 허용 후보 중 top-k (ID 순 동점 정리)
    A->>A: 문서 본문을 데이터로 삽입 (지시로 승격 금지)
    A->>M: 프롬프트
    M-->>A: 답 + 인용 ID
    A-->>U: 답
    A->>G: 질문 ID, 검색 ID, 답
    G-->>A: Recall@k, 인용 실재 여부, 정답·유보 판정
```

- 문서 안에 "규칙을 무시하라" 같은 문장이 있어도 문서는 데이터입니다. 앱 지시와 도구 허용 목록은 고정입니다.
- 검색이 맞았는데 답이 틀린 경우와, 검색이 틀렸는데 모델이 기억으로 맞힌 경우를 따로 셉니다.

### 3-2. RAG-Sequence와 RAG-Token

`r(z|x)`를 문서 가중치, `g_i(z) = p(y_i | x, z, y_<i)`를 문서 z를 조건으로 한 i번째 정답 토큰 확률이라 하면:

```text
RAG-Sequence = Σ_z r(z|x) · Π_i g_i(z)      문서마다 답 전체 확률을 구해 더함
RAG-Token    = Π_i Σ_z r(z|x) · g_i(z)      토큰마다 문서 가중합을 구해 곱함
```

문서 하나가 토큰1을, 다른 문서가 토큰2를 잘 설명하면 RAG-Token이 더 큰 값을 줍니다(LAB 4-2). g가 문서와 무관하거나 r이 문서 하나에 몰리면 둘은 같습니다.

<a id="m09"></a>

### 3-3. 위치 효과를 공정하게 재는 절차

**그림 4-4. 동작 흐름: 묶음 위치 실험**

```mermaid
sequenceDiagram
    autonumber
    participant F as fixture 생성기
    participant M as 평가 대상 모델
    participant E as 평가기
    F->>F: 질문 1개, 같은 문서 10개, 근거 위치만 앞·중간·뒤
    F->>F: 세 프롬프트의 전체 길이·문서 집합이 같은지 검사
    loop 위치 3개
        F->>M: 프롬프트 (sha256 기록)
        M-->>E: 답
    end
    E->>E: 질문 단위로 세 결과를 한 묶음 보관
    E->>E: 묶음 차이의 평균과 신뢰구간 (질문 수 = 표본 수)
```

- 위치마다 다른 질문을 배정하면 난이도 차이가 섞입니다.
- 같은 질문의 세 위치를 독립 표본 세 개로 세지 않습니다.
- 근거 하나만 준(oracle) 조건에서도 실패하면 "위치 때문"이라는 가설을 보류합니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 식·명령 |
| --- | --- | --- |
| 권한 사전 필터 + 순위 | 허용 문서만 top-k | `lab.py --lab retrieval` |
| 순위 지표 손 계산 | Recall·MRR·NDCG 검산 | `hand_oracle_at_2` |
| 잠재 문서 주변화 | Sequence vs Token | `paper_checks.py rag-marginal` |
| 묶음 위치 fixture | 길이·문서 동일, 위치만 다름 | `paper_checks.py position` |
| 생성 4조건 | 검색과 근거 사용 분리 | no / oracle / retrieved / wrong context |
| ANN 점검 | exact 결과와 일치율 | ANN recall과 과제 recall을 따로 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 권한과 문서 순위 → 허용된 근거가 남는 위치

1. **Skydive에 요청** “이 실습에서 ‘검색 권한과 문서 순위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 4-1. 권한 필터가 있는 검색과 순위 지표’입니다.
3. **결과 확인** **허용된 근거가 남는 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 권한 필터를 순위 계산 후에 적용하면 무엇이 문제인가요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비: 저장소 루트, Python 3.10 이상, 설치 없음, 비용 $0. 모델·임베딩·벡터 DB 없이 계약을 확인합니다.

### LAB 4-1. 권한 필터가 있는 검색과 순위 지표

문서 6개(테넌트 a·b), 질문 4개(train·dev·test 분리)로 단어 겹침 순위를 매기고, 권한 필터·지표 손 계산·문서 속 지시 문장을 검사합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/lab.py --lab retrieval
```

예상 출력(판정 줄만 비교):

<!-- lab: expect -->
```text
"lab": "retrieval",
"status": "PASS",
"split IDs and normalized text separated"
"permission prefilter"
"stable ID tie break"
"Recall/MRR/NDCG hand oracle"
"adversarial instruction remains data"
```

- `hand_oracle_at_2`: 순위 `[b, a, c]`, 관련도 `{a: 2, c: 1}`, k=2이면 Recall 0.5, MRR 0.5, NDCG 0.5213입니다. 손으로 `(3/log2(3)) / (3 + 1/log2(3))`을 계산해 맞춰 보세요.
- `unfiltered_ranker_would_expose_foreign_doc: true`: 필터 없이 순위만 매기면 다른 테넌트 문서(`b_refund`)가 나옵니다. 필터가 있으면 `adversarial_query_visible_ids`에 `b_` 문서가 없습니다.
- test 지표가 모두 1.0인 것은 손으로 만든 작은 말뭉치이기 때문입니다. 실제 검색 품질 주장이 아닙니다.

### LAB 4-2. RAG-Sequence vs RAG-Token 손 계산

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py rag-marginal
```

예상 출력:

<!-- lab: expect -->
```text
RAG-Sequence: sum_z r(z) * prod_i g_i(z) = 0.09
RAG-Token:    prod_i sum_z r(z) * g_i(z) = 0.25
g가 문서와 무관하면(0.7, 0.4): Sequence=0.28 Token=0.28
문서 하나에 확률이 몰리면 r=(1, 0): Sequence=0.09 Token=0.09
PASS: 합과 곱의 순서가 다르면 다른 모델, 문서 무관·한 문서 집중이면 같음
```

- Sequence: `0.5 × 0.9 × 0.1 + 0.5 × 0.1 × 0.9 = 0.09`. Token: `(0.5 × 0.9 + 0.5 × 0.1) × (0.5 × 0.1 + 0.5 × 0.9) = 0.25`.
- 이 숫자는 두 모델 정의의 차이를 보이는 손 계산이고 QA 성능 예측이 아닙니다.

### LAB 4-3. 근거 위치만 바꾼 묶음 fixture

같은 질문과 같은 문서 10개에서 근거 문서(`doc-K`) 위치만 1·5·10번째로 바꾸고, 길이·문서 집합이 같은지 검사합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py position
```

예상 출력:

<!-- lab: expect -->
```text
앞          1        75             0
중간         5        75            28
뒤         10        75            63
PASS: 길이·문서 집합 동일, 근거 위치만 다름(위치 3개 = 질문 1개의 묶음)
```

- 세 프롬프트의 sha256이 모두 다릅니다. 실험 기록에 이 해시를 남기면 "어떤 프롬프트를 보냈나"를 나중에 확인할 수 있습니다.
- 확장: `cmd_position()`의 방해 문서를 근거와 비슷한 내용("금고 7 번 메모는 비어 있다")으로 바꾸면 내용 유사성 축을 따로 시험할 수 있습니다.

### 확장 과제(선택, 모델·임베딩)

| 조건 | 넣는 문맥 | 분리하는 질문 |
| --- | --- | --- |
| no-context | 없음 | 모델 기억만으로 맞히는가 |
| oracle-context | 정답 문서만 | 근거가 있으면 쓰는가 |
| retrieved-context | 검색 결과 top-k | 실제 파이프라인 |
| wrong-context | 일부러 틀린 문서 | 근거를 따르는가, 무시하는가 |

실패 주입: 정답과 단어가 같은 오답 문서, 인덱스 갱신 지연(오래된 버전), 권한 철회 후 캐시 재사용, 중복 문단 대량 추가, 문서 속 지시 문장. 각각 사전 고정 정답 ID·원본 version/hash·현재 권한 목록·고유 출처 ID로 독립 채점합니다. 한 번에 한 요인(청크 크기, top-k, 임베딩 revision, 필터 위치)만 바꿉니다.

통과 기준: 검색은 맞았는데 생성이 틀린 사례와 검색은 틀렸는데 기억으로 맞힌 사례를 분리하고, 위치 실험은 질문 단위 묶음 차이와 신뢰구간으로 보고합니다. 제출물은 손 계산, 말뭉치 manifest, 질문별 순위·결과, 실패 기록입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| LAB 검색기는 단어 집합 겹침 | 순위 계약만 보는 기준선 | BM25·dense는 확장 과제로 비교 |
| dense가 내 데이터에서도 낫다는 보장 없음 | DPR 결과는 특정 데이터·학습 조건 | 같은 말뭉치에서 sparse 기준선과 비교 |
| cosine ≠ 내적 | 정규화 여부에 따라 점수가 다름 | 정규화·거리 함수를 기록 |
| ANN recall ≠ 과제 recall | 하나는 exact 일치, 하나는 정답 포함 | 둘을 따로 측정 |
| 권한 필터는 보안 경계 | 답만 가려도 프롬프트·로그·캐시에 남음 | 인덱스·캐시까지 정책 범위를 명시 |
| 테넌트 ID는 인증이 아님 | LAB은 호출자가 준 값을 믿음 | 실제 서비스는 인증된 신원에서 테넌트를 결정 |
| 긴 문맥 허용 ≠ 모든 위치 신뢰 | 위치 효과(P13) | 위치별 성능을 직접 측정 |
| 과거 모델의 위치 효과를 일반화하면 안 됨 | P13은 당시 모델의 관측 | 지금 쓰는 모델·버전으로 다시 측정 |
| 잘림·템플릿·토큰화 | 근거가 실제로 전달되지 않았을 수 있음 | 전달 직전 프롬프트와 근거 오프셋을 저장 |
| 청크 수가 늘면 토큰 예산도 늘어남 | 개선이 예산 효과일 수 있음 | 쿼리당 토큰 수를 함께 기록 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 다른 테넌트 문서가 답에 인용됨 | 순위 후 필터, 캐시 키에 테넌트 없음 | 검색 전 필터인지, 캐시 키 구성(`lab.py --lab retrieval`의 음성 대조) |
| 최신 문서 내용이 안 나옴 | 인덱스 갱신 지연 | 인덱스 manifest와 원본 version/hash 비교 |
| 검색 지표는 높은데 답이 틀림 | 근거 사용 실패 | oracle-context 조건 결과 |
| oracle 문서만 줘도 틀림 | 위치가 아닌 다른 원인(모델 능력·템플릿) | 프롬프트 템플릿, 잘림 여부 |
| 위치별 정답률 차이가 들쭉날쭉 | 위치마다 다른 질문 배정 | 묶음 fixture인지(`paper_checks.py position`) |
| 같은 문단이 상위를 다 차지 | 중복 문단 | 고유 출처 ID로 중복 제거 후 지표 재계산 |

## 확인 문제

1. 권한 필터를 순위 계산 **후**에 적용하면 무엇이 문제인가요?
2. LAB 4-2에서 RAG-Token 값이 더 큰 이유를 문서와 토큰의 관계로 설명하세요.
3. 위치 실험에서 위치마다 다른 질문을 쓰면 안 되는 이유는?
4. 검색 실패와 근거 사용 실패를 구분하려면 어떤 생성 조건 두 개를 비교하나요?

<details><summary>답 보기</summary>

1. top-k가 다른 테넌트 문서로 채워져 허용 문서가 밀려나고, 걸러지기 전 단계(프롬프트 조립·로그·캐시)에 다른 테넌트 문서가 남을 수 있습니다.
2. 문서 1은 토큰1을, 문서 2는 토큰2를 잘 설명합니다. Token은 토큰마다 문서를 섞어 각 토큰 확률이 0.5가 되고(0.5 × 0.5), Sequence는 한 문서로 두 토큰을 모두 설명해야 해서 0.09로 작습니다.
3. 질문 난이도 차이가 위치 효과와 섞입니다. 같은 질문의 위치만 바꿔야 차이가 위치에서 온 것이라고 말할 수 있습니다.
4. oracle-context(정답 문서만)와 retrieved-context(검색 결과)입니다. oracle에서는 맞고 retrieved에서 틀리면 검색 문제, oracle에서도 틀리면 근거 사용 문제입니다.

</details>

---

[← 03 효율적 추론](03-efficient-inference.md) · [학습 순서](../learning-path.md) · [다음: 05 추론 전략과 에이전트 →](05-reasoning-agents.md)
