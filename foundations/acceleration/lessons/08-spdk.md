# 08. 백업이 끝났는데 스토리지 서버의 CPU가 계속 바쁘다면

[← 07 비동기 I/O](07-io.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [09 전용 가속기 →](09-accelerators.md)

새벽 두 시에 백업이 끝났습니다. 백업 파드가 읽은 바이트는 더 늘지 않는데, 볼륨을 제공하는 서버에서는 `spdk_tgt`라는 프로세스가 CPU 두 개를 계속 씁니다. 작업이 멈추지 않은 걸까요?

이 서버는 새 요청이 왔는지 스스로 반복해서 확인하도록 구성됐을 수 있습니다. 지난주에는 프로그램이 읽기를 **요청하는 방식**을 바꿨습니다. 9주 차에는 받는 쪽에서 완료를 **기다리는 방식**을 비교합니다. 이 차이를 알면 한밤중 CPU 사용률만으로 장애를 판단하는 실수를 줄일 수 있습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SPDK | 창구를 직접 운영하는 담당자 | 사용자 공간에서 NVMe 드라이버와 저장장치 서비스를 구현하는 라이브러리 모음 |
| 폴링 | 호출 번호를 계속 들여다보기 | 작업이 끝났는지 알아보기 위해 CPU가 대기열을 반복해서 확인하는 방식 |
| 인터럽트 | 번호가 불리면 다시 일하기 | 장치 등의 알림을 계기로 CPU가 처리를 재개하는 방식 |
| Longhorn V2 | 여러 서버의 저장 공간을 묶어 제공하는 서비스 | SPDK를 사용하는 Kubernetes용 Longhorn 블록 스토리지 엔진 |
| PVC | 파드가 신청한 저장 공간 | Kubernetes에서 지속적으로 쓸 볼륨을 요청하는 객체 |
| NVMe-oF | 다른 건물에 있는 창구로 신청서 보내기 | 네트워크를 통해 NVMe 명령을 전달하는 규격. 전송 방식에는 TCP와 RDMA가 있음 |
| RDMA | 상대가 지정한 수령 장소로 직접 전달 | 지원하는 네트워크 장치가 등록된 메모리 사이에서 데이터를 옮기는 기능 |

## 2. 구조

**그림 8-1. 물리 구조: 저장장치가 별도 서버에 있는 예**

```mermaid
flowchart LR
    A["서버 A · 백업 파드"] --> NA["NIC A"]
    NA <-->|"네트워크"| NB["NIC B"]
    NB --> B["서버 B · 스토리지 엔진용 CPU"]
    B --> D["NVMe SSD"]
```

한 파드가 파일을 읽는 동안 두 서버 모두 CPU를 씁니다. 파드의 CPU만 기록하면 스토리지 서버에서 줄거나 늘어난 비용을 놓칩니다. 실제 Longhorn은 엔진과 복제본이 여러 노드에 흩어질 수 있으므로 각 구성 요소가 놓인 노드부터 적습니다.

**그림 8-2. 논리 구조: 요청 경로와 완료 처리의 두 선택지**

```mermaid
flowchart TB
    P["백업 파드 · 파일 읽기"] --> V["마운트한 볼륨"]
    V --> E["Longhorn V2 · SPDK"]
    E --> A["A · 완료 큐를 반복 확인"]
    E --> B["B · 완료 이벤트를 기다림"]
    A --> R["완료된 요청 반환"]
    B --> R
```

SPDK가 NVMe 장치를 직접 제어하는 구성에서는 사용자 공간 드라이버가 장치 큐를 다룹니다. 가상 디스크나 다른 백엔드를 쓰는 경우도 있으므로 `spdk_tgt`라는 프로세스 이름만 보고 물리 NVMe의 연결 방식까지 확정할 수는 없습니다. [SPDK 사용자 공간 드라이버](https://spdk.io/doc/userspace.html) · [Longhorn 장치 요구사항](https://longhorn.io/docs/1.13.0/deploy/install/)

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 스토리지 엔진이 완료를 알아차리는 순간**

```mermaid
sequenceDiagram
    participant P as 백업 파드
    participant E as 스토리지 엔진
    participant D as 저장장치
    P->>E: 읽기 요청
    E->>D: 읽기 제출
    alt 폴링
        loop 대기 중
            E->>E: 완료 큐 확인
        end
        D-->>E: 완료 정보 기록
    else 인터럽트
        E->>E: 이벤트 대기
        D-->>E: 완료 정보 기록 및 알림
    end
    E-->>P: 읽기 결과 반환
```

폴링은 다음 요청이 곧 도착하면 유리할 수 있지만 한동안 대기할 때도 코어를 씁니다. Longhorn 1.13.0의 인터럽트 모드는 완료 이벤트를 기다리는 동안 CPU 사용량을 줄입니다. 일부 관리 작업은 주기적으로 계속됩니다. 두 모드에 동일한 코어를 배정해야 **소비한 CPU 시간**과 **예약한 CPU 수**를 따로 비교할 수 있습니다. [Longhorn 인터럽트 모드](https://longhorn.io/docs/1.13.0/advanced-resources/v2-data-engine/interrupt-mode/)

## 4. 기능 한눈에

| 확인할 층 | 읽을 값 | 의미 |
| --- | --- | --- |
| Linux 클라이언트 | `/sys/class/nvme/nvme*/transport` | 커널에 보이는 컨트롤러의 연결 방식 |
| Kubernetes | `kubectl get pods -o wide` | 실험 파드와 스토리지 구성 요소의 실행 노드 |
| Longhorn V2 | `data-engine-interrupt-mode-enabled` | 1.13.0에서 V2의 기본값 `false`는 폴링 |
| 스토리지 서버 | `pidstat -t -p PID 1 30` | 지정한 엔진의 스레드별 CPU 사용률을 1초마다 30회 수집 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　백업 종료 직후의 저장 장치 활동 → 남은 쓰기와 작업 완료 시점

1. **Skydive에 요청** “이 실습에서 ‘백업 종료 직후의 저장 장치 활동’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 8-1. 지금 읽고 있는 디스크의 범위 확인’입니다.
3. **결과 확인** **남은 쓰기와 작업 완료 시점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 폴링 모드에서 CPU가 높을 때 실제 I/O 부하도 높은지 무엇으로 확인할까요?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 3 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 8-1. 지금 읽고 있는 디스크의 범위 확인

일반 Linux 또는 WSL2에서도 시작할 수 있습니다. [환경 준비](../environment.md) 후 지난주 테스트 파일을 만들었던 위치를 확인합니다.

```bash
findmnt -T "$HOME" -o TARGET,SOURCE,FSTYPE
lsblk -o NAME,TYPE,PKNAME,TRAN,SIZE,MOUNTPOINTS
(
    seen=0
    for f in /sys/class/nvme/nvme*/transport; do
        test -r "$f" || continue
        printf '%s %s\n' "$f" "$(cat "$f")"
        seen=1
    done
    if [ "$seen" = 0 ]; then echo "no visible NVMe controller"; fi
)
```

`pcie`는 PCIe, `tcp`와 `rdma`는 네트워크 전송 경로를 나타냅니다. 마운트 원본과 상위 장치를 따라가서 **해당 파일이 사용하는 컨트롤러**를 고르세요. 출력이 없다면 게스트에 보이는 정보의 한계입니다. 사용자 공간 드라이버가 맡은 장치도 커널 목록에서 빠질 수 있습니다.

**클러스터가 없을 때의 계산 문제.** 아래 가상 기록에서 허용한 p99는 1 ms입니다. 두 모드에 코어 2개씩을 배정했고, 같은 양을 읽었습니다.

| 모드 | 30초 유휴 구간 엔진 CPU 시간 | 초당 읽기 건수 | 완료 지연 p99 |
| --- | ---: | ---: | ---: |
| A | 59 CPU초 | 80,000 | 720 µs |
| B | 3 CPU초 | 78,000 | 870 µs |

B에서 유휴 시간 동안 줄어든 CPU 사용량은 평균 `(59−3) / 30 ≈ 1.87`코어에 해당합니다. 두 모드 모두 지연 목표를 지켰습니다. 하루에 백업이 한 번만 있다면 B를 검토할 이유가 생깁니다. 다만 스케줄러가 다른 파드에 줄 수 있는 CPU가 1.87개 늘었다는 뜻으로 해석하면 안 됩니다. 예약은 그대로입니다.

### LAB 8-2. 별도 Longhorn 1.13.0 클러스터에서 폴링과 인터럽트 비교

다른 업무가 없는 전용 클러스터에서만 진행합니다. 이 설정은 **클러스터의 모든 V2 볼륨**에 영향을 줍니다. 모드 변경 전 V2 볼륨이 하나라도 연결되어 있으면 멈춥니다. 실습 대상 외의 볼륨을 분리하지 않습니다. [공식 설정과 제한](https://longhorn.io/docs/1.13.0/references/settings/)

준비물은 [V2 전용 스토리지 클래스와 PVC](https://longhorn.io/docs/1.13.0/nodes-and-volumes/volumes/create-volumes/), 해당 PVC를 `/bench`에 연결한 테스트 파드 하나입니다. 파드에 fio 3.x와 일반 셸을 준비합니다. `/bench/input.bin`에는 64 MiB 이상인 비민감 실습용 일반 파일을 준비합니다. 예시는 `efl-lab` 네임스페이스의 `reader` 파드입니다.

<!-- lab: skip reason="별도 Longhorn V2 클러스터 및 읽기 전용 관측 권한 필요" -->
```bash
kubectl config current-context
kubectl -n longhorn-system get settings.longhorn.io data-engine-interrupt-mode-enabled -o yaml
kubectl -n longhorn-system get volumes.longhorn.io \
    -o custom-columns='NAME:.metadata.name,ENGINE:.spec.dataEngine,STATE:.status.state,HEALTH:.status.robustness'
kubectl -n longhorn-system get pods -o wide
kubectl -n efl-lab get pods,pvc -o wide
```

1. 원래 설정값, 엔진과 복제본 위치, 코어 배정, 파드 노드, PVC를 기록합니다. 관리 화면에서 시작 모드와 실험용 볼륨의 정상 상태를 확인합니다.
2. 엔진 노드에서 `pgrep -a -x spdk_tgt`로 실험용 엔진 PID를 확인합니다. 파드가 읽지 않는 30초 동안 `pidstat -t -p PID 1 30`으로 CPU를 측정합니다. PID는 실제 번호로 바꿉니다. 여러 엔진이 보이면 실험 대상과 대응할 때까지 기다립니다.
3. 아래 읽기를 한 번 예열한 뒤 다섯 번 반복합니다. 매번 JSON을 따로 보관하고 `read.iops`, `read.clat_ns.percentile`의 99% 값과 오류 코드를 기록합니다. 필요하면 같은 읽기 구간에 엔진 CPU를 따로 기록합니다.
4. 테스트 파드만 종료하고 PVC를 유지합니다. **모든 V2 볼륨이 분리됨**을 확인한 뒤 관리자와 함께 Longhorn 설정 화면의 `Data Engine Interrupt Mode Enabled`만 전환합니다. 엔진이 새 설정으로 준비되면 같은 파드와 PVC를 다시 연결합니다. PID와 노드, 모드, 복제본 정상 여부를 다시 확인하고 2~3을 반복합니다.
5. 분리 조건을 다시 확인해 원래 설정으로 복구합니다. 같은 파일을 다시 읽고 해시와 엔진 상태를 확인합니다. 복제본 재구성이나 노드 이동이 있었다면 해당 결과를 분리하고 실험을 다시 계획합니다.

<!-- lab: skip reason="실습자 전용 V2 볼륨이 연결된 reader 파드에서만 수동 실행" -->
```bash
kubectl -n efl-lab exec reader -- sh -ec '
    test -f /bench/input.bin
    test "$(stat -c %s /bench/input.bin)" -ge 67108864
    sha256sum /bench/input.bin >&2
    exec timeout 120s fio --readonly --output-format=json --name=v2read \
      --filename=/bench/input.bin --allow_file_create=0 --ioengine=libaio \
      --rw=randread --bs=4096 --size=67108864 --iodepth=16 --numjobs=1 \
      --randrepeat=1 --randseed=32081 --direct=1 --percentile_list=99
'
```

### LAB 8-3. 다른 서버의 NVMe를 읽을 때

별도의 [SPDK NVMe-oF 대상 서버](https://spdk.io/doc/nvmf)에서 같은 읽기 전용 데이터가 NVMe/TCP와 NVMe/RDMA로 제공된다면, 한 번에 한 경로씩만 연결한 실습 호스트에서 8-1을 반복합니다. 같은 파일의 해시를 확인하고 8-2의 fio 조건으로 두 경로를 비교합니다. 클라이언트와 대상 서버 양쪽의 CPU 시간, 지연, 오류를 함께 남깁니다. 두 장치에 동일한 쓰기 가능 파일시스템을 동시에 마운트하지 않습니다.

이 실험에서 바꾼 변수는 **서버 사이의 전송 방식**입니다. 8-2에서 바꾼 **완료 처리 방식**은 고정합니다. SPDK가 RDMA를 지원한다는 사실만으로 Longhorn의 실험 경로가 RDMA였다고 볼 수 없습니다.

실습 호스트에서 각 경로를 읽기 전용으로 마운트한 뒤 한 경로씩 실행합니다. 첫 번째 실행에서 `tcp`를 입력하고, 연결을 전환한 뒤 두 번째에는 `rdma`를 입력합니다.

<!-- lab: skip reason="실제 NVMe-oF 연결과 전용 읽기 파일 필요" -->
```bash
(
  set -eu
  read -rp '현재 연결 경로 (tcp/rdma) > ' path
  case "$path" in tcp|rdma) ;; *) exit 1 ;; esac
  nvme list-subsys
  test -f /bench/input.bin && test "$(stat -c %s /bench/input.bin)" -ge 67108864 || exit 1
  sha256sum /bench/input.bin > "$path.sha256"
  timeout 120s fio --readonly --output-format=json --name=v2read \
    --filename=/bench/input.bin --allow_file_create=0 --ioengine=libaio \
    --rw=randread --bs=4096 --size=67108864 --iodepth=16 --numjobs=1 \
    --randrepeat=1 --randseed=32081 --direct=1 --percentile_list=99 > "$path.json"
  jq '.jobs[] | [.error,.read.io_bytes,.read.iops,.read.clat_ns.percentile]' "$path.json"
)
```

`nvme list-subsys`에 표시된 전송 방식과 입력한 이름을 대조하세요. 두 결과가 준비되면 `cmp tcp.sha256 rdma.sha256`이 성공하고 두 실행 모두 오류 0, 읽은 양 67,108,864바이트일 때만 IOPS와 p99 완료 지연을 비교합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 실습용 볼륨이 없음 | 기존 NVMe를 드라이버에서 분리하면 접근이 끊길 수 있음 | 장치 바인딩은 유지하고 8-1과 계산 문제로 진행 |
| V2 모드가 클러스터 전체에 적용 | 다른 볼륨에도 영향 | 업무와 분리된 실습 클러스터에서 분리 상태를 먼저 확인 |
| 유휴 CPU 사용량이 낮아짐 | 코어 예약량은 그대로일 수 있음 | 엔진의 CPU 사용량과 Kubernetes의 리소스 요청량을 각각 기록 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인과 복구 |
| --- | --- | --- |
| 인터럽트 설정 변경이 거절됨 | 연결된 V2 볼륨 존재 | `kubectl -n longhorn-system get volumes.longhorn.io`로 확인하고 중단 |
| 설정은 바뀌었는데 유휴 CPU가 그대로 | 기존 엔진이 남아 있거나 백그라운드 복제 중 | 엔진 PID와 볼륨 상태를 확인하고 같은 유휴 구간을 다시 측정 |
| B에서만 p99가 크게 증가 | 경로 변경, 복제본 복구, CPU 경쟁 | 노드·해시·복제본 상태를 대조하고 원래 모드로 복구한 뒤 재측정 |

## 확인 문제

1. 폴링 모드에서 CPU가 높을 때 실제 I/O 부하도 높은지 무엇으로 확인할까요?
2. CPU 소모가 줄었다는 사실만으로 예약 코어를 줄여도 될까요?
3. 폴링과 네트워크 전송 방식을 동시에 바꿨다면 어떤 비교를 추가해야 할까요?

<details>
<summary>해설</summary>

1. 같은 시간대에 완료된 I/O 수와 읽기 바이트를 확인합니다.
2. 부하가 몰릴 때의 지연 시간과 엔진이 필요로 하는 CPU 수를 다시 검증해야 합니다.
3. 전송 방식을 고정한 모드 비교와 모드를 고정한 전송 비교를 따로 수행합니다.

</details>

파일 읽기가 빨라진 뒤에도 CPU가 바쁘다면 압축과 복사에 쓴 시간을 살펴봅시다. [다음 강의](09-accelerators.md)에서 이 작업을 하드웨어에 맡깁니다. [실습 모음](../labs/README.md)
