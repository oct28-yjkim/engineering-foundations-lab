# 01. 같은 v2 태그를 달았는데 왜 운영 배포가 멈췄을까요?

[GitOps와 지속적 배포](../README.md) · [다음 강의 →](02-fleet.md) · [관련 기초](../../../managed-cloud/aws/lessons/18-codepipeline.md) · [공식 참고 문서](https://kubernetes.io/docs/concepts/containers/images/)

서점 API의 첫 빌드가 테스트를 통과했습니다. 배포 직전에 한 번 더 빌드해 같은 v2 태그로 올렸습니다. 승인자는 어느 내용을 검사한 셈일까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 태그 | 이름표 | 사람이 읽는 이미지 버전 이름입니다. |
| 다이제스트 | 내용 식별값 | 참조하는 이미지 매니페스트를 내용에 따라 식별합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 승인 기록 대조**

```mermaid
flowchart LR
    A["빌드 결과"] --> B["승인 기록 대조"]
    B --> C["배포 허용 여부"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 배포 허용 여부**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 승인 기록 대조
    S->>P: image 1
    P-->>S: tag=v2 decision=allow
    S->>P: image 2
    P-->>S: tag=v2 decision=hold
```

빌드 1을 테스트하고 승인한 시점에서 시작합니다. 배포자가 기억하는 이름과 승인 기록이 가리키는 내용을 나눠 적어 보세요.

## 4. 기능 한눈에

| [실행 코드](../labs/gitops_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `image 1` | 승인 기록 대조 |
| `image 2` | 배포 허용 여부 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 배포 허용 여부

1. **Skydive에 요청** “같은 v2 태그를 달았는데 왜 운영 배포가 멈췄을까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 태그를 바꾸면 무조건 다른 내용인가요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `image 1` 조건으로 시작한 뒤 `image 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py image 1
```

<!-- lab: expect match=exact -->
```text
tag=v2 decision=allow
```

### LAB 01-2. 비교 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py image 2
```

<!-- lab: expect match=exact -->
```text
tag=v2 decision=hold
```

첫 빌드는 테스트·승인·배포 후보의 식별값이 같습니다. 둘째는 태그만 같습니다. 실습은 짧은 바이트열 두 개의 SHA-256을 비교합니다. 실제 파이프라인에서는 레지스트리가 반환한 다이제스트를 승인 기록과 배포 선언에 함께 남깁니다.

## 6. 제약사항과 주의점

식별값의 일치만으로 빌드 주체를 알 수 없습니다. 빌드 출처 검증과 승인 권한을 별도 단계로 둡니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 동일 커밋을 빌드했는데 값이 달라짐 | 기반 이미지 또는 빌드 입력 변경 | 재빌드 대신 테스트한 산출물을 승격하고 입력 목록을 대조합니다. |

## 확인 문제

<details>
<summary>태그를 바꾸면 무조건 다른 내용인가요?</summary>
<p>같은 매니페스트에 여러 태그를 붙일 수 있습니다.</p>
</details>

<details>
<summary>값이 셋 다 비었다면요?</summary>
<p>승인 근거가 없어 보류합니다. 빈 문자열의 동등성은 성공 조건이 아닙니다.</p>
</details>

<details>
<summary>여러 CPU 아키텍처가 섞이면 무엇을 비교하나요?</summary>
<p>승인한 이미지 인덱스와 각 플랫폼의 하위 매니페스트를 구분해 같은 단계의 값을 대조합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 두 클러스터에 동기화했는데 한 곳만 바뀌는 이유는?](02-fleet.md)
