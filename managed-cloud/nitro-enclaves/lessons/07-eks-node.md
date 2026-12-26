# Nitro Enclaves 07. EKS 파드는 어느 노드에 배치될까요?

[← 6강](06-attestation.md) · [12강 학습 순서](../README.md) · [8강 →](08-eks-caller.md)

EKS에서 주문 판정 파드를 하나 배포했는데 `Pending` 상태입니다. 노드의 사용 가능한 장치 수는 1이라고 나옵니다. 그 한 자리가 아직 비어 있을까요?

`allocatable`은 파드에 배정할 수 있는 총량입니다. 이미 실행을 위해 배정된 요청량을 빼야 남은 자리가 보입니다. 이번에는 장치가 없는 노드, 한 자리를 다 쓴 노드, 한 자리가 남은 노드를 비교합니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/kubernetes.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| Amazon EKS | 서점의 쿠버네티스 클러스터 | AWS가 쿠버네티스 제어 영역을 관리하는 서비스 |
| 워커 노드 | 부모가 될 EC2 | 파드가 실행되는 서버 |
| 파드 | 엔클레이브 관리 앱의 실행 단위 | 함께 배치되는 컨테이너 묶음 |
| 디바이스 플러그인 | 장치 보유 수를 알림 | 노드의 특수 장치를 쿠버네티스 자원으로 등록하는 프로그램 |
| 데몬셋 | 대상 노드마다 플러그인 실행 | 조건에 맞는 노드마다 파드를 배치하는 컨트롤러 |

## 2. 구조

**그림 07-1. 물리 구조: 한 워커 노드에서 관리 앱과 격리된 앱의 위치**

```mermaid
flowchart TB
    N["부모 EC2 노드"] --> D["장치 플러그인"]
    N --> P["관리 파드 · Nitro CLI"]
    P -->|시작 요청| E["별도 엔클레이브 · 판정 앱"]
```

**그림 07-2. 논리 구조: 장치 한 자리가 필요한 요청**

```mermaid
flowchart TB
    A["노드의 배정 가능 총량"] --> B["기존 요청량 차감"]
    B --> C{"1개 이상 남음?"}
    C -->|예| D["다른 배치 조건 확인"]
    C -->|아니요| F["다른 노드 검토"]
```

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 배치 결정과 내부 앱 시작 분리**

```mermaid
sequenceDiagram
    autonumber
    participant D as 플러그인
    participant N as 노드
    participant P as 관리 파드
    D->>N: 장치 등록
    N->>N: 배치된 요청에 장치 할당
    N->>P: 컨테이너 실행
    P->>N: EIF로 실행 요청
    N-->>P: 실행 ID와 CID
```

시작 템플릿에서 Enclaves 옵션을 켜고 부팅 시 할당 서비스를 준비합니다. 해당 노드에 플러그인을 배포합니다. 스케줄러가 자원 요청에 맞는 노드를 고르면 관리 파드가 준비한 EIF를 시작합니다. 파드가 Running으로 보여도 내부 앱이 요청을 받는지는 확인해야 합니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 활성화 | `EnclaveOptions.Enabled` | 시작 템플릿에서 true |
| 노드 선택 | `aws-nitro-enclaves-k8s-dp=enabled` | 공식 플러그인의 대상 라벨 |
| 장치 요청 | `aws.ec2.nitro/nitro_enclaves` | 관리 컨테이너가 요청할 개수 |

[AWS 03강](../../aws/lessons/03-eks.md) · [실제 노드와 배포 명세 점검](../environment.md#eks)

관리 컨테이너의 `resources`에서 장치 한 자리를 요청하는 부분입니다. 전체 파드 명세와 CPU·메모리 설정은 [공식 플러그인 예시](https://github.com/aws/aws-nitro-enclaves-k8s-device-plugin)를 확인합니다.

```yaml
resources:
  requests:
    aws.ec2.nitro/nitro_enclaves: "1"
  limits:
    aws.ec2.nitro/nitro_enclaves: "1"
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　노드별 남은 장치 수 → 파드를 배치할 수 있는 노드

1. **Skydive에 요청** “이 실습에서 ‘노드별 남은 장치 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 07-1. 장치 수와 이미 배정한 수를 구분합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `no-device pending`인지 확인하세요. “**파드를 배치할 수 있는 노드**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 일반 파드 안에서 자동으로 격리되나요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 07-1. 장치 수와 이미 배정한 수를 구분합니다

[노드 세 건](../labs/nodes.json)의 `bound`는 실습을 위해 합산한 기존 요청량입니다. 실제 노드 API에 이 이름의 필드가 있다고 가정하지 마세요.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 07
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
no-device pending
one-busy pending
one-free candidate
```

no-device는 장치가 없고 one-busy는 1개 중 1개가 이미 배정됐습니다. one-free에는 2개 중 1개가 남았습니다. candidate는 장치 수 검사만 통과했다는 뜻입니다.

</details>

### LAB 07-2. 장치를 두 개 요청하면

현재 남은 최대 수는 1개입니다. `test_eks`는 마지막 노드도 요청량이 2개가 되면 pending인지 검사합니다. 예약 메모리도 충분한지 [02강](02-resources.md) 계산을 적용해 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 장치 수와 CPU는 별개 | CPU 광고 옵션은 기본 비활성 | 노드 예약량과 플러그인 설정 확인 |
| Fargate 제약 | 데몬셋 미지원 | 이 구성에는 지원되는 EC2 노드 그룹 사용 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 장치 항목 누락 | 노드 옵션 또는 플러그인 미적용 | 노드 라벨과 데몬셋 상태 확인 |
| 배치 후 시작 실패 | 예약 CPU·메모리 또는 큰 페이지 부족 | 노드 자원과 시작 인자를 대조 |

## 확인 문제

<details markdown="1">
<summary>일반 파드 안에서 자동으로 격리되나요?</summary>

별도로 준비한 앱을 엔클레이브로 시작해야 합니다.

</details>

<details markdown="1">
<summary>장치 총량 1은 빈자리 1과 같은가요?</summary>

기존 요청량이 0일 때만 같습니다.

</details>

<details markdown="1">
<summary>장치가 보이면 바로 요청을 보내도 될까요?</summary>

실행 상태와 앱의 응답 준비를 별도로 확인합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [옆 파드도 주문을 물어볼 수 있을까요? →](08-eks-caller.md)
