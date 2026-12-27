# 01. 같은 저장소에서 시작한 배포인데 왜 역할을 받지 못할까요?

[워크로드 신원과 접근 회수](../README.md) · [다음 강의 →](02-scope.md) · [관련 기초](../../../identity/okta/lessons/02-oauth-oidc.md) · [공식 참고 문서](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)

테스트와 운영 작업은 같은 저장소에서 실행됩니다. 운영 환경에만 역할 발급을 허용한다는 규칙을 이미 검증된 가상 클레임에 적용합니다. 환경 이름 하나가 바뀌면 결과는 어떻게 될까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 발급자 | 신원을 확인한 곳 | iss는 클레임을 발급한 주체입니다. |
| 대상과 주체 | 누구에게 보낸 누구의 요청인지 | aud는 수신 대상, sub는 해당 발급자가 표현한 요청 주체입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 세 조건의 일치 여부**

```mermaid
flowchart LR
    A["검증을 마친 신원 정보"] --> B["세 조건의 일치 여부"]
    B --> C["역할 발급 판단"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 역할 발급 판단**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 세 조건의 일치 여부
    S->>P: subject staging
    P-->>S: issue=False
    S->>P: subject production
    P-->>S: issue=True
```

발급자와 대상은 고정합니다. 환경 이름 변경이 전체 주체 문자열 비교에 어떻게 반영되는지 살펴보세요.

## 4. 기능 한눈에

| [실행 코드](../labs/workload_identity_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `subject staging` | 세 조건의 일치 여부 |
| `subject production` | 역할 발급 판단 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 역할 발급 판단

1. **Skydive에 요청** “같은 저장소에서 시작한 배포인데 왜 역할을 받지 못할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 저장소 이름만 맞으면 되나요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `subject staging` 조건으로 시작한 뒤 `subject production` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py subject staging
```

<!-- lab: expect match=exact -->
```text
issue=False
```

### LAB 01-2. 비교 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py subject production
```

<!-- lab: expect match=exact -->
```text
issue=True
```

가상 규칙은 발급자와 수신 대상을 고정하고 sub가 repo:example/books:environment:production과 정확히 같은지 검사합니다. 중간 문자열이 같아도 환경이 다르면 거절합니다. 실제 저장소는 불변 ID 포함 여부나 사용자 설정에 따라 형식이 다를 수 있습니다.

## 6. 제약사항과 주의점

이 코드는 토큰의 서명·만료·발급자를 검증하는 인증기가 아닙니다. 실제 토큰을 넣지 마세요. 운영 연동에서는 신뢰하는 인증 서비스가 검증한 값과 해당 저장소의 실제 주체 형식을 기준으로 삼습니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 운영인데 거절됨 | 환경 이름 또는 식별 형식이 다름 | 민감한 원문을 남기지 않고 승인된 형식과 정책 조건을 대조합니다. |

## 확인 문제

<details>
<summary>저장소 이름만 맞으면 되나요?</summary>
<p>환경, 대상, 발급자가 함께 맞아야 이 규칙을 통과합니다.</p>
</details>

<details>
<summary>조건이 하나 빠진 경우는요?</summary>
<p>값이 없으면 일치하지 않으므로 발급을 거절합니다.</p>
</details>

<details>
<summary>여기서 발급 성공은 실제 권한을 보장하나요?</summary>
<p>역할을 받을 조건과 실제 API 작업 허용 조건은 따로 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 클라우드 역할을 받은 배포 작업이 왜 다른 팀의 앱을 바꾸지 못할까요?](02-scope.md)
