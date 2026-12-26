# RAG 56. 사내 위키 챗봇은 부서 이동을 어떻게 반영할까요?

[← 55편](55-rollout.md) · [RAG 60편 목차](../README.md) · [57편 →](57-incidents.md)

월요일까지 물류팀에서 일한 지원이 화요일 고객지원팀으로 이동했습니다. 어제 열었던 위키 문서가 추천 검색어에 아직 남아 있습니다. 어느 경로가 이전 부서 권한을 쓰고 있는지 찾아봅시다.

**12부 · 분야별 프로젝트　|　사내 위키** · [실습 결과 바로 보기](#rag-results)

## 1. 한 사람을 시간에 따라 검사합니다 { #1-쉬운-말로-먼저 }

프로젝트의 입력은 문서별 허용 부서, 사용자별 소속 변경 기록, 변경 전 캐시입니다. 기대값은 테스트 담당자가 별도로 적습니다. 부서 이동으로 읽을 수 없게 된 문서뿐 아니라 새로 보여야 하는 문서도 확인해야 합니다.

## 2. 구조

**그림 56-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["인사 정보 서비스"] --- Y["위키 검색 API"]
    Y --- Z["부서별 결과 캐시"]
    end
```

**그림 56-2. 논리 구조: 노출과 누락 확인**

```mermaid
flowchart LR
    A["사용자 한 명의 부서 이동"] --> B["이전 검색 캐시"]
    A --> C["현재 허용 문서 목록"]
    B --> D["노출과 누락 확인"]
    C --> D
```

## 3. 동작 흐름

공통 규정 H는 양쪽 모두 볼 수 있습니다. 물류 문서 L과 상담 문서 C는 해당 부서에만 허용합니다. 이동 전 캐시가 남아 있다고 가정하고 현재 권한으로 한 번 거른 결과와 새로 검색한 결과를 비교합니다.

**그림 56-3. 동작 흐름: 현재 범위로 다시 검색**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 사내 위키
    participant C as 결과
    A->>B: 소속 변경 확인
    B->>B: 이전 후보의 노출 검사
    B->>C: 현재 범위로 다시 검색
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　부서 이동 전후의 접근 범위 → 더 이상 보여 주면 안 되는 자료

1. **Skydive에 요청** “이 실습에서 ‘부서 이동 전후의 접근 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `노출 위험 ['L']`인지 확인하세요. “**더 이상 보여 주면 안 되는 자료**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 부서 정보가 아직 갱신되지 않은 서버가 있다면?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

캐시에서 금지된 문서를 지우기만 하면 새 부서의 문서가 나타날까요?

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
acl = {"H": {"물류", "상담"}, "L": {"물류"}, "C": {"상담"}}
def visible(team):
    return {doc for doc, teams in acl.items() if team in teams}

cached = visible("물류")
current = visible("상담")
expected = {"H", "C"}
print("노출 위험", sorted(cached - expected))
print("필터만 적용", sorted(cached & current))
print("재검색", sorted(current))
assert current == expected
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
노출 위험 ['L']
필터만 적용 ['H']
재검색 ['C', 'H']
```

L을 제거해도 H만 남습니다. 캐시를 폐기하고 현재 범위에서 다시 검색해야 C를 찾을 수 있습니다. 누출이 사라졌다는 사실만으로 새 권한의 검색 품질까지 확인되지는 않습니다.

</details>

## 5. 제약과 점검 방법

완성할 산출물은 변경 전후의 검색 ID, 제목, 추천어, 인용과 원문 접근 결과를 적은 권한표입니다. 부서 겸임과 퇴사도 추가합니다. 이 집합 실험은 실제 인증 시스템에서 권한이 전파되는 시간을 측정하지 않습니다.

## 확인 문제

<details>
<summary>부서 정보가 아직 갱신되지 않은 서버가 있다면?</summary>
<p>권한 버전을 확인하지 못하는 동안 민감한 조회를 멈추고 재검증합니다. 변경 시각부터 모든 경로에 반영될 때까지 따로 측정합니다.</p>
</details>

## 더 읽기

[검색 품질과 복구 프로젝트](../../../capstones/search-quality-recovery.md) · [OWASP 벡터와 임베딩 위험](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/) · [OWASP 접근 권한 확인](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>부서 이동 후 노출되거나 누락된 문서</summary>

직원이 물류팀에서 상담팀으로 이동했습니다. 두 팀에 공통인 H, 물류 전용 L, 상담 전용 C를 기준으로 이전 검색 결과와 현재 권한을 비교했습니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| 이전 결과 그대로 사용 | `노출 위험 ['L']` | 물류 전용 L이 남아 있습니다. 이동 후에는 보여 주면 안 되는 항목입니다. |
| 이전 결과에서 권한 밖 항목만 제거 | `필터만 적용 ['H']` | H만 남고 새 부서의 C는 여전히 빠져 있습니다. |
| 현재 부서로 재검색 | `재검색 ['C', 'H']` | 상담 전용 C와 공통 H를 모두 찾았습니다. |

기대 목록에서 빠진 문서와 잘못 추가된 문서를 따로 세어 보세요. 두 번째 방식은 노출은 막았지만 누락이 한 건입니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 55편](55-rollout.md) · [RAG 60편 목차](../README.md) · [57편 →](57-incidents.md)
