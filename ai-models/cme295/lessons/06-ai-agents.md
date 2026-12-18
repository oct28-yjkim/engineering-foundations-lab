# 06. AI 에이전트 — 모르는 것은 찾고, 못 하는 것은 도구로

[← 05 LLM 시스템](05-llm-systems.md) · [학습 순서](../learning-path.md) · [다음: 07 LLM 평가 →](07-llm-evaluation.md)

[용어 사전](../glossary.md#06-ai-에이전트) · 원 강의 [Lecture 6 - AI Agents](https://www.youtube.com/watch?v=nU2a2lm6vDE) (101분)

최신 문서를 찾아 코드를 고치고 테스트까지 실행하려면 모델 밖에서 자료를 읽고 프로그램을 돌려야 합니다. 에이전트가 필요한 문서를 검색하고 도구를 호출한 뒤, 실행 결과를 보고 다음 작업을 고르는 과정을 따라갑니다.

이 강의를 마치면:

- RAG의 2단계(후보 검색 ↔ 재순위)와 바이-인코더·크로스-인코더의 차이를 설명합니다.
- 의미 검색·BM25·하이브리드가 각각 무엇을 놓치는지 예로 보입니다.
- 도구 호출 3단계, 도구 선택, 프롬프트 캐시를 위한 배치 순서를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| RAG | 오픈북 시험 | 관련 문서를 찾아 프롬프트에 넣고 답하게 함 |
| 청크 | 책을 문단 단위로 자르기 | 검색을 위해 문서를 나눈 조각입니다. 경계에서 문맥이 끊기지 않도록 이웃한 조각을 일부 겹치게 만들기도 합니다. |
| 바이-인코더 | 따로 요약해 비교 | 쿼리와 청크를 각각 임베딩. 청크는 미리 계산해 벡터 DB |
| 크로스-인코더 | 나란히 놓고 정독 | 쿼리+청크를 한 시퀀스로 넣어 관련도 점수 |
| BM25 | 단어 일치 점수 | 쿼리 단어가 문서에 얼마나(드물게, 자주) 나오나 |
| NDCG@k | 정답이 위에 있을수록 높은 점수 | 상위 k개 순위 품질, 0~1 |
| 도구 호출 | 비서에게 전화 걸기 | LLM은 어떤 함수·인자를 부를지 예측, 실행은 시스템이 |
| MCP | 도구용 USB 규격 | 도구를 한 번 구현해 여러 LLM 앱에 연결 |
| 하네스 | 엔진 외 차의 나머지 | 도구·순서·압축·메모리·프롬프트 |
| ReAct | 관찰→계획→행동 반복 | 만족할 때까지 도구를 부르며 루프 |

## 2. 구조: RAG 2단계와 에이전트 루프

**그림 6-1. 논리 구조: RAG 2단계**

```mermaid
flowchart LR
    Q["질문"] --> C1["① 후보 검색(재현율)<br/>바이-인코더 + BM25 하이브리드<br/>수백만 → ~100"]
    C1 --> C2["② 재순위(정밀도)<br/>크로스-인코더<br/>~100 → top-k"]
    C2 --> P["프롬프트 보강"] --> L["LLM 답변"]
```

**그림 6-2. 논리 구조: 에이전트 루프**

```mermaid
flowchart LR
    I["입력"] --> O["관찰"] --> PL["계획"] --> A["행동(도구 호출)"] --> O
    O -- "만족" --> OUT["출력"]
```

**그림 6-3. 물리 구조: RAG 서비스 배치 예**

```mermaid
flowchart TB
    USER["사용자"]
    subgraph APPS["앱 서버"]
        ORCH["오케스트레이터<br/>에이전트 루프"]
    end
    subgraph SEARCH["검색 계층"]
        VDB[("벡터 DB<br/>임베딩 인덱스")]
        BM25[("키워드 인덱스<br/>BM25")]
        RR["크로스-인코더 재순위<br/>GPU 서버"]
    end
    LLM["LLM API<br/>또는 GPU 서빙 서버"]
    TOOLS["외부 도구 API"]
    USER -->|"질문"| ORCH
    ORCH -->|"후보 검색"| VDB
    ORCH -->|"후보 검색"| BM25
    ORCH -->|"~100개 재순위"| RR
    ORCH -->|"보강 프롬프트"| LLM
    ORCH -->|"도구 호출"| TOOLS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ORCH,RR,LLM proc
    class VDB,BM25 store
    class USER,TOOLS ext
```

## 3. 동작 흐름: "근처 곰 인형 찾아줘"

**그림 6-4. 동작 흐름: "근처 곰 인형 찾아줘"**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant L as LLM
    participant S as 실행 환경
    U->>L: 근처 곰 인형 찾아줘 (+ 선택된 도구 설명)
    L-->>S: my_position() 호출 예측
    S-->>L: {"lat":..., "lon":...}
    L-->>S: find_teddy_bear(location=...) 호출 예측
    S-->>L: {"name":"Teddy","distance_m":120,"mood":"happy"}
    L-->>U: 120m 거리에 Teddy가 있어요
```

LLM에게 보이는 것은 함수 이름·설명·입출력 스키마뿐이고 내부 코드는 보이지 않습니다. 그래서 **이름과 설명, 해석 가능한 출력(enum, 구조화 클래스)**이 도구 품쿼리 대부분입니다.

## 4. 기능 한눈에

### RAG 설계 선택

| 선택 | 강의 권장·이유 |
| --- | --- |
| 임베딩 크기 | 수천. 미묘한 문서일수록 크게 |
| 청크·겹침 | 수백 토큰, 약 10%(문장이 잘려 의미를 잃지 않게) |
| 검색 방식 | 의미 + BM25 하이브리드(순위 결합)가 대체로 최선 |
| 질문-문서 형태 차이 | HyDE(가짜 답 문서로 검색), 질문 재작성·분해 |
| 청크가 홀로 의미 없음 | 청크 맥락화: 전체 문서를 앞에 두고 LLM이 맥락 문장 추가(앞부분 고정 → 캐시로 비용 ~1/10) |
| 코드 검색 | 의미 검색보다 정확 일치 → grep. 코딩 에이전트는 전통 RAG 거의 안 씀 |
| 평가 | NDCG@k, Reciprocal Rank, Recall@k, Precision@k |

### 도구와 하네스

| 주제 | 핵심 |
| --- | --- |
| 도구 종류 | 웹 검색, 날씨·주식, 코드 베이스, 계산기(산수는 도구로), 코드 실행, 이메일 같은 행동 |
| 학습 | 예전엔 도구별 SFT, 지금은 일반 코딩·도구 능력 + 설명 프롬프트 |
| 설명 다듬기 | 쿼리+기대 답 세트로 다른 LLM이 설명을 반복 수정 |
| 도구 선택 | 도구가 많으면 범위 충돌·컨텍스트 rot → 가벼운 라우터가 대화 이력·메모리·사용자 프로필·활성화 설정으로 부분집합 선택 |
| MCP | 서버(도구 구현) ↔ 클라이언트(앱). tools / prompts / resources |
| 프롬프트 캐시 | **고정(도구 정의) → 가변(사용자 맥락: 시각·위치, 사용자 프롬프트)** 순서여야 캐시 적중. TTL 5분·1시간 |
| 압축 | 다 쓴 도구 출력 삭제, 슬라이딩 윈도, 항목별 요약(가장 흔함) |
| 메모리 | 단기 = 컨텍스트, 장기 = 과거 대화 RAG 또는 메모리 도구 |
| 코딩 에이전트 | 자동 승인(가벼운 모델이 안전성 판단), grep, AGENTS.md(규칙), 스킬(레시피 폴더), 서브에이전트·스웜(비용·위험) |

## 5. LAB (복사해 실행)

코딩 에이전트가 직접 파일을 수정하는 과정을 보려면 [무료 배송 버그 고치기](../../../ai-agents/llm-agent-engineering/lessons/01-first-fix.md)에서 시작하세요. [로컬 LLM 연결 실습](../../../ai-agents/llm-agent-engineering/lessons/07-local-llm.md)에서는 같은 도구를 실제 모델에 제공합니다.

```bash
source ai-models/cme295/labs/env.sh
```

### LAB 6-1. 의미 검색 vs BM25 vs 하이브리드

```bash
cme rag --query "Where is Cuddly?"
```

예상 출력:

<!-- lab: expect -->
```text
  의미만    top-2=[0, 1]  Recall@2=0.0  NDCG@2=0.000
  BM25만  top-2=[2, 3]  Recall@2=1.0  NDCG@2=0.631
  하이브리드  top-2=[0, 2]  Recall@2=0.0  NDCG@2=0.000
```

- 의미 검색(작은 동의어 사전으로 흉내)은 강의 예처럼 "Huggy"(cuddly와 비슷한 뜻)를 1위로 가져옵니다.
- BM25는 단어 Cuddly가 있는 두 문서를 가져와 정답(3번)을 포함합니다.
- 문서 4개짜리 장난감에서는 순위 결합(RRF)이 동점을 만들어 오히려 정답을 놓칩니다. 그래서 실제로는 **후보를 넉넉히(약 100개) 뽑고 ② 크로스-인코더 재순위**로 "cuddly mood"와 "Cuddly spends … books" 중 위치 정보가 있는 쪽을 고릅니다.
- 다른 질문으로: `cme rag --query "Who likes books?"`

### LAB 6-2. 도구 정의 직접 써 보기 (설계 연습)

아래를 파일로 저장하고 "LLM이 이것만 보고 올바로 부를 수 있나"를 점검합니다.

```bash
mkdir -p /tmp/cme295 && cat > /tmp/cme295/find_teddy_bear.json <<'JSON'
{
  "name": "find_teddy_bear",
  "description": "사용자 위치 근처의 곰 인형(teddy bear, bear)을 찾는다. 위치는 my_position 결과를 그대로 넣는다.",
  "input_schema": {
    "type": "object",
    "properties": {
      "location": {"type": "object", "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}}, "required": ["lat", "lon"]},
      "max_distance_m": {"type": "integer", "default": 1000}
    },
    "required": ["location"]
  }
}
JSON
python3 -c "import json;d=json.load(open('/tmp/cme295/find_teddy_bear.json'));print(d['name'], sorted(d['input_schema']['properties']))"
```

점검 질문: 설명에 사용자들이 실제로 쓰는 단어(bear)가 있나? 인자를 어디서 얻는지 적혀 있나? 출력은 name·distance처럼 자기 설명적인가? (07강의 실패 진단표와 연결)

## 6. 제약사항

| 대상 | 제약 |
| --- | --- |
| 전부 프롬프트에 넣기 | 컨텍스트 한계, 길수록 성능 저하, 토큰 비용 |
| 의미 검색 | 이름·키워드 정확 일치에 약함 |
| BM25 | 다른 표현(동의어)을 못 찾음 |
| 크로스-인코더 | 미리 계산 불가 → 후보 수가 작을 때만 |
| 도구 많이 붙이기 | 범위 충돌, 컨텍스트 rot, 비용 |
| 컴퓨터 사용 | 스크린샷 기반이라 아직 매우 비효율 |
| 서브에이전트 | 각자 컨텍스트가 필요해 비용 큼 |

## 7. 문제 해결

| 증상 | 원인·처방 |
| --- | --- |
| 검색이 엉뚱한 문서를 가져옴 | 의미만 썼다면 BM25 결합, 재순위 추가 |
| 청크만 보면 무슨 말인지 모름 | 청크 맥락화, 겹침 확대 |
| 도구 설명이 길어 비용 증가 | 도구 정의를 프롬프트 맨 앞(고정 부분)에 두고 캐시 |
| 프롬프트 캐시가 안 맞음 | 시각·위치 같은 가변 값이 고정 부분보다 앞에 있음 |
| 질문이 모호해 잘못된 도구 | 도구 선택(라우터)에 대화 이력·프로필 반영 |

## 8. 확인 문제

1. 후보 검색은 재현율, 재순위는 정밀도를 노리는 이유는?
2. 벡터 DB는 RAG 2단계 중 어디에만 쓰이나요? 이유는?
3. `cme rag`에서 의미 검색이 "Where is Paris located?"를 높게 치는 이유는?
4. 프롬프트를 [사용자 맥락 → 도구 정의 → 사용자 프롬프트] 순서로 두면 무엇이 문제인가요?
5. 코딩 에이전트가 RAG 대신 grep을 쓰는 이유는?

<details><summary>정답 보기</summary>

1. 1단계에서 놓치면 2단계가 되살릴 수 없으니 넓게, 2단계는 적은 후보를 비싸게 정밀 비교.
2. 1단계. 청크 임베딩을 미리 계산해 둘 수 있기 때문(크로스-인코더 점수는 쿼리마다 계산).
3. where~located를 같은 의미로 보는 탓(질문 형태가 비슷함).
4. 매번 바뀌는 사용자 맥락이 앞에 있어 고정된 도구 정의가 캐시되지 않음.
5. 코드에서는 함수·변수 이름의 정확 일치가 중요하고 grep이 빠름.

</details>
