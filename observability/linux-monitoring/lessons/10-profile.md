# 10. perf와 플레임 그래프에서 어떤 함수를 먼저 볼까요?

← [09 스레드의 시간](09-thread.md) · [Linux 모니터링](../README.md) · [11 메모리와 파일 읽기](11-cache.md) →

주문 코드에서 가장 넓은 막대는 전체 표본의 100%를 차지하는 `request`입니다. 그런데 이 함수 안에서 직접 계산하는 부분을 찾으니 표본이 한 개도 없습니다. 왜 두 결과가 다를까요?

[용어 사전](../glossary.md) · [CPU 플레임 그래프](https://www.brendangregg.com/FlameGraphs/cpuflamegraphs.html) · [perf 예제](https://www.brendangregg.com/perf.html) · [Python 프로파일러](https://docs.python.org/3.12/library/profile.html)

2판 6장과 13장을 연결합니다. CPU 표본과 함수 호출 횟수를 구별하고, 어떤 코드를 먼저 살펴볼지 근거를 붙여 결정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 호출 스택 | 지금 일까지 이어진 요청의 순서 | 현재 함수와 그 함수를 호출한 상위 함수들의 경로 |
| 표본 | 일하는 순간에 찍은 사진 한 장 | 선택한 사건이나 시점에 수집한 관측값 |
| 플레임 그래프 | 같은 경로를 모아 쌓은 막대 | 함수가 다른 함수를 호출한 순서를 층으로 쌓고 각 경로에서 모인 표본의 비중을 막대 너비로 나타낸 그림 |
| 자체 표본 | 그 자리에서 직접 처리한 일 | 스택의 맨 끝이 해당 함수인 표본 |

## 2. 구조

**그림 10-1. 물리 구조: 함수 호출 기록과 CPU 표본의 수집 위치**

```mermaid
flowchart TB
    A["주문 프로세스"] -->|"함수 호출과 반환"| P["Python cProfile"]
    A -->|"CPU에서 실행"| C["CPU"]
    C -->|"선택한 사건의 표본"| L["Linux perf"]
    P --> R["호출 횟수 표"]
    L --> S["스택별 표본"]
```

**그림 10-2. 논리 구조: 예제 CPU 표본 100개의 분배**

```mermaid
flowchart TB
    R["request 100"] --> S["serve 80"]
    R --> T["send 20"]
    S --> A["sum 60"]
    S --> B["encode 15"]
    S --> O["serve 자체 5"]
```

## 3. 동작 흐름

**그림 10-3. 동작 흐름: 같은 호출 경로를 합치는 과정**

```mermaid
sequenceDiagram
    participant W as 주문 스레드
    participant P as 표본 수집기
    participant R as 분석자
    W->>P: request, serve, sum
    W->>P: request, serve, encode
    P-->>R: 공통 경로별 표본 수
    R->>R: 상위 함수 포함 수와 자체 수 비교
```

CPU 표본을 일정한 빈도로 수집했다고 가정합니다. `request → serve → sum`이 한 번 관측되면 세 함수 모두 **포함 표본**에 1을 더하고, 자체 표본은 `sum`에만 더합니다. 같은 깊이의 막대는 공통 조상 아래에서 묶입니다. 가로 위치로 실행 시각을 추정할 수 없습니다.

아래 플레임 그래프는 실습용 CPU 표본 100개를 그린 것입니다. 아래에서 위로 호출을 따라가세요. 가장 아래 막대는 전체 요청 경로이고 맨 위의 빈 곳은 더 깊은 함수가 관측되지 않은 부분입니다.

<figure style="margin:1.5em auto;max-width:42rem">
  <div role="img" aria-label="request 100개 중 serve 80개와 send 20개. serve 80개 중 sum 60개, encode 15개, serve 자체 5개" style="display:grid;grid-template-columns:60fr 15fr 5fr 20fr;text-align:center;color:#381d0c;font:bold clamp(10px,2.35vw,14px)/2.4 monospace">
    <div style="grid-column:1;background:#f8af57;box-shadow:inset 0 0 0 1px #a4501c">sum 60</div>
    <div style="grid-column:2;background:#ffdc83;box-shadow:inset 0 0 0 1px #a4501c">encode</div>
    <div style="grid-column:1/4;background:#ffca79;box-shadow:inset 0 0 0 1px #a4501c">serve 80</div>
    <div style="grid-column:4;background:#f89c71;box-shadow:inset 0 0 0 1px #a4501c">send 20</div>
    <div style="grid-column:1/5;background:#f38d55;box-shadow:inset 0 0 0 1px #a4501c">request 100</div>
  </div>
  <figcaption>표본 100개 중 encode는 15개입니다. 그 오른쪽으로 serve 막대가 5개만큼 더 이어집니다.</figcaption>
</figure>

이 예제에서 `sum`이 차지하는 비율은 전체의 60%, `serve`를 거친 표본의 75%입니다. 80%와 60%를 더하면 같은 표본을 두 번 셉니다. 색은 막대의 구분을 돕습니다.

## 4. 기능 한눈에

| 확인할 것 | 도구 또는 필드 | 읽는 방법 |
| --- | --- | --- |
| 전체 비용 | [perf stat](https://man7.org/linux/man-pages/man1/perf-stat.1.html) | 명령 전체의 task-clock, 문맥 전환 등 사건 수 집계 |
| 실행 경로 | [perf record](https://man7.org/linux/man-pages/man1/perf-record.1.html) `-g`, `perf report` | 호출 경로를 포함해 표본을 저장하고 함수별 비중 확인 |
| Python 호출 | `cProfile -s calls` | 호출 횟수 순으로 정렬. `tottime`은 하위 함수 시간 제외, `cumtime`은 포함 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　함수별 표본 수 → 넓은 구간이 가리키는 호출 경로

1. **Skydive에 요청** “이 실습에서 ‘함수별 표본 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 10-1. CPU 표본 직접 합치기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `request inclusive=100 self=0`인지 확인하세요. “**넓은 구간이 가리키는 호출 경로**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 막대의 오른쪽 끝은 가장 늦은 시각인가요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 터미널에서 실행합니다. 새로 열었다면 저장소 루트에서 `source observability/linux-monitoring/labs/env.sh`를 먼저 실행하세요.

### LAB 10-1. CPU 표본 직접 합치기

[실습 코드](../labs/systems.py)의 `stacks`에 교육용 경로 네 개가 있습니다. `sum`까지 간 60개, `encode`까지 간 15개, `serve`에서 끝난 5개, `send`까지 간 20개입니다. 실제 커널에서 채집한 값과 구분하세요.

```bash
systems_lab stacks
```

<!-- lab: expect match=exact -->
```text
request inclusive=100 self=0
serve inclusive=80 self=5
sum inclusive=60 self=60
encode inclusive=15 self=15
send inclusive=20 self=20
```

모든 `self`를 더하면 100입니다. 이제 실제 주문 프로그램에서 `sum`이 왜 반복되는지 확인합니다.

### LAB 10-2. 실제 호출과 표본의 차이

저장소 루트에서 실행하세요. `A`는 120ms 동안 계산을 반복하는 조회를 세 번 합니다. `time.monotonic`과 `builtins.sum`의 `ncalls`를 비교하세요.

```bash
python3 -B -m cProfile -s calls observability/linux-monitoring/labs/orders.py A | sed -n '1,12p'
```

<!-- lab: expect -->
```text
ok=3/3
function calls
ncalls
```

한 번의 실측에서 시계 조회 1,307,475회와 합계 계산 1,307,472회가 보였습니다. [반복문](../labs/orders.py)은 합계를 매번 구하고 종료 시각도 확인합니다. 합계를 빠르게 만들어도 마감 시각까지 반복 횟수가 늘 수 있습니다. 최적화 전에는 **반복 횟수와 실행 시간 중 무엇이 고정됐는지** 확인하세요.

개인 Linux에서 `perf` 사용이 이미 허용된 경우, 같은 명령을 `perf stat -e task-clock,context-switches -- python3 -B observability/linux-monitoring/labs/orders.py A`로 비교할 수 있습니다. 인터프리터 시작과 세 요청을 포함한 값입니다. 이 선택 단계는 자동 실습과 별개입니다. 일반 네이티브 스택에서 Python 함수명이 그대로 보인다고 가정하지 마세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 표본 100개 | 드문 경로는 빠질 수 있음 | 다른 구간에도 같은 경로가 보이는지 확인 |
| 프로파일러 자체 비용 | 매 호출에 관측 비용이 더해짐 | 성능 비교는 도구를 끄고 별도 실행 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| perf 사용 불가 | 도구나 이벤트 접근 권한이 없음 | 권한 변경 없이 첫 두 실습 사용 |
| 호출 수가 예시와 다름 | 실행 속도와 관측 비용 차이 | 정확한 수보다 두 함수의 반복 관계를 비교 |

## 확인 문제

1. 막대의 오른쪽 끝은 가장 늦은 시각인가요?
2. 호출 횟수가 100만이면 CPU도 100만 표본인가요?
3. 대기하는 B가 CPU 표본에 드물게 보이면 어떻게 조사할까요?

<details markdown="1">
<summary>답과 해설</summary>

1. 경로를 합친 그림이므로 시간 순서를 복원할 수 없습니다.
2. 호출 횟수와 표본을 얻는 빈도가 다릅니다.
3. 깨어난 시각과 CPU 배치 시각을 비교합니다.

</details>

CPU 표본에 파일 읽기가 보여도 실제 저장장치에 요청이 갔는지는 따로 봐야 합니다. [11 메모리와 파일 읽기](11-cache.md) →
