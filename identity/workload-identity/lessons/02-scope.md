# 02. 클라우드 역할을 받은 배포 작업이 왜 다른 팀의 앱을 바꾸지 못할까요?

[← 앞 강의](01-claims.md) · [워크로드 신원과 접근 회수](../README.md) · [다음 강의 →](03-revocation.md) · [관련 기초](../../../managed-cloud/aws/lessons/03-eks.md) · [공식 참고 문서](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

배송 작업자는 books 네임스페이스에서만 배포를 조회하고 수정할 수 있습니다. 같은 작업자가 orders를 대상으로 요청하면 어떨까요? 클라우드 서비스 권한과 Kubernetes API 권한을 나눠 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| Role | 작업 목록 | 네임스페이스 안에서 허용할 리소스와 동작을 묶습니다. |
| RoleBinding | 작업 담당자 지정 | 주체에 해당 범위의 역할을 연결합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 동작·대상·범위 대조**

```mermaid
flowchart LR
    A["서비스 계정"] --> B["동작·대상·범위 대조"]
    B --> C["조회와 변경 판정"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 조회와 변경 판정**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 동작·대상·범위 대조
    S->>P: scope books
    P-->>S: get=True / patch=True
    S->>P: scope orders
    P-->>S: get=False / patch=False
```

요청자는 delivery로 고정하고 대상 네임스페이스만 바꿉니다. 같은 주체의 조회와 변경을 한 번씩 평가합니다.

## 4. 기능 한눈에

| [실행 코드](../labs/workload_identity_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `scope books` | 동작·대상·범위 대조 |
| `scope orders` | 조회와 변경 판정 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 조회와 변경 판정

1. **Skydive에 요청** “클라우드 역할을 받은 배포 작업이 왜 다른 팀의 앱을 바꾸지 못할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. get은 목록 조회까지 포함하나요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `scope books` 조건으로 시작한 뒤 `scope orders` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py scope books
```

<!-- lab: expect match=exact -->
```text
get=True
patch=True
```

### LAB 02-2. 비교 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py scope orders
```

<!-- lab: expect match=exact -->
```text
get=False
patch=False
```

[역할과 연결 예제](../labs/binding.yaml)에서 주체는 books의 delivery이고 허용 동작은 deployments의 get과 patch입니다. 첫 호출은 둘 다 맞고 둘째는 대상 범위가 다릅니다. 클라우드 역할이 부여됐는지는 이 규칙의 입력에 없습니다.

## 6. 제약사항과 주의점

이 실습은 고정된 허용 목록 하나만 봅니다. 실제 권한은 다른 바인딩으로 추가될 수 있습니다. 정책 변경 뒤 반드시 허용할 작업과 거부할 작업을 해당 주체로 각각 검증합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 예상 밖의 변경이 허용됨 | 다른 바인딩이 추가 권한을 부여 | 서비스 계정의 네임스페이스와 그룹의 연결을 함께 확인합니다. |

## 확인 문제

<details>
<summary>get은 목록 조회까지 포함하나요?</summary>
<p>이 규칙에는 list가 없습니다. 동작을 구분해야 합니다.</p>
</details>

<details>
<summary>비밀값도 조회할 수 있나요?</summary>
<p>이 역할의 대상은 deployments뿐입니다.</p>
</details>

<details>
<summary>다른 클러스터의 같은 이름도 같은 권한인가요?</summary>
<p>대상 클러스터의 별도 바인딩과 서비스 계정을 확인해야 합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 그룹에서 빼고도 기존 세션이 잠시 동작하면 무엇을 확인할까요?](03-revocation.md)
