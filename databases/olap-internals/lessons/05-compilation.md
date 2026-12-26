# 05. 쿼리 컴파일과 코드 생성 — 쿼리마다 전용 프로그램 만들기

[학습 순서](../learning-path.md) · [← 04 벡터화와 SIMD](04-vectorization-simd.md) · [다음: 06 스케줄링 →](06-scheduling.md)

[용어 사전](../glossary.md#05-컴파일코드-생성) · 원 강의 [#07 Query Compilation & Code Generation](https://www.youtube.com/watch?v=UPQ53hM6AWE) · 필수 논문 [Efficiently Compiling Efficient Query Plans for Modern Hardware (HyPer, VLDB 2011)](https://15721.courses.cs.cmu.edu/spring2024/papers/07-compilation/p539-neumann.pdf)

같은 조건을 수많은 행에 적용한다면 그 조건만 검사하는 프로그램을 미리 만들어 두면 어떨까요? **코드 생성**은 쿼리에 맞는 프로그램을 만들어 반복 작업을 줄입니다. 다만 프로그램을 컴파일하는 데도 시간이 듭니다.

이 강의를 마치면:

- 트리 해석(interpretation)과 코드 생성의 차이를, 같은 조건식을 두 방식으로 실행해 측정합니다.
- Transpilation(C 코드 생성 + gcc)과 JIT(LLVM IR 생성)의 장단점, HyPer의 push 기반 연산자 융합을 설명합니다.
- 컴파일 시간 문제를 푸는 세 가지 방법(적응형 실행, 컴파일 캐시, 아예 포기하고 벡터화)을 실제 시스템 사례로 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 해석(interpretation) | 요리책을 한 줄씩 읽으며 요리 | 표현식 트리를 행마다 따라가며 `switch(node.type)`로 계산 |
| 코드 생성(codegen) | 이 메뉴만 위한 전용 기계를 만듦 | 쿼리에 맞는 소스 코드나 중간 표현(IR)을 만든 뒤 CPU가 실행할 수 있는 기계어로 바꾸는 과정 |
| Transpilation | 다른 언어로 번역해 외부 컴파일러에 맡김 | 쿼리 → C/C++ 소스 → gcc → 공유 라이브러리 로드(HIQUE) |
| JIT | 실행 중에 바로 기계어로 | 쿼리 → LLVM IR → 메모리 안에서 컴파일·실행(HyPer, PostgreSQL JIT) |
| LLVM IR | 컴파일러용 공용 중간 언어 | C보다 낮고 어셈블리보다 높은 수준의 코드, 최적화 패스 적용 가능 |
| 연산자 융합 | 공정 여러 개를 컨베이어 하나로 | 파이프라인 안의 scan·filter·집계를 for 루프 하나로 합침 |
| 적응형 실행 | 일단 손으로 시작, 기계 완성되면 교체 | 바이트코드 인터프리터로 시작해 컴파일 끝나면 morsel 경계에서 교체 |
| 컴파일 캐시 | 만들어 둔 기계를 창고에 보관 | 같은 모양 쿼리의 컴파일 결과를 재사용(Redshift) |

## 2. 구조: 해석 vs 생성 코드

**그림 5-1. 논리 구조: 해석 실행과 코드 생성 비교**

```mermaid
flowchart TB
    subgraph I["해석: 행마다 트리 순회"]
        A["AND"] --> G["&gt;"]
        A --> E["="]
        G --> M["*"] --> Q["qty"]
        M --> P["price"]
        G --> C1["1000"]
        E --> S["status"]
        E --> C2["'paid'"]
    end
    subgraph C["코드 생성: 쿼리 전용 루프"]
        L["for r in rows:<br/>  if r.qty*r.price &gt; 1000<br/>     and r.status == 'paid':<br/>    count += 1"]
    end
    I -- "노드마다 가상 함수 호출·분기" --> X["행 100만 × 노드 9개 = 900만 번 디스패치"]
    C -- "디스패치 0, 레지스터에 값 유지" --> Y["CPU는 비교·곱셈만 실행"]
```

**그림 5-2. 물리 구조: 생성 코드가 만들어져 실행되는 곳**

```mermaid
flowchart TB
    Q["물리 계획"] --> GEN["코드 생성기<br/>계획 → LLVM IR"]
    GEN --> CC{"컴파일 캐시에<br/>같은 계획?"}
    CC -- "없음" --> JIT["LLVM 컴파일<br/>수~수백 ms"]
    CC -- "있음" --> MC
    JIT --> MC[("실행 가능한 기계어<br/>프로세스 메모리")]
    MC --> W1["워커 스레드 1"]
    MC --> W2["워커 스레드 2"]
    JIT -. "끝날 때까지 해석기로<br/>먼저 실행(적응형)" .-> W1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class GEN,JIT,W1,W2 proc
    class MC store
    class CC ctrl
```

| 방식 | 대표 | 장점 | 단점 |
| --- | --- | --- | --- |
| Transpilation | HIQUE(2010), Redshift(C++) | 생성 코드를 사람이 읽고 디버깅 가능 | gcc 프로세스 실행·링크로 수백 ms |
| JIT(LLVM) | HyPer, Umbra, PostgreSQL JIT, SingleStore | 메모리 안에서 바로 컴파일, 더 빠름 | IR 디버깅이 어려움, 여전히 수십~수백 ms |
| 벡터화(코드 생성 없음) | DuckDB, ClickHouse 대부분, Photon, Velox | 미리 컴파일된 primitive라 컴파일 시간 0, 프로파일링 쉬움 | 표현식 사이에 중간 벡터를 만듦 |

강의의 결론은 "둘 다 비슷하게 빠르다"입니다(Kersten et al. VLDB 2018 비교 논문). 차이는 성능보다 **누가 유지보수하느냐**에서 납니다.

## 3. 동작 흐름: HyPer의 push 기반 컴파일과 적응형 실행

HyPer는 파이프라인(블로킹 연산자 사이 구간)마다 중첩 for 루프 하나를 만듭니다. 튜플은 다음 연산자로 "push"되는 동안 CPU 레지스터에 머무르고 메모리에 다시 쓰이지 않습니다.

**그림 5-3. 동작 흐름: HyPer의 push 기반 컴파일과 적응형 실행**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 새 쿼리
    participant BC as 바이트코드 인터프리터
    participant BG as 백그라운드 컴파일러
    participant W as 워커(morsel 처리)
    Q->>BC: 계획을 바이트코드로 번역(수 ms)
    BC->>W: 바로 실행 시작
    Q->>BG: 동시에 LLVM 비최적화 컴파일 시작
    BG-->>W: 완료 → 다음 morsel부터 기계어 함수로 교체
    BG-->>W: 최적화 컴파일까지 끝나면 다시 교체(오래 걸리는 쿼리만 이득)
```

이 방식(Kohn·Leis·Neumann, ICDE 2018)은 실제 사고에서 나왔습니다. HyPer가 Tableau에 인수된 뒤, pgAdmin이 보내는 작은 카탈로그 쿼리들이 실행보다 컴파일에 더 오래 걸려 느려졌습니다.

## 4. 기능 한눈에

| 시스템 | 방식 | 강의 포인트 |
| --- | --- | --- |
| System R(1970s) | 어셈블리 생성 | 내부 API가 바뀔 때마다 깨져서 후속작(SQL/DS, DB2)이 버림 |
| HIQUE(2010) | C 생성 → gcc | 생성 코드가 손으로 최적화한 코드보다 빨랐음 |
| HyPer(2011) | LLVM, push, 연산자 융합 | 미리 C++로 짠 런타임 함수(해시 테이블 등)를 IR에서 호출 |
| Amazon Redshift | C++ 생성 + **전역 컴파일 캐시** | 다른 고객이 이미 컴파일한 조각을 받아 오는 게 컴파일보다 빠름([13강](13-duckdb-yellowbrick-redshift.md)) |
| Spark Tungsten(2015) | JVM 바이트코드 생성 | Databricks Photon(2022)은 **코드 생성을 포기**하고 벡터화 C++로 감([12강](12-cloud-warehouses.md)) |
| PostgreSQL 11+ | LLVM JIT(표현식, tuple deforming) | 비용이 `jit_above_cost`(기본 100,000)를 넘는 쿼리만 |
| ClickHouse | 벡터화 + 자주 쓰는 표현식만 LLVM으로 | `compile_expressions`, 같은 표현식이 `min_count_to_compile_expression`(기본 3)번 나오면 컴파일 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　코드 생성 전후 → 준비 비용과 반복 실행 비용

1. **Skydive에 요청** “이 실습에서 ‘코드 생성 전후’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 트리 해석 vs 생성 코드 (Python 축소판)’입니다.
3. **결과 확인** **준비 비용과 반복 실행 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** "10배 빨라지려면 명령을 90% 줄여야 한다"는 말이 코드 생성의 동기가 되는 이유는?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 5-1. 트리 해석 vs 생성 코드 (Python 축소판)

```bash
olap codegen
```

예상 출력:

<!-- lab: expect -->
```text
생성된 코드: lambda rows: sum(1 for r in rows if (((r['qty'] * r['price']) > 1000) and (r['status'] == 'paid')))
트리 해석    103,393행 일치  0.258초
생성 코드    103,393행 일치  0.014초  (+ 컴파일 0.84ms)  → 18.0배
```

`olap.py`는 같은 조건식 트리를 (1) 행마다 재귀로 평가하고 (2) Python 소스 문자열로 바꿔 `compile()`한 뒤 실행합니다. 결과 행 수는 같고 시간은 15~20배 차이입니다. Python은 함수 호출이 비싸서 차이가 과장되지만, 원리는 HIQUE·HyPer와 같습니다. 컴파일 시간(약 1ms)이 실행 시간보다 훨씬 작을 때만 이득이라는 점도 함께 보세요.

### LAB 5-2. ClickHouse 표현식 JIT 켜고 끄기

ClickHouse는 벡터화 엔진이지만, 긴 산술식은 LLVM으로 함수 하나로 합쳐 컴파일할 수 있습니다. 디스크 읽기의 영향을 빼려고 메모리에서 숫자를 만드는 `numbers()`로 1억 행을 계산합니다.

```bash
Q="SELECT sum(number * 3 + (number % 7) * 5 - (number % 11) + number * number % 13) FROM numbers(100000000)"
for c in 0 1 0 1 0 1; do
  echo -n "compile_expressions=$c: "
  cht "$Q" max_threads=1 compile_expressions=$c min_count_to_compile_expression=0 | sed -n 2p
done
chq "SELECT event, value FROM system.events WHERE event LIKE 'Compile%'"
```

예상 출력(ms는 첫 열):

<!-- lab: expect -->
```text
compile_expressions=0: 1. │ 458 │ 100000000 │ 762.94 MiB │ 4.13 MiB │
compile_expressions=1: 1. │ 334 │ 100000000 │ 762.94 MiB │ 4.86 MiB │
compile_expressions=0: 1. │ 459 │ 100000000 │ 762.94 MiB │ 4.13 MiB │
compile_expressions=1: 1. │ 394 │ 100000000 │ 762.94 MiB │ 4.14 MiB │
compile_expressions=0: 1. │ 408 │ 100000000 │ 762.94 MiB │ 4.13 MiB │
compile_expressions=1: 1. │ 324 │ 100000000 │ 762.94 MiB │ 4.13 MiB │
CompileFunction	5
CompiledFunctionExecute	4587
CompileExpressionsMicroseconds	95945
CompileExpressionsBytes	49152
```

- 컴파일하면 약 25% 빨라집니다. 연산자(곱셈, 나머지, 덧셈)마다 중간 벡터를 만들지 않고 값 하나를 레지스터에 둔 채 식 전체를 계산하기 때문입니다(Photon의 "expression fusion"과 같은 아이디어).
- `CompileExpressionsMicroseconds` 약 10만 µs = **컴파일에 약 0.1초**. 0.4초짜리 쿼리를 수십 ms 줄이려고 0.1초를 쓰면 첫 실행은 손해입니다. 그래서 ClickHouse는 기본값으로 "같은 표현식을 3번 이상 본 뒤에만" 컴파일하고 결과를 캐시합니다(`system.events`는 서버 누적값이라 숫자는 실행 횟수에 따라 다릅니다).

같은 식을 [04강](04-vectorization-simd.md)의 `rnd` 테이블(MergeTree, 2,000만 행)에 걸면 차이가 거의 사라집니다. 그때는 시간 대부분이 디스크 형식을 풀어 읽는 데 쓰이고 식 계산은 일부라서입니다. [08강](08-multiway-joins.md)의 Amdahl의 법칙이 바로 이 상황입니다.

```bash
Q2="SELECT sum(v * 3 + r * 7 - (v % 11)) FROM rnd WHERE r * 2 + 1 < 120"
for c in 0 1; do
  echo -n "rnd, compile_expressions=$c: "
  cht "$Q2" max_threads=1 compile_expressions=$c min_count_to_compile_expression=0 | sed -n 2p
done
```

예상 결과: 두 값 모두 약 270ms로 차이가 오차 범위 안입니다.

### LAB 5-3. 컴파일 캐시를 쓰면 얼마나 아끼나

```bash
olap compilecache
```

예상 출력:

<!-- lab: expect -->
```text
클러스터 50개 × 쿼리 조각 2,000개, 조각 종류 5,000
  로컬 캐시 적중 69.09%
  전역 캐시 적중 26.32%  (로컬 미스 중 85.2%)
  컴파일 필요    4.59%  (예: 건당 2초면 총 9,176초)
```

Redshift 논문(SIGMOD 2022)의 관찰을 축소한 시뮬레이션입니다. 쿼리 "모양"은 고객마다 달라도 조각(세그먼트) 단위로 쪼개면 다른 클러스터가 이미 컴파일한 것이 대부분이라, 실제로 컴파일하는 쿼리는 소수입니다.

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| 컴파일 시간 | LLVM 최적화 패스는 수십~수백 ms. 짧은 쿼리는 실행보다 컴파일이 김 | 적응형 실행, 캐시, 임계 비용(PG `jit_above_cost`) |
| 디버깅·프로파일링 | 생성 코드에는 소스 줄 번호가 없음. `perf` 결과가 익명 함수로 뭉침 | 생성 코드 덤프 기능, 인터프리터 모드로 재현 |
| 인력 | LLVM IR을 다루는 엔지니어는 드묾 | Photon은 이 이유로 벡터화 선택 |
| 내부 API 변화 | 생성 코드가 엔진 내부 구조에 강하게 묶임 | System R 교훈: 런타임 함수 경계를 좁게 유지 |
| 보안 | 실행 중 기계어 생성(W^X 정책과 충돌 가능) | 별도 컴파일 프로세스, 서명된 캐시 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| LAB 5-2에서 0과 1의 차이가 없음 | `system.events`에 `CompileFunction`이 0인지 | `min_count_to_compile_expression=0`을 빠뜨렸는지 확인. 표현식이 너무 단순하면 컴파일 대상이 아님. 테이블을 읽는 쿼리면 읽기 시간에 가려짐 |
| `rnd` 테이블이 없다는 오류 | `chq "EXISTS TABLE rnd"` | [04강](04-vectorization-simd.md) LAB 4-3의 ClickHouse 부분 실행 |
| 실행할 때마다 ms가 들쭉날쭉 | 다른 프로세스 부하 | 각 설정을 2~3번 실행해 작은 값을 비교 |

## 확인 문제

1. "10배 빨라지려면 명령을 90% 줄여야 한다"는 말이 코드 생성의 동기가 되는 이유는?
2. HIQUE의 transpilation이 HyPer의 LLVM JIT보다 느린 지점은 어디인가?
3. HyPer의 적응형 실행이 morsel 경계에서 함수를 바꾸는 이유는?
4. LAB 5-2에서 컴파일이 0.14초 걸렸다. 이 쿼리를 한 번만 실행한다면 켜는 게 이득인가?
5. Databricks가 Photon에서 코드 생성을 포기한 이유 두 가지는?

<details><summary>답</summary>

1. I/O가 프리페치와 빠른 저장 장치로 숨겨지면서 남은 병목이 CPU 명령 수이기 때문입니다. 해석 방식은 값 하나 계산에도 디스패치·분기 명령이 많아서, 그것을 없애는 것이 명령을 크게 줄이는 방법입니다.
2. 별도 gcc 프로세스를 띄우고, 헤더를 파싱하고, 링크해서 공유 라이브러리를 로드하는 단계입니다. 수백 ms가 듭니다.
3. morsel은 독립적인 작업 단위라서, 한 morsel을 끝낸 뒤 다음 morsel부터 다른 구현을 써도 결과가 섞이지 않습니다. 실행을 멈추지 않고 갈아탈 수 있는 안전한 지점입니다.
4. 아닙니다. 아낀 시간(약 0.1초)보다 컴파일 시간(0.14초)이 깁니다. 그래서 기본값은 같은 표현식을 3번 본 뒤에 컴파일합니다.
5. 벡터화 C++ 엔진은 다룰 수 있는 엔지니어가 훨씬 많고, 프로파일링·디버깅이 쉬워 유지보수 비용이 낮습니다. 성능 차이는 크지 않았습니다.

</details>
