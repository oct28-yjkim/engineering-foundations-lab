# 10. GPU가 기다리는 시간은 통신일까, 파일 읽기일까?

[← 09 전용 가속기](09-accelerators.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [11 클라우드와 도입 판단 →](11-cloud.md)

학습 서버를 한 대에서 두 대로 늘렸습니다. 처리하는 데이터는 늘었지만 기대한 만큼 빨라지지 않았습니다. 게다가 학습을 중단했다가 다시 시작할 때면 몇 분씩 GPU 사용률이 낮습니다. 둘 다 GPU가 쉬는 모습으로 보이지만, 그래프에서 **언제 쉬는지**를 보면 이야기가 달라집니다.

매번 계산이 끝날 때마다 멈춘다면 다른 서버와 결과를 합치는 시간부터 확인합니다. 재시작할 때 길게 멈춘다면 이전 학습 상태를 담은 파일이 GPU까지 오는 시간을 확인합니다. 11주 차에는 두 경로를 분리하고, 중간에 호스트 메모리를 거치는 비용이 실제로 줄었는지 검증합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 학습 스텝 | 연습 문제 한 묶음을 풀고 풀이법 수정 | 한 차례 모델을 업데이트하는 작업 단위 |
| AllReduce | 모두의 계산 결과를 합쳐 각자 받아 가기 | 여러 GPU의 값을 같은 위치끼리 더하는 등의 연산을 한 뒤 모든 GPU가 그 결과를 공유하는 방식 |
| NCCL | 여러 GPU가 계산 결과를 주고받는 절차 | GPU 간 집단 통신을 지원하는 NVIDIA 라이브러리 |
| 체크포인트 | 중간 저장 파일 | 재시작에 필요한 모델 가중치, 최적화 상태 등을 저장한 자료 |
| GPUDirect RDMA | 네트워크에서 작업대까지 직접 전달 | 지원되는 NIC와 GPU 메모리 사이의 직접 전송 경로 |
| GPUDirect Storage, GDS | 보관소에서 작업대까지 직접 전달 | 지원되는 스토리지와 GPU 메모리 사이에서 호스트 임시 버퍼를 생략하는 경로 |

## 2. 구조

**그림 10-1. 물리 구조: 두 서버의 GPU, NIC와 저장장치**

```mermaid
flowchart LR
    S["저장장치"] <-->|"파일 읽기·쓰기"| A["GPU A"]
    A <-->|"PCIe"| N1["NIC A"]
    N1 <-->|"서버 간 네트워크"| N2["NIC B"]
    N2 <-->|"PCIe"| B["GPU B"]
```

선은 데이터의 출발지와 도착지를 나타냅니다. 실제로는 중간에 PCIe 스위치와 호스트 메모리 등이 놓일 수 있습니다. NUMA 과정에서 CPU와 NIC의 위치를 확인했듯이 이제는 GPU와 NIC 사이의 거리도 봅니다.

**그림 10-2. 논리 구조: 같은 증상을 실행 시점별로 구분**

```mermaid
flowchart TB
    W["GPU 사용률이 낮은 구간"] --> C["매 스텝의 동기화"]
    W --> F["재시작 시 체크포인트 읽기"]
    C --> N["NCCL 통신 시간과 실제 전송 경로"]
    F --> D["파일 읽기와 GPU 복원 완료 시간"]
```

## 3. 동작 흐름

**그림 10-3. 동작 흐름: 처음 한 번의 복원과 반복되는 통신**

```mermaid
sequenceDiagram
    participant S as 체크포인트 저장소
    participant A as 서버 A의 GPU
    participant B as 서버 B의 GPU
    S-->>A: 학습 상태 복원
    S-->>B: 학습 상태 복원
    loop 학습 스텝
        A->>A: 입력 처리와 계산
        B->>B: 입력 처리와 계산
        A->>B: 결과 교환
        B-->>A: 합산 결과 공유
        A->>A: 가중치 업데이트
        B->>B: 가중치 업데이트
    end
```

실제 학습에서는 계산을 진행하면서 일부 결과를 먼저 교환하기도 합니다. 통신이 5 ms 빨라져도 그 5 ms 동안 다른 계산이 계속되고 있었다면 한 스텝의 시간은 거의 같을 수 있습니다. 그래서 통신 도구의 수치와 학습 시간표를 함께 읽습니다. [NCCL과 집단 통신](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/nccl.html)

## 4. 기능 한눈에

| 질문 | 도구와 판단 기준 |
| --- | --- |
| GPU와 NIC가 얼마나 가까운가? | 양쪽의 `nvidia-smi topo -m`에서 실험 대상 GPU와 RDMA NIC 쌍의 관계를 기록 |
| 어떤 경로로 GPU끼리 통신했는가? | `NCCL_DEBUG=INFO`의 네트워크·토폴로지 로그에서 실제 NIC와 GPU Direct 사용 확인 |
| 집단 통신은 얼마나 걸리는가? | `all_reduce_perf`의 같은 메시지 크기와 같은 버퍼 방식에서 `time`, `algbw`, `busbw`, 오류 수 비교 |
| 파일과 GPU 사이를 직접 옮겼는가? | `gdscheck -p`로 지원 여부, `gdsio`와 cuFile 로그·통계로 실행 경로 확인 |
| 사용자에게도 빨라졌는가? | 스텝당 시간, 실제 처리한 샘플 수/초, 재시작부터 첫 정상 스텝까지의 시간 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　입력 공급과 GPU 계산의 순서 → 가속기가 쉬는 구간과 해당 시점의 CPU 작업

1. **Skydive에 요청** “이 실습에서 ‘입력 공급과 GPU 계산의 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 10-1. GPU 없이 먼저 병목 고르기’입니다.
3. **결과 확인** **가속기가 쉬는 구간과 해당 시점의 CPU 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 학습을 10,000스텝 수행한다면 예시의 두 개선 중 어느 쪽이 더 유리할까요?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 3 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 10-1. GPU 없이 먼저 병목 고르기

다음은 실제 측정과 구분한 **계산용 예시**입니다. 재시작 후 1,000스텝을 수행합니다. 통신 중 계산과 겹쳐 가려진 시간은 제외했습니다.

| 구간 | 기존 | 통신 개선만 적용 | 파일 복원 개선만 적용 |
| --- | ---: | ---: | ---: |
| 시작할 때 한 번만 드는 복원 시간 | 20초 | 20초 | 8초 |
| 스텝마다 드는 계산 시간 | 80 ms | 80 ms | 80 ms |
| 스텝마다 계산이 멈춰 기다린 통신 시간 | 20 ms | 10 ms | 20 ms |

`전체 초 = 복원 초 + 스텝 수 × (계산 ms + 통신 대기 ms) / 1000`으로 계산합니다. 1,000스텝이면 각각 120초, 110초, 108초입니다. 10,000스텝에서는 순위가 바뀔까요?

```bash
python3 - <<'PY'
def seconds(steps, restore_s, wait_ms):
    return restore_s + steps * (80 + wait_ms) / 1000

for n in (1000, 1200, 10000):
    print(n, "steps", "base_s", seconds(n, 20, 20),
          "network_s", seconds(n, 20, 10), "storage_s", seconds(n, 8, 20))
assert seconds(1200, 20, 10) == seconds(1200, 8, 20)
PY
```

두 방법의 절감 시간이 같아지는 지점은 절약하는 복원 시간 12초를 스텝당 절약 시간 0.01초로 나눈 **1,200스텝**입니다. 짧은 작업을 자주 다시 띄우는 팀과 학습을 길게 돌리는 팀의 선택이 달라집니다. 이 계산으로 실제 장치의 속도를 추정할 수는 없습니다.

### LAB 10-2. GPU 두 대로 서버 간 통신 측정

[환경 준비](../environment.md) 후 사용 허가를 받은 실습 노드 두 대를 사용합니다. 각 노드에 GPU 한 대만 실습용으로 노출하고, RDMA NIC 한 개와 해당 GPU가 같은 PCIe 스위치에 연결된 `PIX` 구성을 고릅니다. 아래 실습은 이 배치를 전제로 합니다. 다른 배치라면 자신의 토폴로지를 적고 지원 조건을 먼저 검토합니다. [GPU와 NIC 연결 확인](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/gpu_troubleshooting.html)

<!-- lab: skip reason="두 실습 노드에서 각자 GPU와 RDMA NIC를 확인" -->
```bash
nvidia-smi -L
nvidia-smi topo -m
rdma link show
```

두 노드에서 같은 NCCL 및 Open MPI와 MPI 지원으로 빌드한 [nccl-tests](https://github.com/NVIDIA/nccl-tests)를 준비합니다. 노드 간 실행이 이미 가능한 실습 계정을 사용합니다. `HOST_A`, `HOST_B`에 할당된 두 노드 이름을, `ALL_REDUCE`에 양쪽에 동일한 `all_reduce_perf` 절대경로를 지정합니다. 코드는 GPU Direct를 끈 `LOC`와 같은 PCIe 스위치에서 허용하는 `PIX`를 비교합니다. 네트워크를 통한 통신은 두 조건 모두 유지합니다.

<!-- lab: skip reason="예약된 GPU 두 대와 MPI 환경에서만 직접 실행" paid tier=gpu -->
```bash
(
    set -euo pipefail
    : "${HOST_A:?첫 실습 노드}" "${HOST_B:?두 번째 실습 노드}" "${ALL_REDUCE:?실행 파일 경로}"
    test "$HOST_A" != "$HOST_B"
    test -x "$ALL_REDUCE"
    logs=$(mktemp -d)
    printf 'logs=%s\n' "$logs"
    for mode in LOC PIX PIX LOC; do
        log=$(mktemp "$logs/$mode.XXXXXX")
        timeout 120s mpirun -np 2 --host "$HOST_A:1,$HOST_B:1" \
            --map-by ppr:1:node env NCCL_DEBUG=INFO \
            NCCL_DEBUG_SUBSYS=INIT,NET,GRAPH NCCL_NET_GDR_C2C=0 \
            NCCL_NET_GDR_LEVEL="$mode" "$ALL_REDUCE" \
            -b 8M -e 128M -f 2 -g 1 -w 5 -n 20 -c 1 2>&1 | tee "$log"
    done
)
```

1. 매 로그에서 참여 노드 둘과 각각의 GPU, 네트워크 장치가 같은지 확인합니다. `LOC`는 GPU Direct RDMA를 제한하고 `PIX`는 허용합니다. 둘 다 같은 RDMA 전송 계층을 썼고 두 번째에서 직접 전송된 증거가 있어야 비교할 수 있습니다. `NCCL_NET_GDR_C2C=0`은 특정 CPU 연결에서 거리 설정을 덮어쓰는 예외를 통제합니다. [NCCL 환경 변수](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html)
2. 결과 오류 수가 모두 0인지 확인합니다. 128 MiB 행에서 별도 입력·출력 버퍼 방식끼리 시간을 대조합니다. `busbw`는 집단 통신의 특성을 반영한 환산 대역폭입니다. NIC의 실제 패킷 카운터와 구분합니다.
3. 이 네 번은 순서에 따른 차이를 점검하는 짧은 비교입니다. 자원 예산이 충분하면 같은 묶음을 총 세 번 측정해 조건별 여섯 회의 중앙값과 범위를 적습니다. 실제 학습의 스텝 시간도 같은 배치 크기에서 별도로 측정합니다.

### LAB 10-3. 한 GPU에서 파일을 읽어 복원 경로 비교

GDS 지원 GPU 한 대와 파일시스템, `gdscheck`, `gdsio`가 준비된 실습 서버에서 진행합니다. `GDS_DIR`에는 여유 공간 512 MiB 이상인 실습용 마운트 디렉터리를 지정합니다. [NVIDIA 도구 설명](https://docs.nvidia.com/gpudirect-storage/configuration-guide/benchmarking-gpudirect-storage.html)에서 `-x 2`와 `-x 0`이 모두 GPU에 데이터를 전달하는지 확인합니다. `-x 1`은 CPU에서 끝나므로 비교 대상에서 제외합니다.

<!-- lab: skip reason="전용 실습 GPU와 GDS 파일시스템에서만 직접 실행" paid tier=gpu -->
```bash
(
    set -euo pipefail
    : "${GDS_DIR:?실습용 파일시스템 디렉터리}"
    test -d "$GDS_DIR"
    gdscheck -p
    scratch=$(mktemp -d "$GDS_DIR/gds-lab.XXXXXXXX")
    file="$scratch/checkpoint.bin"
    trap 'rm -f -- "$file"; rmdir -- "$scratch"' EXIT
    dd if=/dev/urandom of="$file" bs=1M count=256 conv=fsync status=none
    before=$(sha256sum "$file")
    for mode in 2 0 0 2; do
        printf 'mode=%s\n' "$mode"
        timeout 120s gdsio -f "$file" -d 0 -w 1 -s 256M -i 1M -I 0 -x "$mode"
    done
    test "$(sha256sum "$file")" = "$before"
    printf 'source_sha256=unchanged\n'
)
```

입력 파일과 GPU 0, 스레드 한 개, 요청 크기 1 MiB를 고정합니다. 읽은 바이트와 처리량, 지연 시간을 적습니다. 해시 확인은 **원본 파일이 그대로인지** 검사합니다. 실제 모델 복원까지 검증하려면 로드한 텐서가 기준값과 같은지도 확인합니다.

cuFile 로그에서 `cufile IO mode: POSIX`가 보이면 [호환 모드와 우회 조건](https://docs.nvidia.com/gpudirect-storage/troubleshooting-guide/advanced-troubleshooting.html)을 확인합니다. `-x 0`을 선택했어도 호환 경로에서 실행될 수 있습니다. 직접 전송을 확인할 로그나 통계가 없다면 결과를 ‘경로 미확인’으로 남깁니다. 실제 체크포인트 연결은 [PyTorch의 프로토타입 예제](https://docs.pytorch.org/tutorials/unstable/gpu_direct_storage.html)를 참고합니다.

**정리.** 테스트 파일은 종료 시 삭제됩니다. MPI 설정은 자식 프로세스에만 적용했습니다. 시간 초과가 나면 두 노드에서 해당 실험 작업이 종료됐는지 확인하고 할당을 반납합니다. 로그는 보관 후 실험 전용으로 생성한 폴더만 정리합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 단일 서버의 GPU 두 대 | 서버 간 NIC를 거치지 않을 수 있음 | 10-2는 각각 다른 노드에 한 프로세스씩 배치 |
| GDS 실험은 파일 읽기만 포함 | 역직렬화와 학습 재개 시간이 빠져 있음 | 전체 복원 시간과 전송 시간 따로 측정 |
| GPU 임대료와 사용 할당 | 측정 내내 GPU 자원이 점유됨 | 예약 시간과 허용 비용을 먼저 정하고 부족하면 10-1로 진행 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| 두 통신 조건 모두 소켓 사용 | RDMA 장치·드라이버 연결 문제 | `rdma link show`와 NCCL 네트워크 로그 대조. 관리자와 지원 조건을 확인한 후 양쪽 재측정 |
| GPU Direct 사용 여부가 불분명 | GPU와 NIC의 거리, 드라이버 지원, 플러그인 경로 | `nvidia-smi topo -m` 결과와 실제 선택된 NIC를 맞추고 근거가 없으면 판정 보류 |
| GDS 실행은 성공했지만 차이가 작음 | 호환 모드 또는 디스크 자체의 한계 | cuFile 통계와 디스크 대역폭 대조. 원래 파일 읽기 방식으로 복원 결과 재확인 |

## 확인 문제

1. 학습을 10,000스텝 수행한다면 예시의 두 개선 중 어느 쪽이 더 유리할까요?
2. `NCCL_NET_GDR_LEVEL=PIX`로 지정한 것만으로 직접 전송을 입증할 수 있을까요?
3. GDS 측정에서 `-x 1`과 `-x 0`을 비교하면 왜 문제가 될까요?

<details>
<summary>해설</summary>

1. 통신 개선은 100초, 파일 복원 개선은 12초를 줄입니다. 다른 조건이 같다면 통신 개선이 더 큽니다.
2. 설정은 허용 범위를 정합니다. 실제 토폴로지와 선택된 전송 경로의 증거가 추가로 필요합니다.
3. 한쪽의 목적지는 CPU이고 다른 쪽은 GPU입니다. GPU까지의 전송을 비교하려면 호스트를 거쳐 GPU까지 도착하는 `-x 2`를 사용합니다.

</details>

이제 서버 임대료까지 생각해 봅시다. 통신 시간을 얼마만큼 줄여야 더 비싼 장비를 쓸 이유가 생길까요? [마지막 강의](11-cloud.md)에서 도입 조건을 정합니다. [첫 비교 실습](../labs/README.md)
