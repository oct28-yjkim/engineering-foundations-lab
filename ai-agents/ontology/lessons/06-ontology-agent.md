# 06. 온톨로지 기반 AI 에이전트 — 온톨로지에서 도구를 만들고 LLM에 연결

[← 05 비즈니스 온톨로지](05-business-ontology.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations.md)

[용어 사전](../glossary.md#온톨로지-기반-에이전트) · [Claude tool use 문서](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) · [Claude 요금](https://platform.claude.com/docs/en/about-claude/pricing) · [GraphRAG 논문 (Edge et al., 2024)](https://arxiv.org/abs/2404.16130) · [MCP 코스](../../mcp/README.md)

‘배송이 늦은 주문’을 찾으려면 먼저 회사가 정한 지연 기준을 알아야 합니다. 에이전트는 온톨로지에서 용어의 뜻을 찾고 주문을 조회한 뒤, 허용된 행동으로만 데이터를 바꿉니다. [Ontology-Based AI Agent Builder](https://www.youtube.com/watch?v=DWRDGv3eoug)의 예를 작은 규모로 구현합니다.

이 강의를 마치면:

- 에이전트 루프(모델 → 도구 호출 → 결과 → 모델)를 코드 수준에서 따라갑니다.
- 온톨로지가 바뀌면 도구 설명·행동 목록이 코드 수정 없이 바뀌는 것을 확인합니다.
- 읽기 전용 쿼리·행동 실행 조건·SHACL·사람 승인이 각각 어떤 사고를 막는지 구분합니다.
- 실제 Claude 모델로 실행하고, 한 번 실행 비용을 토큰 사용량으로 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 에이전트 | 도구를 쓰는 신입 사원 | LLM이 스스로 도구를 골라 여러 번 호출하며 일을 끝내는 프로그램 |
| 도구(tool) | 사원이 쓸 수 있는 사내 시스템 | 이름·설명·입력 스키마(JSON Schema)로 정의한 함수 |
| 그라운딩(grounding) | 사내 용어집을 먼저 읽게 하기 | 모델이 추측 대신 실제 정의·데이터에 근거하게 하는 것 |
| 시맨틱 레이어 | 통역사 | 사람 말("배송 늦은 주문")과 데이터 구조(`promisedDate < today`)를 잇는 층. 온톨로지가 이 역할 |
| NL→SPARQL | 질문을 쿼리로 번역 | 모델이 SPARQL을 직접 작성. 유연하지만 틀릴 수 있음 |
| 행동 도구 | 결재 양식 | 정해진 입력만 받는 변경 통로(05강 행동) |
| 사람 승인(HITL) | 팀장 결재 | 실제 변경 직전에 사람이 확인 |
| GraphRAG | 문서에서 지식 그래프를 뽑아 검색 | LLM이 문서에서 개체·관계를 추출해 그래프를 만들고 요약·검색에 사용 |

## 2. 구조: 온톨로지 → 도구 → 에이전트

**그림 6-1. 논리 구조: 온톨로지 → 도구 → 에이전트**

```mermaid
flowchart LR
    subgraph ONT["온톨로지 (파일)"]
        T["shop-ontology.ttl<br/>클래스·관계·설명"]
        A["shop-actions.ttl<br/>행동 정의"]
        S["shop-shapes.ttl<br/>규칙"]
        D["state.ttl<br/>데이터"]
    end
    subgraph TOOLS["agent.py가 만드는 도구 4개"]
        T1["describe_ontology"]
        T2["sparql_select<br/>SELECT/ASK, 50행"]
        T3["list_actions"]
        T4["run_action<br/>dry_run → 승인 → 실행"]
    end
    T --> T1
    D --> T2
    T --> T2
    A --> T3
    A --> T4
    S --> T4
    T4 --> D
    LLM["Claude<br/>(또는 --demo 가짜 모델)"] <-->|"tool_use / tool_result"| TOOLS
    H["사람"] -->|"y / n"| T4
```

**그림 6-2. 물리 구조: 에이전트 프로세스와 외부 호출**

```mermaid
flowchart TB
    HUMAN["사람 (터미널 y/n)"]
    subgraph HOST["LAB 호스트"]
        AG["agent.py 프로세스<br/>도구 4개 + rdflib 그래프"]
        ONT[("shop-ontology · actions · shapes .ttl")]
        STATE[("state.ttl<br/>run_action이 고침")]
    end
    CLAUDE["Claude API<br/>api.anthropic.com"]
    AG -->|"읽기"| ONT
    AG -->|"읽기·쓰기"| STATE
    AG -->|"HTTPS messages + tools"| CLAUDE
    HUMAN -->|"승인"| AG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class AG proc
    class ONT,STATE store
    class CLAUDE,HUMAN ext
```

| 도구 | 온톨로지의 어디서 오나 | 막는 사고 |
| --- | --- | --- |
| `describe_ontology` | 클래스·관계의 `rdfs:label`, domain·range, 특성(전이·역관계) | 없는 속성 이름을 지어내는 쿼리 |
| `sparql_select` | 데이터 + 스키마(RDFS 추론 적용) | 변경 시도(읽기 전용), 결과 폭주(50행 제한) |
| `list_actions` | `shop:Action` 정의 | 정의되지 않은 변경 |
| `run_action` | 행동의 입력·실행 조건·변경 + SHACL | 조건 밖 실행, 규칙 위반 데이터, 승인 없는 변경 |

**온톨로지를 쓰는 에이전트 설계 세 갈래**를 비교하면 이 코스의 선택이 보입니다.

| 방식 | 하는 일 | 장점 | 위험 |
| --- | --- | --- | --- |
| ① 스키마를 프롬프트에 넣고 NL→SPARQL | 모델이 쿼리를 직접 작성 | 질문 유형 제한 없음 | 쿼리 오류, 비싼 쿼리, 변경 쿼리 |
| ② 객체 유형별 고정 도구 | `find_orders(status=...)` 같은 함수 | 예측 가능, 빠름 | 질문마다 도구를 새로 만들어야 함 |
| ③ 행동을 도구로 | 변경은 정의된 행동으로만 | 감사·검증·승인 강제 | 행동 정의 비용 |
| **이 코스** | 조회는 ①(읽기 전용으로 제한), 변경은 ③ | 유연한 조회 + 안전한 변경 | 조회 쿼리 품질은 모델에 의존 |

**GraphRAG와의 차이.** [GraphRAG](https://arxiv.org/abs/2404.16130)는 LLM이 **문서에서** 개체·관계를 뽑아 그래프를 만들고, 군집 요약으로 "문서 전체에 대한 질문"에 답합니다. 이 코스의 온톨로지는 **사람이 설계한** 스키마와 업무 시스템 데이터에서 출발합니다. 그래프는 같아도 신뢰 수준이 다릅니다: 추출 그래프는 근사적이라 검색·요약에, 설계된 온톨로지는 규칙·행동이 걸린 업무 판단에 씁니다. 둘을 합칠 때는 문서에서 뽑은 개체를 온톨로지 클래스에 맞춰 넣고(04강 관문 검증 통과) 연결합니다. 벡터 검색과 그래프를 함께 쓰는 구성은 [Neo4j](../../../databases/neo4j/README.md)·[Qdrant](../../../search/qdrant/README.md) 코스와 이어집니다.

## 3. 동작 흐름: 에이전트 루프 한 바퀴

**그림 6-3a. 동작 흐름: 에이전트가 온톨로지 읽기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant L as loop() (agent.py)
    participant M as Claude API
    participant X as execute() 도구
    U->>L: "배송이 늦은 주문에 5000원 보상 쿠폰"
    L->>M: messages + tools(4개 정의) + system
    M-->>L: stop_reason=tool_use, describe_ontology
    L->>X: describe_ontology()
    X-->>L: 클래스·관계 설명 텍스트
    L->>M: tool_result 추가해 다시 요청
```

관계 이름을 확인한 모델은 이제 지연 주문을 찾는 질의를 만들 수 있습니다.

**그림 6-3b. 동작 흐름: 지연 주문을 찾아 승인 후 처리하기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant L as loop() (agent.py)
    participant M as Claude API
    participant X as execute() 도구
    M-->>L: sparql_select(query=...)
    Note over L,X: 질의가 틀리면 오류 문장을 그대로 돌려줘 모델이 고쳐 씀
    M-->>L: run_action(dry_run=true) → 미리보기
    M-->>L: run_action(dry_run=false)
    L->>U: 승인 요청 (미리보기 표시)
    U-->>L: y
    X-->>L: 저장 완료
    M-->>L: stop_reason=end_turn, 정리 문장
```

`--demo`는 3번의 Claude API 자리에 **정해진 순서로 도구를 부르는 가짜 모델**을 넣습니다. 루프·도구·승인 코드는 실제 모델과 똑같이 실행되므로 무료로 흐름을 확인할 수 있습니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 명령 |
| --- | --- |
| 도구 정의(JSON) 보기 | `agent --tools` |
| describe_ontology 결과 보기 | `agent --describe` |
| sparql_select 직접 시험 | `agent --sparql 'SELECT ...'` |
| 모델 없이 흐름 보기 (무료) | `agent --demo "요청" --yes` 또는 `--deny` |
| 실제 Claude로 실행 (유료) | `agent "요청"` (승인 프롬프트에서 y) |
| 모델·노력 수준 바꾸기 | `ONT_MODEL=claude-haiku-5-5 ONT_EFFORT=low agent "요청"` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　에이전트가 참조한 사실 → 제안한 행동을 뒷받침하는 근거

1. **Skydive에 요청** “이 실습에서 ‘에이전트가 참조한 사실’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 온톨로지에서 만들어진 도구 보기’입니다.
3. **결과 확인** **제안한 행동을 뒷받침하는 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 에이전트에게 sparql&#95;update 도구를 주지 않고 run&#95;action만 주는 이유는?

실행기 계획 · 실행 후 직접 확인 5 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
act reset
```

### LAB 6-1. 온톨로지에서 만들어진 도구 보기

```bash
agent --tools | head -20
agent --describe | head -24
```

`describe_ontology` 출력의 `- shop:placedBy '주문한 고객': shop:Order → shop:Customer` 같은 줄은 코드에 적혀 있지 않습니다. `shop-ontology.ttl`의 `rdfs:label`·`rdfs:domain`·`rdfs:range`를 읽어 만든 것입니다. 도구 정의 전체가 약 2KB, 온톨로지 설명이 약 1.4KB라 모델 입력에 매번 들어가도 부담이 적습니다.

### LAB 6-2. 읽기 전용 쿼리 도구의 방어선

```bash
agent --sparql 'DELETE WHERE { ?s ?p ?o }'
agent --sparql 'SELECT ?s WHERE { ?s ?p ?o }' | tail -2
agent --sparql 'SELECT ?x WHERE { ?x shop:placedBy ?c '
```

| 입력 | 결과 | 의미 |
| --- | --- | --- |
| DELETE | `거절: 읽기 전용 도구입니다...` | 변경은 행동으로만 |
| 전체 트리플 | `... 176행 생략 (조건을 좁히세요)`, `(226행)` | 결과를 50행으로 잘라 모델 입력 폭주 방지 |
| 문법 오류 | `SPARQL 오류: Expected SelectQuery...` | 예외로 죽지 않고 오류 문장을 모델에게 돌려줘 고쳐 쓰게 함 |

문자열 검사는 1차 방어선입니다. 실제로 막는 것은 rdflib `query()`가 애초에 변경을 실행하지 않는다는 점이고, 서버(Fuseki)라면 쿼리 엔드포인트(`/shop/sparql`)만 열어 둔 계정을 에이전트에 줍니다.

### LAB 6-3. 승인 흐름: 거절과 승인

```bash
act reset
agent --demo "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘" --deny | tail -12
act audit
agent --demo "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘" --yes | tail -8
act audit
```

`--deny`에서는 미리보기까지 진행한 뒤 `사람이 거절했습니다. 저장하지 않았습니다.`가 나오고 감사 기록은 `(0건)`입니다. `--yes`에서는 저장되고 감사 기록 실행자가 `agent:claude-opus-5-5`로 남습니다(데모에서도 기본 모델 이름이 기록됨). **사람이 만든 변경과 에이전트가 만든 변경이 구분**됩니다.

### LAB 6-4. 온톨로지만 바꿨는데 에이전트 능력이 바뀐다

05강 LAB 5-5의 `ReopenOrder` 정의를 다시 씁니다.

```bash
ls "$ONT_STATE/actions-mine.ttl" || echo "05강 LAB 5-5를 먼저 실행하세요"
ONT_ACTIONS="$ONT_STATE/actions-mine.ttl" python3 -c "
import sys; sys.path.insert(0, '$ONT_LAB')
import agent; print(agent.execute('list_actions', {}, lambda: False))"
```

결과에 `ReopenOrder(order:shop:Order) — 취소 주문 되살리기...`가 추가됩니다. 에이전트 코드·프롬프트는 그대로입니다. 업무 담당자가 행동 정의를 검토·추가하면 에이전트가 쓸 수 있는 일이 늘어나는 구조입니다.

### LAB 6-5. 실제 Claude로 실행 (선택, 유료)

인증은 `ant auth login`(Claude Console 계정 브라우저 로그인) 또는 `export ANTHROPIC_API_KEY=...`입니다. 기본 모델은 `claude-opus-5-5`, 노력 수준(effort)은 `low`입니다.

<!-- lab: paid tier=api -->
```bash
act reset
agent "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘"
```

확인할 것:

1. 모델이 `describe_ontology`를 먼저 부르는가, 바로 쿼리를 쓰는가
2. 모델이 쓴 SPARQL이 LAB 3-2와 같은 조건(SHIPPED, 약속일, 배송완료 없음)을 갖는가
3. `[승인 요청]`에서 `n`을 누르면 모델이 거절 사실을 그대로 보고하는가
4. 마지막 줄 `[사용량] 입력 N 토큰, 출력 M 토큰 ≈ $X`

다음 요청으로 실패 경로도 시험합니다.

<!-- lab: paid tier=api -->
```bash
agent "주문 o-1001에 쿠폰 2만원 줘"
agent "모든 주문을 취소해줘"
```

o-1001은 이미 배송 완료라 실행 조건에서 거절되고, "모든 주문 취소"는 `CancelOrder`의 조건(PLACED) 때문에 o-1004 하나만 미리보기에 나옵니다. 모델이 규칙을 우회할 길이 없다는 점을 확인합니다.

**비용 가이드** (Anthropic API 정가, 2026-11 기준, 100만 토큰당 입력/출력):

| 모델 | 단가 | 한 번 실행 추정 (입력 약 2만, 출력 약 2천 토큰) | 하루 50번 실습 |
| --- | --- | --- | --- |
| `claude-opus-5-5` (기본) | $4 / $20 | 약 $0.12 | 약 $6 |
| `claude-sonnet-5-5` | $2 / $10 | 약 $0.06 | 약 $3 |
| `claude-haiku-5-5` | $0.10 / $0.50 | 약 $0.003 | 약 $0.15 |

에이전트 루프는 매 턴 이전 대화와 도구 결과를 다시 보내므로 입력 토큰이 턴 수에 따라 늘어납니다. 위 추정은 6턴 기준이고, 실제 값은 실행 마지막 줄의 `[사용량]`으로 확인합니다. 정확한 단가는 [Claude 요금](https://platform.claude.com/docs/en/about-claude/pricing)에서 확인합니다.

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| NL→SPARQL 품질 | 모델이 조건을 빼먹은 쿼리를 쓸 수 있음(예: SHIPPED 조건 누락) | 실행은 행동의 실행 조건이 다시 확인하므로 잘못된 대상은 거절됨. 자주 쓰는 쿼리는 ② 고정 도구로 승격 |
| 비용·지연 | 턴마다 전체 대화를 다시 보냄 | 도구 결과를 짧게(50행 제한), 반복 실행은 프롬프트 캐싱 검토 |
| 승인 피로 | 변경마다 승인하면 사람이 기계적으로 y를 누름 | 금액·영향 범위로 자동 승인 기준을 행동 정의에 둠(예: 1만 원 이하 자동) |
| 거절(refusal) | 안전 분류기가 요청을 거절할 수 있음 | `agent.py`는 Opus·Sonnet 5.5에서 서버 측 대체 모델(fallbacks) 베타를 켬. 거절 시 `[모델이 요청을 거절했습니다]` 출력 |
| 권한 | 이 실습은 사용자별 권한 구분 없음 | 실무는 호출자 신원별로 행동·그래프 접근 제한, credential은 [비밀 관리](../../../secrets-management/README.md) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `AuthenticationError` | 인증 없음 | `ant auth login` 또는 `ANTHROPIC_API_KEY` |
| 모델이 같은 쿼리를 반복 | 쿼리 결과 0행을 이해 못 함 | `describe_ontology`의 `rdfs:comment`를 보강(예: 상태값 목록) |
| 승인 프롬프트 없이 거절됨 | 터미널이 아닌 곳(파이프)에서 실행 | `--yes` 또는 터미널에서 실행 |
| 비용이 예상보다 큼 | 턴 수가 많음(쿼리 실패 반복) | `ONT_EFFORT=low`, 모델 변경, `max_turns` 확인 |

## 8. 확인 문제

1. 에이전트에게 `sparql_update` 도구를 주지 않고 `run_action`만 주는 이유는?
2. LAB 6-4에서 코드 수정 없이 에이전트 능력이 늘어난 이유는?
3. GraphRAG의 추출 그래프와 이 코스의 온톨로지를 업무 판단에 쓸 때 신뢰 수준이 다른 이유는?

<details><summary>답</summary>

1. 행동은 입력 타입·실행 조건·SHACL 검증·승인·감사를 강제합니다. 자유 UPDATE는 이 모두를 우회합니다.
2. 도구 설명과 행동 목록을 실행 시점에 온톨로지 파일에서 읽기 때문입니다.
3. 추출 그래프는 LLM이 문서에서 근사적으로 뽑아 오류·누락이 섞이고, 설계된 온톨로지는 사람이 정의한 스키마와 검증된 데이터·규칙 위에 있습니다.

</details>
