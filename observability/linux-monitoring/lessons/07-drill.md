# 07. 똑같이 느린 두 주문을 어떻게 구별할까요?

← [06 로그와 시계열](06-timeline.md) · [Linux 모니터링](../README.md) · [08 USE 방법으로 좁히기](08-use.md) →

“주문 내역이 두 번 느려졌어요. 원인이 같았나요?” 동료에게 보낼 답을 세 문장으로 써 보겠습니다. 두 구간 모두 정답은 같습니다. 어느 쪽에서 계산을 줄여야 효과가 있을지, 다른 쪽에서는 무엇을 더 확인할지 고르세요.

[용어 사전](../glossary.md) · [공통 장애 보고서](../../../foundations/templates/incident-report.md) · [측정 원칙](../../../foundations/experiment-method.md)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 같은 증상을 설명할 가설 두 개를 세우고 서로 다른 예측을 수치로 비교합니다.
- 바꾼 조건을 되돌린 뒤 정답과 응답 시간의 회복을 함께 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 경쟁 가설 | 같은 흔적을 설명하는 두 이야기 | 같은 증상을 설명할 수 있는 서로 다른 원인 후보. 관측 결과를 비교해 어느 설명이 맞는지 판단합니다. |
| 반증 | 예상과 어긋난 단서 | 어떤 가설이 맞다면 보기 어려운 증거 |
| 회복 확인 | 수리 후 같은 길로 시운전 | 같은 입력과 측정 방식으로 정상 범위와 정답을 다시 확인하는 일 |

## 2. 구조

**그림 07-1. 물리 구조: 한 컴퓨터에서 매번 새로 여는 연결**

```mermaid
flowchart TB
    subgraph HOST["개인 Linux"]
    B["Bash"] -->|"실습 시작"| P["Python<br/>orders.py"]
    P -->|"조회 3회씩"| T["로컬 TCP<br/>127.0.0.1"]
    T -->|"주문 결과 전달"| P
    P -->|"다섯 줄 출력"| R["터미널 기록"]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class B,P,T proc
    class R store
```

**그림 07-2. 논리 구조: 두 가설의 예측**

```mermaid
flowchart LR
    Q["응답이 느림"] -->|"계산이 늘었다면"| A["CPU 시간 함께 증가"]
    Q -->|"대기가 늘었다면"| B["CPU 시간 변화 작음"]
    A -->|"계산 제거"| R["같은 정답과 시간 재확인"]
    B -->|"대기 제거"| R
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A,B,R proc
    class Q ctrl
```

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 앞뒤에 정상 측정을 둔 두 실험**

```mermaid
sequenceDiagram
    autonumber
    participant R as 실습 실행기
    participant A as 주문 조회
    participant C as 정답 검사
    R->>A: 정상 세 번
    A-->>C: 건수와 금액 대조
    loop A와 B 각각
    R->>A: 한 조건만 바꿔 세 번
    A-->>C: 정답과 두 시계 기록
    R->>A: 정상으로 돌려 세 번
    A-->>C: 정답과 시간 재확인
    end
```

첫 정상 묶음과 A, 그 다음 정상 묶음을 비교합니다. 가운데의 정상 묶음은 B를 시작하기 전의 기준선이기도 합니다. 정답이 틀리면 실습이 중단됩니다. 시간이 줄었더라도 누락된 주문이 있는 결과를 회복으로 처리하지 않습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 평소 범위는요? | `orders_lab normal` | 세 요청의 정답과 시간 중앙값 |
| 어느 구간이 늘었나요? | `orders_lab drill` | `connect_ms`, `reply_ms`, `cpu_ms` |
| 다시 재현되나요? | `orders_lab A` 또는 `orders_lab B` | 한 변수만 선택하고 다시 정상과 비교 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 지연을 보인 두 주문 → 계산과 대기 중 길어진 구간

