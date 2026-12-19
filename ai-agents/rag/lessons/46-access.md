# RAG 46. 고객에게 상담원 전용 메모가 보이지 않게 하려면

[← 45편](45-agent.md) · [RAG 60편 목차](../README.md) · [47편 →](47-injection.md)

고객 검색 결과에는 메모 본문이 없습니다. 하지만 출처 제목에 ‘상담원 전용’과 다른 고객의 이름이 보입니다. 무엇을 어느 단계부터 차단해야 할까요?

**10부 · 접근 권한과 데이터 관리　|　접근 제어** · [실습 결과 바로 보기](#rag-results)

## 1. 정답을 정하기 전에 읽을 수 있는 범위를 정합니다 { #1-쉬운-말로-먼저 }

인증은 요청한 사람이 누구인지 확인하고 인가는 그 사람이 어떤 자료를 읽을 수 있는지 정합니다. 서버가 확인한 조직, 역할, 문서 접근 목록을 사용해 검색 대상부터 제한합니다. 제목, 요약, 결과 개수와 원문 링크도 같은 범위에 있어야 합니다.

## 2. 구조

**그림 46-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["인증된 서비스"] --- Y["권한 확인 서버"]
    X --- Z["문서 저장소"]
    end
```

**그림 46-2. 논리 구조: 공개할 수 있는 후보**

```mermaid
flowchart LR
    A["인증된 요청"] --> B["조직 일치 확인"]
    A --> C["허용 역할 확인"]
    B --> D["공개할 수 있는 후보"]
    C --> D
```

## 3. 동작 흐름

가상 조직 A와 B에 고객용 규정과 직원 메모를 둡니다. 문서에 허용 정보가 빠지면 기본적으로 제외합니다. 화면에서 감추기 전에 모델에 넘길 후보 자체를 확인합니다.

**그림 46-3. 동작 흐름: 후보와 인용 범위 검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 접근 제어
    participant C as 결과
    A->>B: 현재 사용자와 조직 확인
    B->>B: 역할에 허용된 문서 선택
    B->>C: 후보와 인용 범위 검사
```

## 4. LAB

세 요청을 같은 자료에 적용합니다. 아래 주체 값은 서버가 이미 확인했다고 가정합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
docs = [("A", {"고객", "직원"}, "규정"), ("A", {"직원"}, "메모"),
        ("B", {"고객"}, "B 공지"), ("A", set(), "미분류")]
for tenant, role in [("A", "고객"), ("A", "직원"), ("B", "고객")]:
    allowed = [title for org, roles, title in docs
               if org == tenant and role in roles]
    print(tenant, role, allowed)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
A 고객 ['규정']
A 직원 ['규정', '메모']
B 고객 ['B 공지']
```

직원에게 보이는 메모는 A의 고객과 B의 고객에게 모두 빠집니다. 미분류 문서는 어느 쪽에도 나타나지 않습니다. 이 결과를 후보, 모델 입력, 응답 세 지점의 기대 목록으로 사용합니다.

</details>

## 5. 제약과 점검 방법

이 코드는 정책을 설명하는 메모리 예제입니다. 실제 데이터 저장소의 격리를 검증하려면 직접 조회, 검색, 미리보기, 캐시와 다운로드 각각에서 허용과 거부를 시험해야 합니다. 사용자가 보낸 역할 문자열은 신뢰하지 않습니다.

## 확인 문제

<details>
<summary>검색 후 권한이 바뀌면 이미 만든 링크는요?</summary>
<p>열람 시점에도 현재 권한을 확인합니다. 문제가 있는 자료를 다시 요약해 노출하지 않도록 파생 결과도 점검합니다.</p>
</details>

## 더 읽기

[검색 품질과 복구 프로젝트](../../../capstones/search-quality-recovery.md) · [OWASP 벡터와 임베딩 위험](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/) · [OWASP 접근 권한 확인](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>조직과 역할에 따라 보이는 문서</summary>

조직과 역할이 모두 맞는 문서 제목만 남기는 가상 권한표입니다. 미분류 문서에는 허용된 역할이 하나도 없습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| A 조직 고객 | `A 고객 ['규정']` | 고객용 규정만 보이고 직원 메모는 빠집니다. |
| A 조직 직원 | `A 직원 ['규정', '메모']` | 같은 조직의 규정과 직원 메모를 모두 볼 수 있습니다. |
| B 조직 고객 | `B 고객 ['B 공지']` | 역할이 같아도 다른 조직의 규정은 포함되지 않습니다. |

세 결과 어디에도 미분류 문서가 없는지 확인하세요. 허용 정보가 비어 있을 때의 동작을 점검하는 사례입니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 45편](45-agent.md) · [RAG 60편 목차](../README.md) · [47편 →](47-injection.md)
