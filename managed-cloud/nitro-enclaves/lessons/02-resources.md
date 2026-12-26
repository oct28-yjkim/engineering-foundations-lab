# Nitro Enclaves 02. 메모리가 남는데 세 번째 엔클레이브가 왜 안 뜰까요?

[← 1강](01-boundary.md) · [12강 학습 순서](../README.md) · [3강 →](03-image.md)

예약한 메모리는 3,072MiB입니다. 1,024MiB씩 쓰면 세 개를 띄울 수 있을 것 같지만 세 번째 시작이 거절됩니다. 무엇을 더 확인할까요?

CPU도 따로 셉니다. 이번에는 부모의 8 vCPU 중 4개만 분리해 두고, 한 작업이 2개씩 사용합니다. 두 작업이 시작하면 예약한 CPU를 다 씁니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/cmd-nitro-run-enclave.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 가상 CPU | 작업 하나당 2개 | 가상 머신에 배정하는 프로세서 단위 |
| 할당 서비스 | CPU 4개와 3,072MiB 확보 | 엔클레이브가 쓸 자원을 부모에서 미리 예약하는 서비스 |
| 하이퍼바이저 | 서로의 메모리 접근을 막음 | 가상 머신의 실행과 격리를 관리하는 계층 |
| 메비바이트 | 1,024MiB는 1GiB | 메모리 용량 단위로 1MiB는 1,048,576바이트 |

## 2. 구조

**그림 02-1. 물리 구조: 부모와 예약 자원 분할**

```mermaid
flowchart TB
    N["8 vCPU 호스트"] --> A["부모 업무용 4개"]
    N --> B["예약한 4개"]
    B --> C["판정 1 · 2개"]
    B --> D["판정 2 · 2개"]
```

**그림 02-2. 논리 구조: 요청을 수용하기 위한 세 조건**

```mermaid
flowchart TB
    A["개수 한도 확인"] --> B["예약 CPU 확인"]
    B --> C["예약 메모리 확인"]
    C --> D["모두 충족하면 시작 후보"]
```

## 3. 동작 흐름

**그림 02-3. 동작 흐름: 세 번째 요청 거절**

```mermaid
sequenceDiagram
    autonumber
    participant P as 부모
    participant R as 예약 자원
    P->>R: 2개와 1024MiB 두 번 요청
    R-->>P: CPU 0개와 1024MiB 남음
    P->>R: 같은 크기로 한 번 더 요청
    R-->>P: CPU 부족
```

예약 가능한 크기와 실제 시작 요청을 나눠 보세요. `allocator.yaml`의 값은 모든 엔클레이브가 함께 쓰는 총량입니다. `run-enclave`의 값은 한 번의 시작 요청에 해당합니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 인스턴스 지원 | `NitroEnclavesSupport` | 유형과 크기 확인 |
| 예약 총량 | `cpu_count`, `memory_mib` | Linux 기본값은 2개와 512MiB |
| 한 번의 요청 | `--cpu-count`, `--memory` | 각각 vCPU 개수와 MiB |

[Linux 설치와 예약 설정](https://docs.aws.amazon.com/enclaves/latest/user/nitro-enclave-cli-install.html) · [서울 리전에서 유형 조회하기](../environment.md#ec2)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　예약한 CPU와 메모리 → 동시에 실행할 수 있는 최대 개수

1. **Skydive에 요청** “이 실습에서 ‘예약한 CPU와 메모리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 02-1. 예약한 CPU와 메모리로 실행 개수를 계산합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `count=1 vcpu=2/4 memory=1024/3072 fit=True`인지 확인하세요. “**동시에 실행할 수 있는 최대 개수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 2개에 메모리는 얼마나 남나요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 02-1. 예약한 CPU와 메모리로 실행 개수를 계산합니다

세 번째 줄에서 분자가 분모를 넘는 항목을 찾아보세요. `fit`은 수량 계산 결과입니다.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 02
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
count=1 vcpu=2/4 memory=1024/3072 fit=True
count=2 vcpu=4/4 memory=2048/3072 fit=True
count=3 vcpu=6/4 memory=3072/3072 fit=False
```

세 번째 요청까지 더하면 CPU는 6개가 필요하고 예약량은 4개입니다. 메모리는 정확히 맞습니다. 이 모형은 이미지의 실제 최소 메모리, 코어 배치와 가용 페이지까지 판단하지 않습니다.

</details>

### LAB 02-2. 메모리만 늘려 보기

예약 메모리를 4,096MiB로 바꿔도 6이 4보다 크므로 결과는 같습니다. 반대로 CPU 6개, 메모리 3,072MiB를 예약할 수 있다면 이 계산에서 세 번째 작업까지 들어갑니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 부모당 최대 4개 | 서비스 한도 | 처리량이 더 필요하면 부모 분산 |
| 멀티스레딩을 켠 경우 | 코어 단위로 할당 | 짝수 vCPU를 주고 부모에 최소 2개 유지 |
| 멀티스레딩을 끈 경우 | 부모도 실행 자원 필요 | 부모에 최소 1개 유지 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 옵션을 켤 수 없음 | 지원하지 않는 크기 | 공식 지원표와 유형 조회 결과 확인 |
| 메모리 변경이 반영되지 않음 | 설정과 서비스 상태 불일치 | 할당 서비스 상태와 적용 시점 확인 |

## 확인 문제

<details markdown="1">
<summary>2개에 메모리는 얼마나 남나요?</summary>

1,024MiB입니다.

</details>

<details markdown="1">
<summary>4개까지 지원하면 늘 4개가 뜰까요?</summary>

각 요청의 CPU와 메모리 합계가 예약량에 들어가야 합니다.

</details>

<details markdown="1">
<summary>부모를 중지하면 어떻게 되나요?</summary>

엔클레이브도 종료됩니다. 다시 띄울 때 필요한 상태를 별도로 관리해야 합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [이미지 파일을 만들면 프로그램도 실행될까요? →](03-image.md)