1. **Skydive에 요청** “이 실습에서 ‘같은 지연을 보인 두 주문’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 7-1. 설명을 보기 전에 다섯 줄 읽기’입니다.
3. **결과 확인** **계산과 대기 중 길어진 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** CPU 시간이 짧으면 곧바로 네트워크 장애인가요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 7-1. 설명을 보기 전에 다섯 줄 읽기

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 루트에서 실행합니다. 두 가설을 먼저 적습니다. ‘반복 계산이 많다’면 어느 열이, ‘답을 보내기 전 잠든다’면 어느 열이 크게 바뀔까요?

```bash
source observability/linux-monitoring/labs/env.sh
orders_lab drill
```

실행 예시입니다. 시간은 달라져도 오른쪽 세 항목은 그대로여야 합니다.

<!-- lab: expect match=exact -->
```text
normal   connect_ms=0.020 reply_ms=0.040 cpu_ms=0.039 orders=3 total=18000 ok=3/3
A        connect_ms=0.031 reply_ms=120.117 cpu_ms=120.108 orders=3 total=18000 ok=3/3
normal   connect_ms=0.019 reply_ms=0.038 cpu_ms=0.037 orders=3 total=18000 ok=3/3
B        connect_ms=0.030 reply_ms=120.213 cpu_ms=0.136 orders=3 total=18000 ok=3/3
normal   connect_ms=0.019 reply_ms=0.038 cpu_ms=0.037 orders=3 total=18000 ok=3/3
```

시간 열이 보이는 실제 출력 다섯 줄을 아래 표에 옮깁니다. 직접 실행하기 어렵다면 [실측 기록](../labs/validation.md)의 숫자를 사용하세요.

| 구간 | 연결 ms | 응답 ms | CPU ms | 3건·18,000원 확인 | 가장 많이 달라진 값 |
| --- | --- | --- | --- | --- | --- |
| 처음 | | | | | |
| A | | | | | |
| A 해제 | | | | | |
| B | | | | | |
| B 해제 | | | | | |

같은 입력을 한 번 더 실행해 방향이 반복되는지 확인합니다. 예를 들어 처음 0.04ms, 사건 120ms, 해제 뒤 0.06ms라면 해제 뒤에도 120ms에 가까운 지연이 남았다고 보기는 어렵습니다. 정상끼리의 차이가 크면 세 번째 묶음을 재고 결론을 보류하세요.

### LAB 7-2. 관측과 원인을 따로 쓰기

**제출할 세 문장**입니다. 대괄호에 자신의 기록을 넣으세요.

1. 정상 [ ]ms에 비해 A [ ]ms, B [ ]ms였고 정답은 [ ]회 중 [ ]회 일치했다.
2. A와 B의 CPU 시간이 각각 [ ]ms, [ ]ms였으므로 [ ] 가설은 [ ]에서 설명력이 낮다. 다음으로 [ ]을 확인하겠다.
3. 조건을 없앤 직후 두 응답 시간은 [ ]ms와 [ ]ms였다. [ ]을 근거로 회복을 판단했다.

<details markdown="1">
<summary>작성 후 펼쳐 보는 실측 예시와 원인</summary>

1. 첫 정상 응답 0.040ms에 비해 A는 120.117ms, B는 120.213ms였고 15번 모두 3건·18,000원이 맞았다.
2. A의 CPU 시간은 120.108ms, B는 0.136ms였다. B에서는 반복 계산 가설이 약해지므로 요청을 받은 뒤 응답 직전까지의 코드를 확인하겠다.
3. 조건을 해제한 직후 0.038ms와 0.038ms로 돌아왔고 같은 합계도 유지돼 이 실험에서는 두 구간 모두 회복됐다.

[실습 코드](../labs/orders.py)의 `serve`를 열어 보세요. A는 정해진 시간 동안 합계를 거듭 계산합니다. B는 `time.sleep`으로 대기합니다. **수치로 좁힌 것은 실행과 대기의 차이**입니다. 대기의 정확한 원인은 코드에서 확인했습니다.

</details>

