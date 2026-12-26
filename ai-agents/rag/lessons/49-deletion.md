# RAG 49. 삭제한 상담 기록은 검색 인덱스와 로그에서도 사라질까요?

[← 48편](48-updates.md) · [RAG 60편 목차](../README.md) · [50편 →](50-cache.md)

상담 기록을 삭제했습니다. 검색에는 보이지 않는데 한 주 전 백업을 복원하자 요약문에 다시 나타납니다. 삭제가 도달해야 할 곳을 어디서 확인할 수 있을까요?

**10부 · 접근 권한과 데이터 관리　|　삭제 전파** · [실습 결과 바로 보기](#rag-results)

## 1. 원문에서 만들어진 자료를 따라갑니다 { #1-쉬운-말로-먼저 }

원본 ID로 조각, 벡터, 요약과 캐시를 추적할 수 있게 생성 관계를 남깁니다. 여러 문서가 한 요약에 기여했다면 그중 하나만 지워도 기존 요약을 그대로 제공할 수 없습니다. 접근을 중단하고 남은 자료로 다시 만드는 절차가 필요합니다.

## 2. 구조

**그림 49-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["원문 보관소"] --- Y["파생 관계 저장소"]
    Y --- Z["검색과 캐시 서버"]
    end
```

**그림 49-2. 논리 구조: 무효화할 대상**

```mermaid
flowchart LR
    A["원본 D1 삭제"] --> B["직접 만든 조각과 벡터"]
    A --> C["공유 요약과 캐시"]
    B --> D["무효화할 대상"]
    C --> D
```

## 3. 동작 흐름

조각에서 벡터로, 요약에서 답변 캐시로 이어지는 간선을 따라갑니다. 방문한 대상을 다시 처리하지 않도록 집합에 넣습니다. 이 실습은 영향을 받는 항목만 계산합니다.

**그림 49-3. 동작 흐름: 무효화와 재생성 범위 기록**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 삭제 전파
    participant C as 결과
    A->>B: 삭제 대상 원본 확인
    B->>B: 하위 참조 순회
    B->>C: 무효화와 재생성 범위 기록
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본에서 파생된 데이터의 위치 → 삭제 후에도 남아 있는 사본

1. **Skydive에 요청** “이 실습에서 ‘원본에서 파생된 데이터의 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `['C1', 'D1', 'S', 'V1', 'cache']`인지 확인하세요. “**삭제 후에도 남아 있는 사본**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 삭제한 문서가 검색 결과에서 안 보이면 충분할까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

D2도 요약에 사용됐습니다. 원본 D2 자체가 삭제 대상에 들어가는지 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
children = {"D1": ["C1"], "D2": ["C2"], "C1": ["V1", "S"],
            "C2": ["S"], "S": ["cache"]}
pending, stale = ["D1"], set()
while pending:
    key = pending.pop()
    if key not in stale:
        stale.add(key)
        pending.extend(children.get(key, []))
print(sorted(stale))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
['C1', 'D1', 'S', 'V1', 'cache']
```

공유 요약 S와 캐시는 다시 만들어야 하지만 C2와 D2는 여기에 없습니다. 복원할 때도 복원 시점 이후의 삭제 기록을 재적용한 뒤 제공을 재개해야 합니다.

</details>

## 5. 제약과 점검 방법

이 목록에 연결되지 않은 로그나 내보내기 파일은 빠집니다. 원문을 로그에 남길 필요가 있는지 먼저 검토하고 보존 기간과 접근 정책을 별도로 관리합니다. 목록 계산만으로 물리적 삭제가 검증되지는 않습니다.

## 확인 문제

<details>
<summary>삭제한 문서가 검색 결과에서 안 보이면 충분할까요?</summary>
<p>직접 조회, 요약, 캐시와 복원본도 점검해야 합니다. 결과가 순위 밖으로 밀렸을 가능성도 있습니다.</p>
</details>

## 더 읽기

[문서 분할 실습](../../ai-engineering/lessons/03-chunking.md) · [검색 품질과 복구 프로젝트](../../../capstones/search-quality-recovery.md) · [OWASP 벡터와 임베딩 위험](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/) · [OWASP 로그 관리](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>삭제한 원본과 연결된 벡터·요약·캐시</summary>

D1에서 만든 조각 C1을 출발점으로 벡터와 공유 요약, 답변 캐시까지 연결을 따라갔습니다. 출력은 삭제나 무효화가 필요한 대상의 목록입니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| D1의 영향 범위 | `['C1', 'D1', 'S', 'V1', 'cache']` | C1과 벡터 V1 외에 공유 요약 S와 캐시도 포함됩니다. 다른 문서 D2와 그 조각 C2는 남습니다. |

S의 다른 원본인 D2를 출발점으로 삼아 보세요. S와 캐시는 다시 등장하지만 D1과 V1은 포함되지 않습니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 48편](48-updates.md) · [RAG 60편 목차](../README.md) · [50편 →](50-cache.md)
