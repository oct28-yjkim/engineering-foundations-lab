# GCP 18. Terraform 교체 순서와 데이터 보호

[← 17강](17-canary.md) · [과정 안내](../README.md) · [19강 →](19-iam.md)

Terraform 계획에 교체 두 건과 수정 한 건이 보입니다. 어떤 VM이 먼저 사라지는지, DB가 재시작될 수 있는지를 적용 전에 따져 봅니다.

**예제 계획 분석 · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://developer.hashicorp.com/terraform/internals/json-format)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 계획(plan) | 작업 예정표 | 적용할 리소스 변경과 작업 순서를 담습니다. |
| 교체 | 기존 자원 대체 | 기존 자원을 없애고 새 자원을 만드는 변경입니다. 생성과 삭제 중 무엇이 먼저인지 확인해야 합니다. |

## 2. 구조

**그림 18-1. 물리 구조: 로컬 실행 환경**

```mermaid
flowchart LR
    L["로컬 예제 파일"] --> R["Python JSON 분석기"]
```

**그림 18-2. 논리 구조: Terraform 교체 순서와 데이터 보호**

```mermaid
flowchart LR
    A["로컬 예제 JSON"] --> B["변경 목록 검사"] --> C["주소별 검토 목록"]
```

## 3. 동작 흐름

**그림 18-3. 동작 흐름: 계획 읽기**

```mermaid
sequenceDiagram
    participant A as 로컬 예제 JSON
    participant B as 변경 목록 검사
    participant C as 주소별 검토 목록
    A->>B: 계획 읽기
    B->>C: actions에 delete가 있는 항목 추출
    C-->>A: 데이터와 경로 전환 조건 검토
```

배열의 작업 순서를 그대로 읽습니다. 시작점은 [예제 계획](../labs/plan.example.json)입니다. `update`만 있는 DB도 재시작 여부는 따로 확인해야 합니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `terraform show -json` | 저장한 계획을 구조화된 데이터로 읽습니다. 민감한 값이 포함될 수 있습니다. |
| `create_before_destroy` | 가능한 경우 신규 리소스를 먼저 생성합니다. |
| `prevent_destroy` | 설정이 존재하는 동안 파괴를 포함한 계획을 거부합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　자원의 생성과 삭제 순서 → 교체 중 데이터가 남는 위치

1. **Skydive에 요청** “이 실습에서 ‘자원의 생성과 삭제 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 18-1. 계획 읽기’입니다.
3. **결과 확인** **교체 중 데이터가 남는 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 생성 우선이면 항상 안전할까요?

실행기 계획 · 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 18-1. 계획 읽기

저장소 루트에서 실행합니다. 예제 파일을 먼저 열고 삭제를 포함한 두 주소와 순서를 적으세요. 실제 Terraform이나 클라우드 계정은 필요 없습니다.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 18
```

`api`는 delete 후 create, `worker`는 create 후 delete 순서입니다. 후자도 이름 중복, 할당량 부족, 상태 검사 실패에 대비해야 합니다. DB의 update는 삭제 목록에 포함되지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 예제에는 actions만 발췌했습니다. | 생성 순서가 정상 응답이나 데이터 복구를 보장하지 않습니다. | [수명 주기 강의](../../../provisioning/terraform/lessons/04-modules-lifecycle.md)에서 이름, 대상 등록, 원복 경로를 확인합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| 삭제 0건인데 DB 변경 존재 | 제자리 수정에도 재시작이 필요할 수 있음 | [Cloud SQL 변경 안내](https://docs.cloud.google.com/sql/docs/postgres/edit-instance)에서 변경할 설정을 확인합니다. |

## 확인 문제

<details>
<summary>생성 우선이면 항상 안전할까요?</summary>
<p>새 대상의 준비와 경로 전환이 별도로 필요합니다.</p>
</details>

<details>
<summary>계획 파일을 공개해도 될까요?</summary>
<p>민감한 값을 담을 수 있어 합성 예제만 공유합니다.</p>
</details>

<details>
<summary>삭제를 발견하면?</summary>
<p>적용을 멈추고 원본 데이터 보존과 복원 절차를 확인합니다.</p>
</details>
