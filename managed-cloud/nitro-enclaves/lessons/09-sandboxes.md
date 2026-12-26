# Nitro Enclaves 09. 판정 함수와 파드 전체 중 어디를 격리할까요?

[← 8강](08-eks-caller.md) · [12강 학습 순서](../README.md) · [10강 →](10-order.md)

주문 판정은 작은 계산 하나입니다. 반면 문서 변환 작업은 여러 컨테이너가 임시 파일을 주고받습니다. 둘을 같은 방법으로 격리할까요?

앞의 판정 코드는 Enclave에 따로 넣었습니다. 파드 전체에 독립된 실행 환경이 필요하다면 EKS의 **Nitro Sandboxes**를 비교합니다. 다음 질문은 노드 운영자에게도 메모리를 숨길지입니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/eks/latest/userguide/sandboxing-confidential-setup.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 샌드박스 | 파드마다 별도 실행 공간 | Nitro가 경계를 제공하는 경량 가상 머신 |
| 런타임 클래스 | 파드에 적용할 실행 방식 | 파드 명세에서 런타임 구성을 선택하는 수단 |
| Cedar 정책 | 허용된 컨테이너와 동작 | 실행 명세와 부모가 수행할 수 있는 작업을 제한하는 규칙 |

## 2. 구조

**그림 09-1. 물리 구조: 두 방식의 배치 단위**

```mermaid
flowchart TB
    A["관리 파드"] -->|vsock| E["엔클레이브의 판정 앱"]
    S["Nitro Sandbox"] --> P["파드 전체와 자체 커널"]
```

**그림 09-2. 논리 구조: 선택에 필요한 질문**

```mermaid
flowchart TB
    Q{"격리할 단위?"} -->|작은 판정 기능| E["Enclave 검토"]
    Q -->|파드 전체| T{"부모를 신뢰?"}
    T -->|예| I["isolated 검토"]
    T -->|아니요| C["confidential 검토"]
```

## 3. 동작 흐름

**그림 09-3. 동작 흐름: 기밀 파드의 정책 준비**

```mermaid
sequenceDiagram
    autonumber
    participant O as 배포자
    participant P as 정책 생성기
    participant S as 샌드박스
    O->>P: 최종 컨테이너 명세
    P-->>O: Cedar 정책
    O->>S: 정책과 명세를 함께 제출
    S->>S: 시작할 구성 검사
    S-->>O: 허용 또는 거절
```

두 모드 모두 다른 파드와 실행 공간을 분리합니다. 부모 관리자로부터의 보호가 필요하면 confidential 모드에서 정책과 증명을 구성합니다. 비밀 전달에는 신뢰한 정책과 실행 환경을 검증하는 별도 KMS 조건이 필요합니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 실행 방식 | `spec.runtimeClassName` | 파드 단위로 선택 |
| 기밀 파드 | `confidential-sandbox` | Cedar 정책 필수 |
| 정책 위치 | `sandbox.amazonaws.com/policy` | 파드 메타데이터의 어노테이션에 인코딩한 정책 첨부 |

[EKS 모드 비교](https://docs.aws.amazon.com/eks/latest/userguide/sandboxing.html) · [Auto Mode 준비 조건](https://docs.aws.amazon.com/eks/latest/userguide/automode.html)

아래는 두 항목의 위치를 읽기 위한 발췌입니다. 실제 배포 시 주입되는 보조 컨테이너까지 반영한 최종 명세에서 정책을 생성합니다.

```yaml
metadata:
  annotations:
    sandbox.amazonaws.com/policy: "<generated-base64-policy>"
spec:
  runtimeClassName: confidential-sandbox
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　격리할 실행 단위 → 신뢰해야 하는 구성 요소의 범위

1. **Skydive에 요청** “이 실습에서 ‘격리할 실행 단위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 09-1. 실행 단위와 노드 신뢰 조건으로 방식을 고릅니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `function trust_host=False enclave`인지 확인하세요. “**신뢰해야 하는 구성 요소의 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 파드 전체를 격리하는 기능은요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 09-1. 실행 단위와 노드 신뢰 조건으로 방식을 고릅니다

`function`은 입출력이 좁은 판정 코드입니다. `pod`는 파드 전체입니다. `trust_host` 값 하나가 바뀌면 어느 결과가 달라지는지 비교하세요.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 09
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
function trust_host=False enclave
pod trust_host=True isolated-sandbox
pod trust_host=False confidential-sandbox
```

첫 줄은 주문 판정 기능입니다. 다음 두 줄은 파드 전체를 다루되, 마지막은 노드 관리자도 신뢰하지 않습니다. 이 출력은 선택 기준을 익히기 위한 것으로 실제 리전이나 노드 호환성을 조회하지 않습니다.

</details>

### LAB 09-2. 정책 생성 뒤 컨테이너가 추가되면

배포 도중 보조 컨테이너가 주입되면 허용한 명세와 실제 구성이 달라집니다. 주입 결과를 검토한 뒤 최종 명세에서 정책을 다시 만들고 승인 기록도 맞춰야 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기존 EKS Auto Mode 클러스터 | 샌드박스 사용에 Kubernetes 1.36 이상 필요 | 버전과 지원 조건을 공식 문서에서 재확인 |
| 관리형·자체 관리형 노드 그룹 | 샌드박스용 사용자 지정 AMI 준비 필요 | 07강 장치 플러그인 설정과 구분 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 실행 클래스만 넣고 거절 | 기밀 모드 정책 누락 | 파드 어노테이션 확인 |
| 배포 시점에만 거절 | 이미지나 인자 등이 변함 | 최종 명세와 정책 입력을 대조 |

## 확인 문제

<details markdown="1">
<summary>파드 전체를 격리하는 기능은요?</summary>

EKS의 Nitro Sandboxes입니다.

</details>

<details markdown="1">
<summary>기밀 모드에서 런타임 클래스 하나면 충분한가요?</summary>

Cedar 정책과 지원되는 노드 설정이 필요합니다.

</details>

<details markdown="1">
<summary>부모가 신뢰 대상이 아니라면요?</summary>

기밀 모드와 비밀 전달 조건을 함께 검토합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [구판의 7일이 정답처럼 보이는 이유는 뭘까요? →](10-order.md)
