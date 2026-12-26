# Bedrock 06b. 규정집을 어디에 저장하고 누가 검색을 관리할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Managed Knowledge Base와 고객 관리형 지식 기반** · 하나는 사내 문서 권한을 따라야 하는 상담팀이고 다른 하나는 이미 벡터 인덱스를 운영하는 검색팀입니다. 같은 문서라도 관리 범위가 다릅니다.

## 1. 쉬운 말로 먼저

- **관리형** — 수집과 인덱스 운영을 서비스에 위임하는 구성
- **고객 관리형** — 팀이 임베딩과 지원 저장소 등 세부 설정을 선택하는 구성

## 2. 구조

**그림 06b-1. 물리 구조: 원본 규정집에서 검색 앱까지**

```mermaid
flowchart TB
    A["원본 규정집"] --> B["Bedrock Knowledge Bases"]
    B --> C["검색 앱"]
```

**그림 06b-2. 논리 구조: 기존 벡터 저장소를 유지해야 하나?**

```mermaid
flowchart LR
    R{"기존 벡터 저장소를 유지해야 하나?"} -->|예| Y["지원 저장소 연결 검토"]
    R -->|아니요| N["관리형 커넥터 검토"]
```

## 3. 동작 흐름

**그림 06b-3. 동작 흐름: 요구 조건 정리 · 병렬 구성 · 검색 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Knowledge Bases
    A->>A: 요구 조건 정리
    A->>B: 병렬 구성
    B-->>A: 처리 결과
    A->>A: 검색 대조
```

1. **요구 조건 정리** — 사내 연결과 문서별 접근이 중요하면 관리형 커넥터의 권한 지원을 확인합니다. 기존 저장소가 있다면 고객 관리형에서 엔진과 필드 호환성을 봅니다.
2. **병렬 구성** — 테스트용 규정 세 건에 같은 ID를 붙입니다. 관리형은 원본 연결과 사용자 매핑을 설정하고 다른 쪽은 임베딩 차원과 텍스트·벡터·메타데이터 필드를 맞춥니다.
3. **검색 대조** — 양쪽 동기화가 끝나면 같은 질문으로 Retrieve를 호출합니다. 정답 ID 포함 여부와 공개하면 안 될 내부 문서의 노출을 별도로 기록합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetKnowledgeBase` · `Retrieve` |
| 판단 기준 | 기존 벡터 저장소를 유지해야 하나? |
| 조건을 충족하면 | 지원 저장소 연결 검토 |
| 조건을 충족하지 않으면 | 관리형 커넥터 검토 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　규정집 저장·검색 방식 → 조회 결과와 관리 책임

1. **Skydive에 요청** “이 실습에서 ‘규정집 저장·검색 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 06b-1. 검색 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `A True False`인지 확인하세요. “**조회 결과와 관리 책임**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 정답률만 같으면 두 구성이 동등할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 06b-1. 검색 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for system, hits in [("A", ["P2-v2"]), ("B", ["P2-v2","staff"])]:
    print(system, "P2-v2" in hits, "staff" in hits)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
A True False
B True True
```

두 구성의 정답 적중 여부는 같습니다. B는 고객에게 직원 문서도 반환했습니다. A와 B는 가상 결과이며 제품 성능 순위가 아닙니다.

</details>

### LAB 06b-2. 요청과 설정 읽기

첫 요청은 지식 기반 구성을 확인하고 둘째는 실제 검색을 요청할 입력입니다. 두 설정을 비교할 때 ID만 교체해 보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 06b
```

<details markdown="1">
<summary>예시 펼치기 · GetKnowledgeBase, Retrieve</summary>

**1. bedrock-agent · GetKnowledgeBase**

```json
{
  "knowledgeBaseId": "EXAMPLE123"
}
```

**2. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "행사 기한은?"
  }
}
```

</details>

## 6. 제약사항과 주의점

리전마다 지원하는 연결 방식이 다릅니다. 저장소 유지 비용과 접근 통제 책임을 함께 확인합니다.

## 7. 문제 해결

**첫 동기화부터 실패합니다.** 원본 읽기 역할, 저장소 쓰기 권한과 임베딩 차원을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>정답률만 같으면 두 구성이 동등할까요?</summary>

권한 누출과 운영 비용도 함께 비교합니다.

</details>

[AWS 공식 문서 · Managed Knowledge Base와 고객 관리형 지식 기반](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-build-managed.html) · [전체 지도](../README.md)

이전 글 [06a 문서 한 건으로 질문하기](06a-one-document.md) · 다음 글 [07 문서 수집과 동기화](07-sync.md)
