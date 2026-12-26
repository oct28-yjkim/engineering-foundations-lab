# 09. 파일 검사가 20배 빨라지면 백업도 그만큼 빨라질까

[← 스토리지 엔진](08-spdk.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [GPU 통신과 저장 →](10-gpu.md)

백업이 100초 걸립니다. 로그를 나눠 보니 파일을 읽고 전송하는 데 90초, 전송 전에 데이터를 검사하는 데 10초가 걸렸습니다. 검사를 20배 빠르게 하는 방법이 생겼습니다. 백업 창을 5초로 줄여도 될까요?

두 구간이 겹치지 않고 나머지가 그대로라면 새 시간은 90초에 0.5초를 더한 **90.5초**입니다. 검사에 쓸 CPU를 다른 요청에 돌릴 수 있다는 점도 중요합니다. 오늘은 이 10초에 해당하는 작업을 떼어 내어 비교합니다. 앞의 100초는 계산 예시입니다. 아래에서 직접 재는 것은 메모리에 있는 데이터의 검사 시간입니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| CRC32C | 같은 묶음에 매긴 검수 번호 | 데이터 오류를 검출하는 32비트 검사값. 의도적인 변경을 막는 용도에는 적합하지 않습니다. |
| CPU 명령 | 계산기에 있는 전용 버튼 | 한 코어가 특정 연산을 직접 수행합니다. 이번에는 SSE4.2가 제공하는 CRC32 명령을 씁니다. |
| 오프로드 | 별도 창구로 일을 넘기기 | CPU가 하던 계산의 일부를 다른 장치에 맡기는 방식. 작업을 전달하고 완료를 확인하는 데도 시간이 듭니다. |
| QAT | 압축·암호 연산을 담당하는 장치 | Intel QuickAssist Technology. 연동한 라이브러리에서 지원 연산을 맡깁니다. |
| DSA | 버퍼 사이를 오가는 복사 담당 장치 | Intel Data Streaming Accelerator. 메모리 복사와 변환 등의 작업을 처리합니다. |

## 2. 구조

**그림 9-1. 물리 구조: 계산할 코어와 작업을 보낼 장치**

```mermaid
flowchart LR
    CPU["CPU 코어와 명령"] <--> M["주 메모리"]
    M <--> Q["지원 시스템의 QAT"]
    M <--> D["지원 시스템의 DSA"]
```

기본 실습은 그림의 코어와 메모리만 사용합니다. CPU가 CRC32 명령을 실행하는 동안 해당 코어는 여전히 일합니다. DSA를 쓰는 경우에는 다른 장치가 복사를 진행할 수 있지만 메모리 대역폭은 계속 사용합니다.

**그림 9-2. 논리 구조: 같은 입력과 비교할 결과**

```mermaid
flowchart TB
    Data["한 번 채운 16MiB"] --> A["A · 바이트별 표 조회"]
    Data --> B["B · CRC32 명령으로 8바이트씩 처리"]
    A --> Check["정답 및 서로의 검사값과 대조"]
    B --> Check
    Check --> Stats["통과한 경우 시간과 처리량 비교"]
```

여기서 두 구현은 검사 방식뿐 아니라 한 번에 읽는 폭도 다릅니다. 비교 결과는 이 두 구현을 교체했을 때의 차이입니다. 이미 최적화된 라이브러리와 비교하면 결과가 달라집니다. [GCC CPU 기능 검사](https://gcc.gnu.org/onlinedocs/gcc/x86-Built-in-Functions.html) · [CRC32 명령 인터페이스](https://clang.llvm.org/doxygen/crc32intrin_8h.html)

## 3. 동작 흐름

**그림 9-3. 동작 흐름: 가속을 지원하지 않는 머신에서도 정답부터 검사하기**

```mermaid
sequenceDiagram
    participant P as 측정 프로그램
    participant C as 지정한 CPU
    participant R as 결과 처리
    P->>C: 알려진 입력의 CRC32C 확인
    alt SSE4.2 노출
        P->>C: 두 구현 예열 후 AB와 BA 교대
        C-->>P: 매번 검사값과 시간 반환
        P->>R: 12개 값과 실행 순서 검산
    else 지원 확인 불가
        P->>R: SKIP과 이유 기록
    end
```

첫 번째 실행에는 메모리를 채우는 비용이 섞일 수 있습니다. 그래서 [측정 코드](../labs/crc32c.c)는 데이터를 한 번만 만들고 양쪽을 한 번씩 예열합니다. A를 먼저 하는 쌍과 B를 먼저 하는 쌍을 바꿔 가며 측정합니다.

## 4. 기능 한눈에

| 어떤 일이 오래 걸리는가 | 확인할 위치와 다음 행동 |
| --- | --- |
| 백업의 오류 검사 | CPU 기능과 [두 검사 함수](../labs/crc32c.c)의 결과·소요 시간을 비교합니다. |
| 오브젝트를 올릴 때 압축 | [Ceph Squid RGW](https://docs.ceph.com/en/squid/radosgw/qat-accel/)의 zlib·QATzip 연동을 확인합니다. 같은 파일과 압축 수준에서 CPU 시간·압축률·복원본을 비교합니다. |
| TLS 연결을 새로 만들 때 RSA 연산 | [Envoy QAT 확장](https://www.envoyproxy.io/docs/envoy/v1.40.0/api-v3/extensions/private_key_providers/qat/v3alpha/qat.proto)의 지원 연산과 이미지부터 봅니다. 세션 재개 비율을 맞추고 초당 연결 수와 지연을 봅니다. |
| 가상 스위치가 게스트 버퍼로 복사 | [OVS와 DSA 사례](https://cdrdv2-public.intel.com/758697/Intel_Data_Streaming_Accelerator_Packet_Copy_offload_OVS_Technology_Guide_758697v1.pdf)처럼 크기별 복사 비용과 장치 완료를 확인합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파일 검사 단계가 차지하는 비중 → 부분 가속률과 전체 소요 시간

1. **Skydive에 요청** “이 실습에서 ‘파일 검사 단계가 차지하는 비중’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 9-1. 하드웨어를 쓰지 않는 경로부터 확인하기’입니다.
3. **결과 확인** **부분 가속률과 전체 소요 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 100초 중 검사가 10초일 때 검사 비용을 모두 없애면 최소 시간은 얼마인가요?

실행기 계획 · 출력 대조 3 / 기본 제외 2 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 9-1. 하드웨어를 쓰지 않는 경로부터 확인하기

[환경 준비](../environment.md)를 마친 저장소 루트에서 실행합니다. 첫 명령은 의도적으로 가속 비교를 끕니다.

```bash
python3 foundations/acceleration/labs/compare.py --software-only
```

<!-- lab: expect match=contains -->
```text
known_answers=ok
SKIP software-only
```

`SKIP`은 이 조건에서 가속 성능을 측정하지 않았다는 표시입니다. 이제 같은 프로그램에서 CPU 기능을 확인하고 지원할 때만 두 경로를 실행합니다.

```bash
python3 foundations/acceleration/labs/compare.py
```

<!-- lab: expect match=contains -->
```text
known_answers=ok
```

`pairs=6`이 보이면 `crc32c`가 `f38c05f0`인지, `wall_ms` 범위가 겹치는지 읽어 보세요. `SKIP x86-64-SSE4.2-unavailable`이면 다음 절에서 실측 기록을 분석합니다. 자신의 원자료를 저장하려면 [첫 비교 실습](../labs/README.md)을 따릅니다. CPU 고정은 측정 프로세스가 끝날 때 함께 풀립니다.

### LAB 9-2. 측정한 숫자를 직접 검산하기

```bash
python3 foundations/acceleration/labs/compare.py --replay foundations/acceleration/labs/evidence/crc/runs.csv
```

<!-- lab: expect match=contains -->
```text
pairs=6 bytes=16777216 crc32c=f38c05f0 verified
table wall_ms=30.847
sse42 wall_ms=1.529
```

[이 실측 환경](../labs/validation.md)의 검사 시간 중앙값은 약 30.85ms와 1.53ms입니다. 첫 번째 수로 시간 차이를 나누면 약 95% 감소입니다. 처리량 배수는 각 실행의 MiB/s를 구한 뒤 조건별 중앙값을 나눕니다. 시간의 감소율과 처리량 배수의 분모가 어떻게 다른지 확인하세요.

### LAB 9-3. 전용 장치가 있다면 복사부터 분리하기

아래는 **이미 실습용으로 할당된 DSA**와 [DPDK DMA 성능 도구](https://doc.dpdk.org/guides/tools/dmaperf.html)가 있는 장비에서만 실행합니다. 없으면 [CPU와 DMA 예제 설정](../labs/dma-example.ini)을 열어 CPU 번호와 두 버퍼의 NUMA 노드가 같은지 확인하세요. 장치가 보이지 않는 환경에서 드라이버를 교체할 필요는 없습니다.

<!-- lab: skip reason="실습용 DSA와 DPDK DMA 도구가 이미 구성된 전용 서버" -->
```bash
work=$(mktemp -d)
cp foundations/acceleration/labs/dma-example.ini "$work/copy.ini"
dpdk-test-dma-perf --config "$work/copy.ini" --list-dma
```

사본에서 `dev`를 목록에 나온 장치명으로 바꿉니다. 예시 코어 9와 10은 실제 허용된 메인 코어와 작업 코어로, 노드 0은 로컬 노드로 맞춥니다. 양쪽의 작업 코어·버퍼 크기·메모리 노드가 같은지 확인한 뒤 실행합니다.

<!-- lab: skip reason="전용 DMA 장치와 코어 번호를 실습자가 검증한 뒤 실행" -->
```bash
dpdk-test-dma-perf --config "$work/copy.ini" --result "$work/copy.csv"
head "$work/copy.csv"
```

버퍼 크기별 처리량을 짝지으세요. 작은 복사에서는 요청을 준비하는 시간이 절약한 시간보다 클 수 있습니다. 설정의 실행 순서도 바꿔 반복하고 장치 오류와 완료 건수를 확인하세요. 시험 종료 뒤 이 프로세스가 점유했던 큐가 반환됐는지 확인합니다. 원래 서비스의 설정은 건드리지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 16MiB를 반복 검사 | 캐시 재사용 가능 | 최종 판단에는 실제 백업 크기와 완료 시간도 기록 |
| 전체 프로그램에 `-msse4.2` 적용 | 지원 판정 전에도 해당 명령이 들어갈 수 있음 | 가속 함수에만 대상 속성을 지정 |
| 장치가 목록에 나타남 | 앱이 소프트웨어로 처리할 수도 있음 | 동일 시간대의 요청·완료 수와 실제 사용 라이브러리 확인 |

## 7. 문제 해결

| 증상 | 가능한 이유 | 다음 확인 |
| --- | --- | --- |
| 호스트는 지원하는데 VM은 건너뜀 | 게스트에 노출된 기능이 다름 | 게스트의 `lscpu`와 출력 사유 대조 |
| 검사값 불일치 | CRC32와 CRC32C 혼용 또는 입력 차이 | `123456789`의 CRC32C가 `e3069283`인지 보고 집계 중단 |
| CPU 시간은 줄고 백업 시간은 같음 | 읽기·전송·다른 작업과의 중첩 | [파일 읽기 실험](07-io.md)과 [송신 측 실험](04-nic.md)의 시간 구간 대조 |

## 확인 문제

1. 100초 중 검사가 10초일 때 검사 비용을 모두 없애면 최소 시간은 얼마인가요?
2. CPU의 CRC 명령을 썼다는 기록만으로 QAT가 작동했다고 볼 수 있을까요?
3. DSA 쪽 버퍼만 원격 메모리에 놓였다면 어떤 결론을 보류해야 할까요?

<details>
<summary>해설과 다음 질문</summary>

1. 나머지가 동일하고 직렬이라면 90초입니다. 작업이 겹칠 때는 전체 실행의 시간 순서를 봅니다.
2. CPU 안에서 끝난 계산입니다. QAT 사용을 주장하려면 지원 연산과 실제 장치 요청·완료 증거가 필요합니다.
3. 장치와 메모리 위치가 함께 바뀌었으므로 복사 방식만의 효과를 분리할 수 없습니다.

다음에는 검사할 데이터가 GPU 메모리에 있습니다. [데이터를 먼저 CPU로 가져오는 단계](10-gpu.md)를 줄이면 어느 구간이 달라질지 살펴봅니다.

</details>
