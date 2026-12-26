# 06. 그래프가 끊긴 1분에 주문도 멈췄을까요?

← [05 자원 압박과 cgroup](05-pressure.md) · [Linux 모니터링](../README.md) · [07 장애 진단과 회복](07-drill.md) →

09시 03분을 가리키는 CPU 그래프에 점이 하나 빠졌습니다. 그런데 09시 02분 50초에 완료한 주문에는 성공 기록이 있습니다. 두 기록을 같은 분에 놓을 수 있을까요? 이번에는 서버에 부하를 주지 않고 연습용으로 만든 7분의 기록을 복원합니다.

[용어 사전](../glossary.md) · [journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html) · [sar](https://man7.org/linux/man-pages/man1/sar.1.html) · [Prometheus의 up](https://prometheus.io/docs/concepts/jobs_instances/) · [rate 함수](https://prometheus.io/docs/prometheus/latest/querying/functions/)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 시각과 집계 구간을 맞춰 주문 기록과 지표 수집의 성공 여부를 나눕니다.
- 값이 빠졌거나 중간에 프로세스가 다시 시작된 구간의 계산을 보류합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 로그(log) | 시각이 적힌 일지 | 요청 완료나 프로세스 시작처럼 개별 사건을 남긴 기록 |
| 시계열(time series) | 시간에 따라 찍은 점 | 같은 대상을 같은 방식으로 관찰해 시간순으로 정렬한 값 |
| 카운터(counter) | 주행 거리계 | 완료한 주문 수처럼 사건이 일어날 때마다 누적되는 값. 프로그램을 재시작하면 초기화될 수 있습니다. |
| 게이지(gauge) | 현재 온도 | 올라가거나 내려갈 수 있는 현재 상태 |
| 수집(scrape) | 정기 검침 | 수집기가 대상에서 지표를 읽는 작업. 주문 성공 여부와 별개 |

## 2. 구조

**그림 06-1. 물리 구조: 운영 환경의 두 기록과 로컬 실습 파일**

```mermaid
flowchart TB
    subgraph H["연습용 파일을 읽는 Linux"]
    L[("앱 사건 발췌<br/>orders.log.txt")] -->|"시각으로 찾기"| A["awk"]
    M[("분별 집계<br/>timeline.tsv")] -->|"분 단위로 읽기"| A
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A proc
    class L,M store
```

**그림 06-2. 논리 구조: 주문 경로와 수집 경로**

```mermaid
flowchart LR
    R["주문 요청"] -->|"처리 결과 집계"| Q["성공·오류·지연"]
    P["지표 수집"] -->|"수집 성공 여부"| U["CPU 표본 유무"]
    Q -->|"같은 시간으로 정렬"| T["사건 시간표"]
    U -->|"구간 끝에 표시"| T
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class R,P,Q,U proc
    class T store
```

## 3. 동작 흐름

**그림 06-3. 동작 흐름: 요청은 성공하고 수집은 실패할 수 있습니다**

```mermaid
sequenceDiagram
    autonumber
    participant C as 고객
    participant A as 주문 앱
    participant M as 지표 수집기
    C->>A: 09시 02분 주문 조회
    A-->>C: 09시 02분 50초 응답 성공
    M->>A: 09시 03분 CPU 표본 요청
    Note over A,M: 수집 실패로 표본 없음
    A->>A: 09시 03분 25초 새 작업 프로세스 시작
    M->>A: 09시 04분 다시 수집
    A-->>M: 새 누적값 7초
```

[연습용 표](../labs/timeline.tsv)의 시각은 UTC입니다. `09:03` 행의 요청 수·느린 요청 수·오류 수는 **09:02:00 이상 09:03:00 미만**의 독립적인 주문 집계입니다. CPU는 09:03:00 시점 작업 프로세스의 누적 실행 초입니다. 수집 성공이 0이면 CPU 값은 `-`로 남깁니다. [사건 로그](../labs/orders.log.txt)는 일부만 발췌했으므로 줄 수로 전체 요청을 세지 않습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 장애 구간의 앱 로그는? | `journalctl --utc -u orders.service --since "2026-12-10 09:02:00 UTC" --until "2026-12-10 09:04:00 UTC" --no-pager -n 50` | 서비스가 있는 환경의 예. 실제 서비스명·날짜로 맞추고 종료 경계 확인 |
| 지나간 서버 상태는? | `sar -u -f 파일` | 미리 저장한 sysstat 자료의 날짜·시간대·수집 간격 |
| 수집이 됐나요? | `up{job="node"}` | 성공 1, 실패 0. 대상이 사라져 시계열 자체가 없는 경우도 구분 |
| 현재 여유 메모리는? | `node_memory_MemAvailable_bytes` | 게이지이므로 현재 바이트를 그대로 읽음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　표본 수집 시점과 공백 → 관측 누락과 주문 중단을 가르는 기록

1. **Skydive에 요청** “이 실습에서 ‘표본 수집 시점과 공백’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. 빈 점 양쪽에서 주문 찾기’입니다.
3. **결과 확인** **관측 누락과 주문 중단을 가르는 기록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 09:02:50의 요청은 어느 행에 들어가나요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 6-1. 빈 점 양쪽에서 주문 찾기

저장소 루트에서 아래 두 파일을 읽습니다. `slow`는 응답이 300ms 이상인 요청 수입니다. 오류이면서 느릴 수도 있습니다.

```bash
data=observability/linux-monitoring/labs
cat "$data/timeline.tsv"
awk '$1 >= "2026-12-10T09:02:00Z" && $1 < "2026-12-10T09:04:00Z"' "$data/orders.log.txt"
```

<!-- lab: expect -->
```text
request=102 status=200
request=103 status=503
event=worker_start
```

09:03 행에는 60건 중 21건이 느렸고 오류는 0건입니다. 09:03:12의 오류는 **09:04 행**에 들어갑니다. 09:03:25에 작업 프로세스가 시작됐으므로 09:02의 누적값 174와 09:04의 7을 그대로 뺄 수 없습니다.

### LAB 6-2. 빈 구간을 그대로 남기기

아래 식은 간격이 60초로 고정된 이 표 전용입니다. 양 끝에 값이 있고 누적량이 줄지 않은 구간만 계산합니다. 이 조건만으로 재시작을 모두 잡을 수는 없어 앞에서 로그도 확인했습니다. 09:03과 09:04에 어떤 문자가 나올지 먼저 예상해 보세요.

```bash
LC_ALL=C awk '
NR == 1 {next}
NR > 2 {
    cpu = "NA"
    if (ok && ($6 + 0) && $5 >= prev) cpu = sprintf("%.2f", ($5 - prev) / 60)
    printf "%s slow=%.0f%% cpu=%s\n", $1, 100 * $3 / $2, cpu
}
{prev=$5; ok=($6 + 0)}
' "$data/timeline.tsv"
```

<!-- lab: expect match=exact -->
```text
09:01 slow=2% cpu=0.10
09:02 slow=30% cpu=0.80
09:03 slow=35% cpu=NA
09:04 slow=33% cpu=NA
09:05 slow=2% cpu=0.10
09:06 slow=0% cpu=0.10
```

09:02의 `0.80`은 48 CPU초 ÷ 60초, 즉 평균 논리 CPU 0.8개 분량입니다. 09:03의 지연율 35%는 계산할 수 있지만 CPU 값은 비워 둡니다. 다음 분도 시작점이 없습니다. **09:05와 09:06**에는 비교 가능한 두 지표가 함께 원래 범위로 돌아옵니다.

### LAB 6-3. 상시 관측으로 옮기기

한 줄의 대응표를 직접 적어 보세요. 예를 들어 `free`의 가용량은 `node_memory_MemAvailable_bytes`와 연결됩니다. [온프레미스 01강](../../onprem-monitoring/lessons/01-prometheus-node-exporter.md)에서 쓰는 호스트 CPU 식은 다음과 같습니다.

```promql
100 * (1 - avg by (job, instance) (
  rate(node_cpu_seconds_total{job="node",mode="idle"}[5m])
))
```

CPU별 누적 유휴 초를 먼저 초당 증가율로 바꾸고, 같은 서버에서 평균을 구해 100%에서 뺍니다. 이 값은 **호스트의 비유휴 비율**로, 위 표의 프로세스 CPU 사용량과 범위·단위가 다릅니다. Prometheus의 `rate`는 초기화와 구간 경계도 처리하므로 실습의 인접한 두 점 계산과 결과가 항상 같지는 않습니다.

알림을 두 개로 나눠 보세요. 이 표에서는 ‘60건 중 18건 이상이 느린 분이 두 번 연속’이면 09:03에 사용자 지연을, ‘수집 실패’도 09:03에 관측 공백을 알립니다. 실제 기준은 평소 요청량과 서비스 목표에 맞춰 조정합니다.

논리 CPU 2개의 유휴 누적 시간이 60초 사이에 각각 6초, 18초 증가한 예입니다. 80% 이상을 경고 조건으로 두고 한 번 계산합니다.

```bash
python3 - <<'PY'
idle0 = [120, 300]
idle1 = [126, 318]
idle = sum(b - a for a, b in zip(idle0, idle1))
busy = 100 * (1 - idle / (60 * len(idle0)))
print(f"busy={busy:.1f}% alert={busy >= 80}")
PY
```

<!-- lab: expect match=exact -->
```text
busy=80.0% alert=True
```

두 번째 표본의 318을 330으로 바꾸면 사용률은 70%가 됩니다. 이 계산은 CPU 구성과 카운터가 유지된 두 표본용입니다. 실제 대시보드에서는 재시작과 결측을 고려해 각 CPU의 rate를 먼저 구합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 연습용 고정 간격 | 실제 표본 시각은 다를 수 있음 | 실제 초 차이로 나누고 누락 표시 |
| 카운터가 다시 커짐 | 값 감소만으로 모든 재시작을 알 수 없음 | 프로세스 시작 시각·식별자도 확인 |
| 로그 원문 | 고객 정보나 토큰 포함 가능 | 허가된 환경에서 필요한 필드만 발췌 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `journalctl`에 기록 없음 | 서비스명·권한·보존 기간 차이 | 실습에서는 제공한 두 파일 사용 |
| CPU 증가량이 음수 | 재시작이나 대상 변경 | `worker_start` 전후를 나누기 |
| 기록이 9시간 어긋남 | 한국 시간과 UTC 혼용 | `date -u`와 원본 시간대 비교 |

## 확인 문제

1. 09:02:50의 요청은 어느 행에 들어가나요?
2. 09:04에 CPU 표본이 있는데 왜 NA인가요?
3. `up=1`이면 모든 주문이 성공했나요?

<details markdown="1">
<summary>답과 해설</summary>

1. 집계 종료 시각인 09:03 행입니다.
2. 직전 표본이 없고 중간에 프로세스도 바뀌었습니다.
3. 수집 성공을 뜻합니다. 09:04 행에도 주문 오류 한 건이 있습니다.

</details>

두 종류의 기록을 구별했으니 이번에는 직접 진단해 봅니다. [07 장애 진단과 회복](07-drill.md) →