7-1의 예시에서 응답 시간 대비 CPU 시간의 비율을 계산해 두 가설에 우선순위를 매깁니다. 직접 측정한 값으로 두 쌍을 바꿔도 됩니다.

```bash
python3 - <<'PY'
for name, reply, cpu in [('A', 120.117, 120.108), ('B', 120.213, 0.136)]:
    print(f"{name} cpu/reply={100 * cpu / reply:.1f}%")
PY
```

<!-- lab: expect match=exact -->
```text
A cpu/reply=100.0%
B cpu/reply=0.1%
```

B에서는 대기 구간을 먼저 조사합니다. 비율만으로 디스크, 네트워크, 의도적 대기 중 어느 것이 원인인지는 구분할 수 없습니다. 다음 측정에서 확인할 지표를 하나 고르세요.

### LAB 7-3. 하나만 다시 시험하기

B 뒤에 정상 조회로 돌아옵니다. 아래에서 `B`를 `A`로 한 번 바꿔도 됩니다. 같은 동작으로 되돌릴 수 있게 서비스 설정은 전혀 변경하지 않습니다.

```bash
orders_lab B
lab_check
lab_down
```

<!-- lab: expect -->
```text
B
normal
별도 서버 없음
```

**자가 평가**에서 네 항목을 모두 설명하면 마칩니다. 하나라도 비었다면 해당 부분만 다시 실행하세요.

| 확인할 것 | 통과 기준 | 다시 볼 곳 |
| --- | --- | --- |
| 정답 | 건수·합계·15회 성공을 구분 | [00 첫 요청](00-first-request.md) |
| 진단 | 두 가설과 각각의 수치 근거 제시 | [01 CPU](01-cpu.md) · [04 TCP](04-network.md) |
| 한계 | 대기의 다른 원인 하나와 확인할 지표 제시 | [03 저장](03-storage.md) · [05 압박](05-pressure.md) |
| 회복 | 두 번 모두 해제 직후의 정답과 시간 비교 | [06 시간표](06-timeline.md) |

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 프로세스·단일 스레드 | 병렬 작업은 CPU 시간 합이 경과 시간보다 클 수 있음 | 실제 작업 구조 확인 |
| 약 120ms는 실습 설정 | 호스트 부하에 따라 값이 달라짐 | 고정 임계값 대신 같은 환경의 앞뒤를 비교 |
| 시간 열마다 따로 구한 중앙값 | 열마다 선택된 요청이 다를 수 있음 | 개별 요청 시간 분해에는 같은 요청의 원본 사용 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 정상도 계속 느림 | 기준선이 불안정 | 다른 실습을 종료한 개인 환경에서 정상부터 재측정 |
| A의 CPU 시간이 예상보다 짧음 | 실행 경쟁 또는 그룹 제한 | `vmstat 1 3`과 `cpu.stat` 확인 |
| 합계 검증 오류 | 입력 또는 정답 변경 | [원본 가격 세 개](00-first-request.md)와 대조 |

## 확인 문제

1. CPU 시간이 짧으면 곧바로 네트워크 장애인가요?
2. 정상 묶음을 중간에 넣은 이유는요?
3. 다음에는 어느 도구를 고를까요?

<details markdown="1">
<summary>답과 해설</summary>

1. 타이머, 파일, 잠금, 실행 대기도 가능합니다. 해당 구간의 증거가 필요합니다.
2. A가 회복됐는지 보고 B 직전의 기준도 새로 확인합니다.
3. 여러 서버의 추세와 알림은 Prometheus로, 짧은 커널 대기는 eBPF로 확인합니다.

</details>

한 대의 서버에서 더 조사하려면 [Systems Performance 심화](../README.md#systems-performance)로 이어집니다. 커널 관측은 [eBPF 시나리오](../../ebpf/lessons/03-monitoring-scenarios.md), 여러 서버의 지표 수집은 [온프레미스 모니터링](../../onprem-monitoring/lessons/00-overview.md)에서 다룹니다.

[08 USE 방법으로 좁히기](08-use.md) →
