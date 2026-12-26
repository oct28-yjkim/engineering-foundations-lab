# 03. 큰 페이지를 마련했는데 백업 프로그램도 그걸 썼을까

[← 02 CPU와 IRQ](02-cpu.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [04 NIC 가속 →](04-nic.md)

두 검증 작업을 서로 다른 CPU에 놓으니 함께 끝나는 시간이 짧아졌습니다. 이번에는 백업 전송 프로그램이 버퍼를 자주 훑습니다. 큰 메모리 페이지를 쓰면 주소를 찾는 비용이 줄어든다는 이야기를 듣고 시스템에 2 MiB짜리 페이지를 마련했습니다. 그런데 전송 시간은 그대로입니다.

어디서부터 확인하면 좋을까요? 페이지를 마련했다는 기록만으로는 프로그램이 그 페이지를 읽었다고 말할 수 없습니다. 먼저 **CPU와 버퍼의 거리**, 그다음 **버퍼가 사용하는 페이지 크기**를 따로 확인합니다. 순서를 나눠야 어느 설정이 어느 결과에 영향을 주었는지 설명할 수 있습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 버퍼 | 잠시 올려 두는 작업대 | 데이터를 읽고 다음 단계로 넘기기까지 사용하는 메모리 |
| 페이지 | 주소록에 나오는 한 구역 | 커널과 하드웨어가 메모리 주소를 대응시키는 단위 |
| TLB | 최근에 찾은 주소 목록 | 가상 주소를 실제 메모리 위치로 바꾼 결과를 잠시 보관해 같은 변환을 반복하지 않도록 하는 CPU 내부 캐시 |
| HugeTLB | 미리 확보한 큰 구역 | 커널이 명시적으로 관리하는 큰 페이지 풀과 그 이용 방식 |
| THP | 상황에 맞춰 묶어 주는 구역 | 커널 정책에 따라 큰 페이지를 자동으로 사용할 수 있는 기능 |

## 2. 구조

**그림 3-1. 물리 구조: CPU는 같은 곳에서 두 메모리 노드를 읽는다**

```mermaid
flowchart LR
    C["검증 작업 · 노드 0 CPU"] --> L["노드 0의 로컬 RAM"]
    C --> I["노드 간 연결"]
    I --> R["노드 1의 원격 RAM"]
```

실행 CPU를 바꿔도 먼저 할당된 버퍼는 이전 노드에 남을 수 있습니다. 그래서 새 프로세스를 띄울 때마다 메모리 정책을 먼저 지정하고, 페이지를 실제로 쓴 뒤 어느 노드에 놓였는지 읽습니다. [Linux NUMA 메모리 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html)

**그림 3-2. 논리 구조: 같은 16 MiB 버퍼를 나타내는 두 가지 방법**

```mermaid
flowchart TB
    A["16 MiB 버퍼"] --> B["기본 4 KiB 페이지 4096개"]
    A --> C["명시적 2 MiB 페이지 8개"]
    B --> M["매핑별 페이지 크기와 배치 확인"]
    C --> M
```

한 페이지가 더 넓은 범위를 담당하면 같은 버퍼를 표현하는 데 필요한 페이지 수가 줄어듭니다. 실제 TLB에는 페이지 크기별로 서로 다른 제약이 있고, 데이터가 캐시에 머물거나 네트워크가 느리면 전송 시간 차이가 작을 수 있습니다. 여기서 계산한 512배는 **페이지 개수의 비율**입니다. [HugeTLB](https://docs.kernel.org/admin-guide/mm/hugetlbpage.html) · [THP](https://docs.kernel.org/admin-guide/mm/transhuge.html)

## 3. 동작 흐름

**그림 3-3. 동작 흐름: 풀에 남은 수량과 프로세스가 사용한 수량**

```mermaid
sequenceDiagram
    participant S as 실습 셸
    participant K as 커널
    participant A as 전송 버퍼 예제
    S->>K: 노드 하나에 2 MiB 페이지 16개 요청
    K-->>S: 실제 확보량과 여유량
    A->>K: 16 MiB 매핑 후 8개 페이지에 쓰기
    K-->>A: 매핑 크기와 노드별 페이지 수
    A->>K: 매핑과 파일 해제
    S->>K: 임시 마운트 해제와 풀 복구
    K-->>S: 원래 수량 확인
```

먼저 풀 전체가 얼마나 커졌는지 봅니다. 다음으로 프로그램이 살아 있을 때 해당 버퍼의 위치를 읽습니다. 종료 뒤에는 여유량이 돌아오므로 그때만 보면 아무 일도 없었던 것처럼 보일 수 있습니다.

## 4. 기능 한눈에

| 확인할 대상 | 읽을 값 |
| --- | --- |
| 시스템의 기본 페이지와 기본 HugeTLB 크기 | `getconf PAGESIZE`는 바이트, `/proc/meminfo`의 `Hugepagesize`는 kB |
| 특정 노드의 2 MiB 풀 | `hugepages-2048kB/nr_hugepages`와 `free_hugepages` |
| 버퍼가 실제로 쓰는 페이지 | `/proc/self/smaps`에서 이 매핑의 `KernelPageSize`와 `VmFlags`의 `ht` |
| 노드별 실제 배치 | `/proc/self/numa_maps`에서 이 매핑의 `N0=`, `N1=` 등 |

[프로세스 메모리 지도](https://man7.org/linux/man-pages/man5/proc_pid_smaps.5.html) · [numa_maps 해석](https://man7.org/linux/man-pages/man7/numa.7.html)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　큰 페이지 예약량과 실제 매핑 → 프로세스가 사용한 큰 페이지 수

1. **Skydive에 요청** “이 실습에서 ‘큰 페이지 예약량과 실제 매핑’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 3-1. 페이지 크기와 관측 범위 확인하기’입니다.
3. **결과 확인** **프로세스가 사용한 큰 페이지 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 프로그램을 시작하기 전에 free&#95;hugepages=16을 읽으면 어떤 사실을 알 수 있을까요?

실행기 계획 · 출력 대조 1 / 기본 제외 2 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 3-1. 페이지 크기와 관측 범위 확인하기

일반 Ubuntu나 WSL2에서 아래를 실행합니다. `HugePages_Total`이 0이어도 정상입니다. THP가 사용 중인지는 별도 항목인 `AnonHugePages`도 확인합니다.

```bash
printf 'base_page_bytes=%s\n' "$(getconf PAGESIZE)"
awk '/^(HugePages_|Hugepagesize:|AnonHugePages:)/ {print}
     END {print "memory_observation=done"}' /proc/meminfo
```

<!-- lab: expect -->
```text
base_page_bytes=
memory_observation=done
```

`base_page_bytes=4096`이라면 16 MiB를 기본 페이지로 담는 데 필요한 개수는 `16 × 1024 × 1024 ÷ 4096 = 4096`입니다. 다른 크기가 나오면 그 값으로 다시 계산하세요.

### LAB 3-2. 버퍼의 위치만 바꿔 보기

[NUMA 환경에서 CPU·노드 고르기](../../numa/environment.md#도구-설치와-확인)를 따라 `CPU_LOCAL`, `LOCAL_NODE`, `REMOTE_NODE`를 같은 셸에 설정합니다. [로컬·원격 비교 실습](../../numa/lessons/02-measurement.md)의 5회 교차 측정 블록을 사용하세요. 이 블록은 같은 C 프로그램을 같은 CPU에서 실행하고 `--membind`의 대상만 바꿉니다.

| 실험 | 실제로 확인할 값 | 버퍼에 기록할 내용 |
| --- | --- | --- |
| A. 원격 RAM | `placement-after`에 원격 노드의 페이지가 있는가 | CPU, 페이지 수, `read_mib_per_s` 중앙값과 범위 |
| B. 로컬 RAM | `placement-after`에 로컬 노드의 페이지가 있는가 | 같은 항목과 `checksum=verified` |

두 조건의 체크섬과 읽은 양이 일치할 때 `100 × (B 중앙값 ÷ A 중앙값 − 1)`로 읽기 처리량의 변화율을 계산합니다. 노드가 하나뿐이라면 같은 강의의 기본 측정으로 체크섬만 확인하고 원격 비교는 비워 둡니다. 이때 파일 전송 속도도 개선됐다고 결론내릴 수 있을까요? 아직 디스크와 NIC를 거치지 않았습니다.

저장소 루트에서 같은 크기의 버퍼를 두 번 읽어 실제로 페이지가 이동했는지 먼저 확인합니다.

<!-- lab: skip reason="서로 다른 두 메모리 노드가 허용된 호스트 필요" -->
```bash
(
  set -euo pipefail
  source foundations/numa/labs/env.sh
  test "$LOCAL_NODE" != "$REMOTE_NODE"
  work=$(mktemp -d)
  trap 'rm -f "$work/probe"; rmdir "$work"' EXIT
  numa_build "$work/probe"
  for node in "$LOCAL_NODE" "$REMOTE_NODE"; do
    echo "cpu=$CPU_LOCAL memory=$node"
    numactl --physcpubind="$CPU_LOCAL" --membind="$node" "$work/probe" 128 \
      | grep -E '^(placement-after|read_mib_per_s)='
  done
)
```

첫 줄의 CPU 번호가 유지되고 `placement-after`의 페이지 수가 각각 목표 노드에 잡혀야 합니다. 페이지 위치를 확인하지 못하면 대역폭 차이를 메모리 위치의 영향으로 해석할 수 없습니다.

### LAB 3-3. 2 MiB 페이지를 실제로 쓰는 버퍼 만들기

2 MiB 풀과 `/proc/self/numa_maps`가 보이는 **전용 Ubuntu 실습 VM**에서만 진행합니다. 한 노드만 보여도 됩니다. `numactl`, `python3`, `util-linux`를 준비하고 [첫 주](00-hardware.md)에 확인한 번호로 `CPU_LOCAL`과 `LOCAL_NODE`를 설정하세요. 사용 중인 풀이 있거나 다른 워크로드가 HugeTLB를 쓸 수 있으면 건너뜁니다.

[예약량을 확인했던 NUMA 실습](../../numa/platform-build.md)에서 한 단계 더 나아갑니다. 16개의 큰 페이지를 확보하고, 그중 8개를 실제 버퍼로 사용하는 동안 매핑을 읽습니다. 임시 마운트는 실험 계정에만 열고 버퍼 프로그램은 일반 사용자로 실행합니다.

<!-- lab: skip reason="전용 VM의 노드별 HugeTLB 풀을 일시적으로 늘리고 hugetlbfs 사용 후 복구" -->
```bash
(
    set -euo pipefail
    node=${LOCAL_NODE:?메모리 노드를 지정하세요}
    cpu=${CPU_LOCAL:?같은 노드의 논리 CPU를 지정하세요}
    [[ $node =~ ^[0-9]+$ && $cpu =~ ^[0-9]+$ ]]
    test -e "/sys/devices/system/node/node$node/cpu$cpu"
    test -r /proc/self/numa_maps
    pool="/sys/devices/system/node/node$node/hugepages/hugepages-2048kB"
    before=$(cat "$pool/nr_hugepages")
    test "$before" = 0
    test "$(cat "$pool/free_hugepages")" = 0
    sudo -v
    dir=$(mktemp -d)
    printf 'node=%s original=%s mount=%s\n' "$node" "$before" "$dir"
    restore_pages() {
        if mountpoint -q "$dir"; then sudo umount "$dir" || exit 1; fi
        printf '%s\n' "$before" | sudo tee "$pool/nr_hugepages" >/dev/null
        rmdir "$dir"
        printf 'restored=%s\n' "$(cat "$pool/nr_hugepages")"
        test "$(cat "$pool/nr_hugepages")" = "$before" || exit 1
    }
    trap restore_pages EXIT
    printf '16\n' | sudo tee "$pool/nr_hugepages" >/dev/null
    test "$(cat "$pool/nr_hugepages")" = 16
    test "$(cat "$pool/free_hugepages")" = 16
    sudo mount -t hugetlbfs -o "pagesize=2M,size=32M,mode=0700,uid=$(id -u),gid=$(id -g)" \
        none "$dir"
    numactl --physcpubind="$cpu" --membind="$node" \
        python3 - "$dir" "$node" "$pool" <<'PY'
import mmap, pathlib, sys
directory, node, pool = sys.argv[1:]
file = pathlib.Path(directory) / "backup.buf"
page = 2 * 1024**2
with file.open("x+b") as f:
    f.truncate(8 * page)
    with mmap.mmap(f.fileno(), 8 * page) as buf:
        for i in range(8):
            buf[i * page] = i + 1
        line = next(x for x in open("/proc/self/numa_maps") if str(file) in x)
        print(line.strip())
        address = line.split()[0]
        maps = iter(open("/proc/self/smaps"))
        next(x for x in maps if x.startswith(address + "-"))
        size = next(x for x in maps if x.startswith("KernelPageSize:"))
        flags = next(x for x in maps if x.startswith("VmFlags:"))
        free = (pathlib.Path(pool) / "free_hugepages").read_text().strip()
        print(size.strip(), "free=" + free)
        if (f"N{node}=8" not in line.split() or "ht" not in flags.split()
                or size.split()[1:] != ["2048", "kB"] or free != "8"):
            raise SystemExit("페이지 크기, 노드 또는 잔여량 불일치")
file.unlink()
PY
    printf 'after_release=%s\n' "$(cat "$pool/free_hugepages")"
)
```

예를 들어 노드 0에서 `N0=8`, `KernelPageSize: 2048 kB`, `free=8`이라면 16 MiB를 계획한 크기와 위치에 놓은 것입니다. 파일 해제 후 `after_release=16`, 마지막 `restored=0`을 차례로 확인합니다. 복구가 실패하면 출력에 남긴 마운트와 노드를 확인하고, 작업을 종료한 뒤 해당 VM의 사전 스냅샷으로 되돌립니다.

**이번 주 보고서**에는 `로컬/원격 읽기 성능`과 `큰 페이지 실사용 증거`를 두 줄로 나눠 씁니다. 후자는 배치를 검증했습니다. 큰 페이지 자체의 속도 효과를 재려면 동일한 CPU·노드·작업량에서 페이지 크기만 바꾼 대조군이 더 필요합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 노드 여유 메모리가 32 MiB 이상이어도 확보 실패 | 연속된 빈 메모리가 충분하지 않을 수 있음 | 요청 수와 실제 수가 다르면 중단하고 원복 |
| 한 노드에 16페이지를 마련 | 다른 프로그램이 쓸 일반 메모리가 줄어듦 | 비어 있는 실습용 풀에서만 잠시 사용 |
| THP와 HugeTLB를 동시에 관찰 | 프로세스와 매핑별로 페이지 종류가 다를 수 있음 | 대상 파일에 해당하는 매핑만 확인 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| `numa_maps`가 없음 | 게스트 커널이 정보를 노출하지 않음 | `test -r /proc/self/numa_maps` 확인 후 기본 실습으로 진행 |
| `set_mempolicy`가 실패함 | 상위 그룹의 허용 노드 제한 | `grep Mems_allowed_list /proc/self/status`로 허용 범위를 대조 |
| 마운트 해제 실패 | 다른 셸이나 프로세스가 해당 디렉터리를 사용 | `findmnt -t hugetlbfs`로 경로를 확인하고 실습용 VM에서 사용을 끝낸 뒤 복원 |

## 확인 문제

1. 프로그램을 시작하기 전에 `free_hugepages=16`을 읽으면 어떤 사실을 알 수 있을까요?
2. 원격 노드의 일반 페이지와 로컬 노드의 큰 페이지를 비교하면 어떤 원인이 섞일까요?
3. 큰 페이지 8개를 사용한 뒤 종료했을 때 여유 페이지가 16개로 돌아오는 이유는 무엇일까요?

<details>
<summary>해설 보기</summary>

1. 풀에 여유가 있음을 알 수 있습니다. 프로그램이 어느 페이지를 쓰는지는 실행 중에 확인합니다.
2. 메모리까지의 거리와 주소 변환 단위가 동시에 바뀝니다.
3. 매핑과 그 파일을 해제하면 페이지가 풀로 돌아갑니다. 마지막 복구 단계가 풀 자체를 원래 크기로 줄입니다.

</details>

이제 어느 CPU가 어느 버퍼를 읽는지 설명할 수 있습니다. [다음 주에는](04-nic.md) 같은 데이터를 선로로 전송하면서 CPU가 맡던 일을 NIC에 넘기면 어떻게 달라지는지 살펴봅니다.
