# RAG 45. 검색을 반복하는 에이전트는 언제 멈춰야 할까요?

[← 44편](44-critique.md) · [RAG 60편 목차](../README.md) · [46편 →](46-access.md)

고객이 기한과 배송비를 함께 물었습니다. 첫 검색에서 기한만 찾았고 두 번째에도 같은 문서가 나왔습니다. 세 번째 요청을 보낼 이유가 남아 있을까요?

**9부 · 논문에서 에이전트까지　|　Agentic RAG** · [실습 결과 바로 보기](#rag-results)

## 1. 반복을 허용할 조건 { #1-쉬운-말로-먼저 }

Agentic RAG에서는 지금까지 얻은 근거를 보고 다음 조회를 선택합니다. 한 번에 검색할 때보다 부족한 정보를 따로 찾기 좋지만 호출이 늘어납니다. 찾을 사실, 이미 확인한 사실, 남은 호출 수를 상태로 관리하세요.

## 2. 구조

**그림 45-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["대화 서비스"] --- Y["검색 도구"]
    X --- Z["요청별 상태 저장소"]
    end
```

**그림 45-2. 논리 구조: 완료 또는 부분 답변**

```mermaid
flowchart LR
    A["기한과 비용 요청"] --> B["새 조항을 얻음"]
    A --> C["같은 문서만 반복"]
    B --> D["완료 또는 부분 답변"]
    C --> D
```

## 3. 동작 흐름

필수 사실 집합에서 이미 확인한 항목을 뺍니다. 비었다면 종료합니다. 남았다면 누락된 항목으로 다음 질문을 바꿉니다. 아래 정책은 새 정보가 한 번도 늘지 않은 단계에서 멈추고 최대 세 번만 조회합니다.

**그림 45-3. 동작 흐름: 완료와 반복과 한도 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as Agentic RAG
    participant C as 결과
    A->>B: 누락된 사실을 질문
    B->>B: 새 근거로 목록 갱신
    B->>C: 완료와 반복과 한도 확인
```

## 4. LAB

모든 사실이 채워지는 경로와 같은 사실만 되풀이하는 경로를 비교합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
for stream in (["기한", "비용"], ["기한", "기한", "비용"]):
    missing = {"기한", "비용"}
    reason = "한도"
    for count, fact in enumerate(stream[:3], 1):
        if fact not in missing:
            reason = "진전 없음"
            break
        missing.remove(fact)
        if not missing:
            reason = "완료"
            break
    print(count, reason, sorted(missing))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
2 완료 []
2 진전 없음 ['비용']
```

두 경로 모두 두 번 호출하지만 두 번째에서는 비용이 남습니다. 아는 부분만 근거와 함께 안내하고 배송비는 확인되지 않았다고 밝힙니다. 한 번 더 찾으면 정답이 있었을 수도 있다는 비용도 보입니다.

</details>

## 5. 제약과 점검 방법

중복 한 번으로 멈추는 규칙은 보수적입니다. 재검색으로 회복한 질문 수와 늘어난 지연을 비교해 한도를 고르세요. 외부 호출 전에는 시간, 예산, 도구 권한을 앱에서 다시 확인합니다.

## 확인 문제

<details>
<summary>문서 ID만 새로우면 진전일까요?</summary>
<p>같은 사실을 반복하는 사본일 수 있습니다. 아직 비어 있는 필수 사실을 채웠는지 검사합니다.</p>
</details>

## 더 읽기

[에이전트의 종료 조건](../../ai-engineering/lessons/06-agent-loop.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>검색을 멈춘 이유와 아직 찾지 못한 근거</summary>

반품 기한과 비용을 모두 찾는 동안 검색한 횟수, 멈춘 이유, 아직 확인하지 못한 항목을 출력합니다. 새 사실이 하나도 늘지 않으면 중단하는 예입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 기한 다음에 비용 발견 | `2 완료 []` | 두 번 만에 필요한 항목이 모두 채워져 빈 목록이 남습니다. |
| 기한을 두 번 발견 | `2 진전 없음 ['비용']` | 두 번째 검색에서 진전이 없어 비용을 확인하지 못한 채 끝납니다. |

두 줄은 호출 수가 같습니다. 세 번째 검색까지 허용하면 새로 찾을 수 있었던 근거와 추가 호출 비용을 함께 생각해 보세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 44편](44-critique.md) · [RAG 60편 목차](../README.md) · [46편 →](46-access.md)
