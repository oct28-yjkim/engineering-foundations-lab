# 03. 그룹에서 빼고도 기존 세션이 잠시 동작하면 무엇을 확인할까요?

[← 앞 강의](02-scope.md) · [워크로드 신원과 접근 회수](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../identity/okta/lessons/06-provisioning-scim.md) · [공식 참고 문서](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html)

0분에 연습용 세션을 발급하고 5분에 그룹에서 제거합니다. 기존 세션 만료는 15분입니다. 7분에 새 발급과 기존 세션 사용을 따로 시험하고, 추가 차단 규칙의 효과를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 세션 | 한시적 이용권 | 발급한 시점과 만료 시각이 있는 사용 상태입니다. |
| 접근 회수 | 사용 종료 확인 | 새 발급을 막고 기존 접근도 끝났는지 검증하는 절차입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 발급과 기존 세션 분리**

```mermaid
flowchart LR
    A["그룹 변경 기록"] --> B["발급과 기존 세션 분리"]
    B --> C["마지막 허용 시점"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 마지막 허용 시점**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 발급과 기존 세션 분리
    S->>P: revoke 7
    P-->>S: new_session=False old_session=True
    S->>P: revoke 7 --block-at 7
    P-->>S: new_session=False old_session=False
```

한 줄에 두 결과가 나옵니다. 첫 값은 신규 발급 가능 여부이고 둘째는 0분에 발급해 둔 세션의 사용 가능 여부입니다.

## 4. 기능 한눈에

| [실행 코드](../labs/workload_identity_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `revoke 7` | 발급과 기존 세션 분리 |
| `revoke 7 --block-at 7` | 마지막 허용 시점 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 마지막 허용 시점

1. **Skydive에 요청** “그룹에서 빼고도 기존 세션이 잠시 동작하면 무엇을 확인할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 15분에 다시 시도하면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `revoke 7` 조건으로 시작한 뒤 `revoke 7 --block-at 7` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py revoke 7
```

<!-- lab: expect match=exact -->
```text
new_session=False old_session=True
```

### LAB 03-2. 비교 조건

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py revoke 7 --block-at 7
```

<!-- lab: expect match=exact -->
```text
new_session=False old_session=False
```

두 경우 모두 새 발급은 5분부터 거절합니다. 첫 번째는 기존 세션이 15분 전까지 남습니다. 두 번째는 7분부터 기존 사용도 거절합니다. 회수 기록에는 그룹 변경 시각과 마지막 성공, 첫 거절을 각각 남깁니다.

## 6. 제약사항과 주의점

15분과 추가 차단 시점은 가상 정책입니다. 공급자마다 세션 종료와 정책 전파 조건이 다릅니다. 관련 주체와 서비스의 세션 정책 및 감사 기록을 확인합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 사용자가 계속 접근 | 기존 세션 또는 다른 주체 사용 | 요청 기록의 세션 발급 시각과 역할을 대조합니다. |

## 확인 문제

<details>
<summary>15분에 다시 시도하면요?</summary>
<p>만료 시각을 포함해 거절됩니다.</p>
</details>

<details>
<summary>차단 결과만 보면 왜 부족할까요?</summary>
<p>서비스 장애로도 실패합니다. 정상 대조 계정의 성공도 확인합니다.</p>
</details>

<details>
<summary>회수 시간을 언제부터 잴까요?</summary>
<p>조직이 정한 요청 접수 또는 변경 확정 시점부터 마지막 허용과 첫 거절까지 각각 기록합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
