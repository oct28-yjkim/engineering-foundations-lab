# 11. 클라우드에서 백업이 늦을 때 무엇을 바꿀 수 있을까

[← GPU 통신과 저장](10-gpu.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [최종 과제 →](../assessment.md)

드디어 온프레미스에서 쓰던 백업 작업을 클라우드로 옮겼습니다. 같은 양을 보내는데 어떤 날은 오래 걸리고, 그때마다 같은 서버의 작은 요청도 느려집니다. CPU에는 여유가 있습니다. 더 비싼 디스크를 주문하면 해결될까요?

지난번에는 NIC의 큐와 디스크를 직접 골랐습니다. 클라우드에서 보이는 네트워크와 블록 장치 뒤에는 공급자가 관리하는 하드웨어도 있습니다. 이번에는 **직접 바꿀 수 있는 설정과 관측할 수 있는 한도**를 구분하고, 12주 동안 모은 증거로 한 가지 변경을 결정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SmartNIC | 일부 일을 자체 처리하는 통신 창구 | 패킷 전달 등의 기능을 하드웨어에서 처리할 수 있는 네트워크 카드 |
| DPU | 카드에 붙은 작은 컴퓨터 | 네트워크나 저장 장치 관련 작업을 서버의 CPU 대신 자체 프로세서와 전용 회로로 처리할 수 있는 장치 |
| AWS Nitro | EC2 서버의 전용 관리·입출력 장치와 시스템 | 전용 카드, 보안 칩, 하이퍼바이저 등으로 구성된 AWS 기반 기술 |
| ENA | 게스트에 보이는 네트워크 접점 | EC2의 Elastic Network Adapter |
| EBS | 인스턴스에 연결한 가상 디스크 | EC2에서 사용하는 네트워크 기반 블록 스토리지 |
| 누적 카운터 | 계속 올라가는 계량기 | 관측 구간 시작과 끝의 차이로 그동안의 건수를 읽는 값 |

## 2. 구조

**그림 11-1. 물리 구조: 두 환경에서 패킷 전달을 맡는 곳**

```mermaid
flowchart TB
    subgraph Private["직접 운영하는 서버의 한 예"]
        H["호스트 CPU"] --- B["BlueField DPU"]
        B --- S["내장 스위치"]
    end
    subgraph AWS["EC2 서버의 한 예"]
        C["고객의 계산 작업"] --- N["Nitro 카드"]
        N --- V["VPC 네트워크"]
        N --- E["EBS"]
    end
```

BlueField의 DPU 모드에서는 카드의 Arm 프로세서에서 가상 스위치를 운영하고 지원되는 규칙을 내장 스위치에 설치할 수 있습니다. EC2에서는 AWS가 Nitro 카드를 운영합니다. 고객은 게스트에 노출된 ENA와 NVMe 인터페이스를 통해 경로를 확인합니다. [BlueField 모드](https://docs.nvidia.com/doca/archive/doca-v2.2.1/modes-of-operation/index.html) · [AWS Nitro 구성](https://docs.aws.amazon.com/whitepapers/latest/security-design-of-aws-nitro-system/the-components-of-the-nitro-system.html)

**그림 11-2. 논리 구조: 파일 하나가 지나가는 세 관측점**

```mermaid
flowchart LR
    Disk["볼륨에서 읽기"] --> CPU["검사와 압축"]
    CPU --> Net["ENA로 보내기"]
    Net --> Peer["상대가 수신 완료"]
    Disk --> D["EBS 한도 지표"]
    CPU --> T["CPU 시간"]
    Net --> N["패킷과 대역폭 한도 카운터"]
```

NVMe라는 이름만 보고 로컬 디스크라 단정하기 어렵습니다. Nitro에서는 EBS와 인스턴스 스토리지가 모두 NVMe로 보일 수 있습니다. 백업 파일이 있는 마운트 지점과 실제 연결된 볼륨부터 맞춰 봅니다.

## 3. 동작 흐름

**그림 11-3. 동작 흐름: 같은 구간의 관측값 맞추기**

```mermaid
sequenceDiagram
    participant O as 관찰자
    participant G as 게스트
    participant M as 저장된 모니터링 기록
    O->>G: 시작 시각과 ENA 누적값 확인
    G->>G: 정해진 양의 백업 처리
    G-->>O: 수신 완료량과 종료 시각, ENA 누적값
    O->>M: 같은 구간의 EBS 한도 지표 확인
    M-->>O: 초과 여부 또는 관측 불가
    O->>O: 한 가지 가설만 골라 재실험
```

[ENA 카운터](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/monitoring-network-performance-ena.html)는 누적됩니다. [EC2의 EBS 한도 지표](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/viewing_metrics_with_cloudwatch.html)는 해당 분에 인스턴스 한도를 넘기려 했는지 0 또는 1로 표시합니다. 수집 방식이 다르니 해석도 다릅니다.

## 4. 기능 한눈에

| 값 | 읽는 방법 | 다음 질문 |
| --- | --- | --- |
| `pps_allowance_exceeded` | 양방향 초당 패킷 수 한도 때문에 대기하거나 드롭된 패킷의 증가량 | 같은 바이트를 지나치게 많은 패킷으로 보내고 있을까? |
| `bw_out_allowance_exceeded` | 송신 대역폭 한도와 관련된 패킷 증가량 | 다른 전송과 시간대가 겹쳤을까? |
| `InstanceEBSIOPSExceededCheck` | 해당 분에 인스턴스의 EBS IOPS 한도 초과를 시도했는지 | 요청 수와 블록 크기가 어떻게 바뀌었을까? |
| `InstanceEBSThroughputExceededCheck` | 해당 분에 인스턴스 EBS 처리량 한도 초과를 시도했는지 | 여러 볼륨이 같은 인스턴스 한도를 공유할까? |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　클라우드 자원 한도와 사용량 → 병목으로 의심한 계층의 근거

1. **Skydive에 요청** “이 실습에서 ‘클라우드 자원 한도와 사용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 11-1. 클라우드 계정 없이 원인 후보 좁히기’입니다.
3. **결과 확인** **병목으로 의심한 계층의 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** pps&#95;allowance&#95;exceeded가 640 늘었다면 모두 유실됐다고 말할 수 있을까요?

실행기 계획 · 출력 대조 2 / 기본 제외 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 11-1. 클라우드 계정 없이 원인 후보 좁히기

다음은 **가상의 연습 자료**입니다. 각 구간은 같은 길이이며 재시작 여부가 다른 경우를 포함합니다. 코드를 실행하기 전에 세 구간 중 어느 구간의 숫자를 버릴지 고릅니다.

```bash
python3 - <<'PY'
# 이름, ENA 패킷 한도 누적값(시작, 끝), EBS IOPS 및 처리량 한도 초과 여부
windows = [
    ("morning", 120, 120, 0, 1),
    ("noon",    120, 760, 0, 0),
    ("restart", 760,   4, 0, 0),
]
for name, start, end, iops, bandwidth in windows:
    if end < start:
        print(name, "discard counter-reset")
        continue
    print(name, "pps_delta", end - start, "ebs_iops", iops, "ebs_bw", bandwidth)
PY
```

<!-- lab: expect match=contains -->
```text
morning pps_delta 0 ebs_iops 0 ebs_bw 1
noon pps_delta 640 ebs_iops 0 ebs_bw 0
restart discard counter-reset
```

아침에는 인스턴스의 EBS 처리량 한도부터 조사합니다. 정오에는 패킷 수 한도 때문에 대기하거나 드롭된 패킷이 640개 늘었습니다. 이 숫자만으로 유실 건수를 확정할 수 없습니다. 마지막 구간은 누적값이 작아졌으니 기준값을 다시 수집합니다. 수집 시점 사이에 장치가 바뀌거나 재시작됐다면 값이 커졌어도 구간을 버립니다.

### LAB 11-2. 이미 보유한 Linux 게스트가 있는 경우

실습용 인스턴스의 기존 백업 시간표를 사용합니다. 새 자원을 만들지 않습니다. 장치 이름은 `ip -br link`와 백업 경로에서 확인한 값으로 바꾸세요. 명령은 기록을 읽기만 합니다.

<!-- lab: skip reason="이미 운영 중인 EC2 Linux 게스트의 관측 권한이 있는 경우만 수행" -->
```bash
dev=ens5
ethtool -i "$dev"
findmnt -T "$HOME"
lsblk -o NAME,MODEL,SIZE,MOUNTPOINTS
date -u +%FT%TZ
ethtool -S "$dev" | grep -E '(pps|bw_in|bw_out)_allowance_exceeded'
```

백업 전후로 같은 명령을 실행합니다. `$HOME` 대신 실제 백업 원본 경로를 지정하세요. ENA 드라이버나 지표가 보이지 않으면 미관측으로 표시합니다. 같은 UTC 구간의 기존 CloudWatch 기록에서 위 두 EBS 지표를 분 단위로 읽고, 별도로 해당 볼륨 한도도 확인합니다. 여러 인터페이스가 있다면 관찰한 인터페이스를 기록합니다.

### LAB 11-3. 도입 여부를 결정하기

[수집된 비교 자료](../labs/validation.md)에서 CPU 배치, 파일 읽기, 검사 연산 중 하나를 고릅니다. 직접 실행할 수 있다면 [실습 안내](../labs/README.md)에 따라 새 자료도 얻으세요. **같은 양의 올바른 작업을 처리했는지** 확인한 뒤 [도입 판단서](../assessment.md)를 채웁니다.

직접 관리하는 서버의 경우에는 같은 규칙·패킷 크기·연결 수에서 소프트웨어 전달과 하드웨어로 처리된 전달을 비교합니다. 장치 측 규칙 적중량, 호스트와 DPU 사용률, 새 연결과 기존 연결의 지연을 함께 요청하세요. EC2에서는 인스턴스 안에서 Nitro를 켰다 끄는 실험을 설계할 수 없습니다. 기존 사양에서 백업 동시성을 한 단계만 바꿔 관측하는 편이 검증하기 쉽습니다.

[CPU 배치 실측표](../labs/validation.md)의 중앙값으로 두 조건을 따로 판정합니다. 이번 예시의 목표는 완료 시간 180ms 이내와 합산 CPU 시간 10% 이상 절감입니다.

```bash
python3 - <<'PY'
before_ms, after_ms = 249.660, 125.797
before_cpu, after_cpu = 0.249505, 0.251361
print(f"elapsed reduction = {100 * (1-after_ms/before_ms):.1f}%")
print("deadline met =", after_ms <= 180)
print("CPU target met =", after_cpu <= before_cpu * .90)
PY
```

<!-- lab: expect match=exact -->
```text
elapsed reduction = 49.6%
deadline met = True
CPU target met = False
```

마감 시간을 앞당기는 데는 유효하지만 이 측정으로 CPU 비용 절감을 주장할 수 없습니다. 목표 시간을 120ms로 줄여 판단이 어떻게 달라지는지 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한도 지표 값이 0 | 해당 한도 외에도 볼륨·상대 서버 등에서 병목 가능 | 같은 시간의 볼륨·수신 측 지표 확인 |
| 지표 누락 | 드라이버 버전·인스턴스 종류에 따라 지원 범위가 다름 | 미관측으로 분리하고 지원 조건 확인 |
| 인스턴스 유형 변경 | CPU, 메모리, 네트워크, EBS 한도가 함께 달라질 수 있음 | 여러 변수가 바뀌었다고 기록하고 단일 가속 효과 추정 보류 |

## 7. 문제 해결

| 증상 | 가능성 | 확인 |
| --- | --- | --- |
| 백업 기록과 한도 초과 시점이 다름 | 현지 시각과 UTC 혼용 | `date -u`와 그래프 시간대 |
| 카운터가 감소함 | 재시작·드라이버 초기화 | `uptime`과 직전 장치 이벤트 확인 후 같은 구간 재수집 |
| CPU가 절약됐지만 요금이 같음 | 같은 인스턴스를 같은 시간 동안 사용 | 실제로 줄인 사용 시간과 필요한 용량 대조 |

## 확인 문제

1. `pps_allowance_exceeded`가 640 늘었다면 모두 유실됐다고 말할 수 있을까요?
2. 인스턴스의 EBS 한도 지표가 0인데도 읽기가 느릴 수 있을까요?
3. 12주 동안 바꾼 설정을 하나만 남긴다면 무엇을 증거로 내겠습니까?

<details>
<summary>해설</summary>

1. 대기한 패킷도 포함합니다. 수신 완료 건수나 재전송 기록을 별도로 봅니다.
2. 볼륨 자체의 한도, 읽기 패턴과 애플리케이션 대기도 확인해야 합니다.
3. 목표 지표, 입력과 정답의 일치, 실제 사용 경로, 반복 결과와 부작용, 원복 확인을 함께 제시합니다. 결론이 보류여도 이유와 다음 검사가 구체적이면 됩니다.

</details>

같은 문제를 이어서 살펴보려면 [OpenStack의 가상화 환경](../../../provisioning/openstack/README.md) 또는 [AWS 관리형 인프라](../../../managed-cloud/aws/README.md)로 이동하세요.
