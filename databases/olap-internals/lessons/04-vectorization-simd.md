# 04. 벡터화와 SIMD — 명령 하나로 값 여러 개

[학습 순서](../learning-path.md) · [← 03 실행 모델](03-execution-models.md) · [다음: 05 코드 생성 →](05-compilation.md)

[용어 사전](../glossary.md#04-벡터화simd) · 원 강의 [#06 Vectorized Query Execution Using SIMD](https://www.youtube.com/watch?v=yU1S8gwjGEw) (79분) · 필수 논문 [Make the Most out of Your SIMD Investments (VLDBJ 2020)](https://15721.courses.cs.cmu.edu/spring2024/papers/06-vectorization/lang-vldbj2020.pdf)

**SIMD**는 CPU 명령 하나로 여러 값을 동시에 처리합니다. 512비트 공간에는 32비트 정수 16개가 들어갑니다. 조건을 통과한 값이 몇 개뿐이라면 남은 공간은 어떻게 쓸까요? 빈자리를 채우는 과정과 데이터를 옮기는 데 드는 시간을 살펴봅니다.

이 강의를 마치면:

- horizontal·vertical 벡터화, AVX-512의 mask 레지스터, selective load/store·compress/expand·gather/scatter를 그림으로 설명합니다.
- 자동 벡터화·컴파일러 힌트·intrinsics 세 가지 방법의 장단점을 말합니다.
- 내 CPU의 SIMD 지원과 엔진의 빌드 대상을 확인하고, 필터 선택도에 따라 시간이 변하지 않는 것(branchless)을 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SIMD | 도장 16개를 한 번에 찍는 판 | Single Instruction, Multiple Data. 레지스터 하나에 값 여러 개 |
| 레인(lane) | 도장 판의 칸 | CPU가 여러 값을 동시에 계산할 때 값 하나가 들어가는 자리 |
| SSE / AVX2 / AVX-512 | 판 크기 128 / 256 / 512비트 | 인텔·AMD x86 SIMD 확장 세대 |
| Mask 레지스터 | 칸별 on/off 스위치 | AVX-512에서 어떤 레인에만 연산을 적용할지 지정 |
| Vertical 벡터화 | 두 줄을 칸끼리 더하기 | 두 레지스터의 같은 레인끼리 연산(가장 흔함) |
| Horizontal 벡터화 | 한 줄 안의 칸을 다 더하기 | 레지스터 하나 안 원소끼리 연산(합계 마무리, 해시 버킷 비교) |
| Compress / Expand | 빈칸 없이 왼쪽으로 몰기 / 다시 펼치기 | mask가 1인 레인만 앞으로 모으기 / 반대 |
| Gather / Scatter | 여기저기서 모아 오기 / 흩뿌리기 | 인덱스 벡터가 가리키는 메모리 위치들을 한 번에 읽기·쓰기 |
| Branchless | 갈림길 대신 계산으로 | `if` 대신 `pos += (조건)`처럼 항상 같은 명령을 실행 |
| Downclocking | 과열 방지로 속도 낮춤 | 무거운 AVX-512 명령을 많이 쓰면 일부 인텔 CPU가 클럭을 낮춤 |

## 2. 구조: SIMD 비교 → 비트마스크 → compress

**그림 4-1. 물리 구조: 8레인 SIMD 비교와 compress**

```mermaid
flowchart LR
    subgraph IN["입력 벡터 (8레인)"]
        a["12 | 3 | 40 | 7 | 25 | 1 | 33 | 9"]
    end
    subgraph CMP["SIMD 비교: x > 10"]
        m["1 | 0 | 1 | 0 | 1 | 0 | 1 | 0"]
    end
    subgraph OUT["compress (mask=1만 앞으로)"]
        o["12 | 40 | 25 | 33 | _ | _ | _ | _"]
    end
    IN --> CMP --> OUT
    CMP --> POP["popcount(mask)=4<br/>다음 쓸 위치 += 4"]
```

**그림 4-2. 논리 구조: 필터 결과를 selection vector로 넘기기**

```mermaid
flowchart LR
    IN["입력 벡터<br/>값 8개"] --> CMP["술어 x > 10"]
    CMP --> M["비트마스크<br/>10101010"]
    M --> SV["selection vector<br/>위치 0, 2, 4, 6"]
    SV --> NX["다음 연산자<br/>선택된 위치만 처리"]
    M -. "또는 compress로<br/>값 자체를 앞으로 모음" .-> NX
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class IN,SV store
    class CMP,NX proc
```

| 방법 | 어떻게 | 장점 | 단점 |
| --- | --- | --- | --- |
| 자동 벡터화 | 단순한 for 루프를 컴파일러가 바꿔 줌 | 코드가 이식성 있음 | 포인터가 겹칠지(aliasing) 몰라서 보수적으로 포기하는 일이 많음 |
| 컴파일러 힌트 | `restrict`, `#pragma ivdep` | 코드 변경 작음 | 약속을 어기면 틀린 결과 |
| 명시적(intrinsics) | `_mm512_cmpgt_epi32_mask` 같은 함수 직접 호출 | 원하는 대로 최적화 | CPU별 코드, 유지보수 부담 |

강의의 실험(Vectorwise식 primitive를 컴파일러가 얼마나 자동 벡터화하나)에서는 일부 primitive만 자동으로 바뀌었습니다. 그래서 고성능 엔진은 핫스팟만 intrinsics로 따로 씁니다.

## 3. 동작 흐름: Relaxed Operator Fusion과 vector refill

필터를 지나면 벡터의 일부 레인만 살아남습니다. 그대로 다음 연산(예: 해시 probe)으로 보내면 SIMD 레인이 놀게 됩니다.

**그림 4-3. 동작 흐름: Relaxed Operator Fusion과 vector refill**

```mermaid
sequenceDiagram
    autonumber
    participant S as 스캔(SIMD 비교)
    participant B as 단계 사이 버퍼
    participant H as 해시 probe(SIMD gather)
    S->>B: 살아남은 4개만 compress해서 넣음
    S->>B: 다음 벡터에서 살아남은 5개 추가
    B->>B: 16개(레인 수)가 찰 때까지 모음
    B->>H: 꽉 찬 레지스터로 probe → 레인 낭비 없음
```

- **Relaxed Operator Fusion(ROF, CMU 2017)**: HyPer처럼 연산자를 하나의 루프로 융합하되, 단계 사이에 작은 버퍼를 두어(완화) SIMD 레지스터를 채운 뒤 넘깁니다.
- **Vector refill(필수 논문)**: 빈 레인을 다음 입력으로 채우는 방법(buffered, partial)을 비교했습니다.

## 4. 기능 한눈에

| 기법 | 핵심 | 강의 포인트 |
| --- | --- | --- |
| AVX-512 (2017) | 512비트, mask 레지스터, compress/expand 명령 | 그전에는 DB가 비트마스크를 별도 레지스터로 직접 관리해야 했음 |
| Downclocking | 무거운 AVX-512 명령이 많으면 인텔 CPU가 클럭을 낮춤 | 컴파일러가 AVX2를 선호하는 이유. 인텔 소비자용 CPU는 AVX-512를 꺼 둠. AMD는 256비트 2개로 구현해 이 문제가 작음 |
| SIMD 스캔 | branchless 비교 → mask → compress로 통과 위치 기록 | 선택도와 무관하게 일정한 시간 |
| 벡터화 해시 테이블 | 버킷당 키 4개 → 찾는 키를 4번 복제해 한 번에 비교(horizontal) | 또는 키 여러 개를 gather로 동시에 probe(vertical) |
| Bit slicing | 비트 위치별 저장 → popcount로 집계 | [02강](02-encoding-compression.md) LAB 2-6 |
| 이론 vs 현실 | 32코어 × 4레인 = 128배(이론) | 레지스터 입출력·메모리 대역폭 때문에 실제는 훨씬 작음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　벡터 너비와 반복 연산 → 동일한 결과를 만드는 데 든 연산 시간

1. **Skydive에 요청** “이 실습에서 ‘벡터 너비와 반복 연산’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 내 CPU가 지원하는 SIMD’입니다.
3. **결과 확인** **동일한 결과를 만드는 데 든 연산 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 컴파일러가 단순한 z&#91;i&#93; = x&#91;i&#93; + y&#91;i&#93; 루프를 자동 벡터화하지 못하는 경우는 언제인가요?

실행기 계획 · 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 4-1. 내 CPU가 지원하는 SIMD

```bash
grep -o -w 'sse4_2\|avx\|avx2\|avx512f\|avx512bw\|avx512vl' /proc/cpuinfo | sort | uniq -c
```

출력 예시(이 코스를 검증한 4 vCPU 클라우드 머신):

```text
      4 avx
      4 avx2
      4 avx512bw
      4 avx512f
      4 avx512vl
      4 sse4_2
```

숫자 4는 코어 수입니다. `avx512f`가 없으면 AVX2까지만 쓸 수 있는 CPU입니다(최근 인텔 소비자용 CPU 다수).

### LAB 4-2. 엔진은 어떤 CPU를 대상으로 빌드됐나

```bash
chq "SELECT name, substring(value, 1, 160) FROM system.build_options WHERE name = 'CXX_FLAGS'"
```

`-march=x86-64-v3`가 보입니다. x86-64-v3는 AVX2·FMA·BMI2를 기본으로 쓰는 등급이라, 이 버전의 ClickHouse 공식 이미지는 **AVX2가 없는 CPU에서는 돌지 않습니다**. AVX-512 코드는 실행 중 CPU를 확인해 골라 쓰는(dispatch) 일부 함수에만 들어 있습니다.

### LAB 4-3. 선택도가 바뀌어도 시간이 같다 (branchless 확인)

```bash
dq "CREATE OR REPLACE TABLE rnd AS
    SELECT (hash(i) % 100)::UTINYINT AS r, i AS v FROM range(20000000) t(i)"
for s in 1 10 50 90 99; do
  echo -n "DuckDB 선택도 $s%: "; dqt "SET threads = 1; SELECT sum(v) FROM rnd WHERE r < $s" | tail -1
done

chq "DROP TABLE IF EXISTS rnd"
chq "CREATE TABLE rnd ENGINE = MergeTree ORDER BY tuple() AS
     SELECT toUInt8(cityHash64(number) % 100) AS r, number AS v FROM numbers(20000000)"
for s in 1 10 50 90 99; do
  echo -n "ClickHouse 선택도 $s%: "; cht "SELECT sum(v) FROM rnd WHERE r < $s" max_threads=1 | sed -n 2p
done
```

| 선택도 | DuckDB real(초) | ClickHouse(ms) |
| --- | --- | --- |
| 1% | 약 0.06 | 약 260 |
| 10% | 약 0.045 | 약 220 |
| 50% | 약 0.046 | 약 225 |
| 90% | 약 0.049 | 약 225 |
| 99% | 약 0.06 | 약 260 |

분기로 구현했다면 50% 근처에서 분기 예측이 가장 많이 틀려 시간이 솟아야 합니다(Vectorwise 논문의 아치형 그래프). 두 엔진 모두 평평합니다. 필터를 **branchless + SIMD 비교**로 처리하기 때문입니다. (ClickHouse가 느린 것은 MergeTree 디스크 형식을 풀어서 읽기 때문이고, DuckDB는 이 테이블을 메모리에 있는 압축 형식에서 바로 읽습니다.)

### LAB 4-4. SIMD 없이도 같은 일을: bit slicing 다시 보기

```bash
olap bitslice --rows 20000 --width 16
```

16비트 값 2만 개의 합과 `v < 32768` 개수를 슬라이스 비트맵만으로 계산합니다. CPU에 popcount 명령이 있으면 64개 값을 명령 하나로 셉니다. "값을 하나씩 꺼내지 않고 한꺼번에"라는 SIMD의 생각을 저장 형식으로 옮긴 것입니다.

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| AVX-512 downclocking | 일부 인텔 CPU에서 다른 코드까지 느려짐 | 엔진은 AVX2 기본 + 일부만 AVX-512, 클라우드 인스턴스 세대 확인 |
| CPU마다 지원 명령이 다름 | 같은 바이너리가 어떤 서버에선 `Illegal instruction` | 런타임 dispatch, 최소 요구 CPU 확인(LAB 4-2) |
| 데이터 이동 비용 | 레지스터 입출력·메모리 대역폭이 병목이면 SIMD 효과 작음 | 압축된 데이터 위에서 바로 연산, 캐시 크기 벡터 |
| 가변 길이 데이터(문자열) | 레인에 그대로 안 들어감 | dictionary 코드·고정 길이 prefix(German string)로 비교 |
| ARM(Graviton)은 다른 명령 집합 | NEON(128비트), SVE | 엔진이 ARM용 경로를 따로 가짐 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 컨테이너가 `Illegal instruction`으로 종료 | LAB 4-1에서 avx2 지원 여부, 오래된 VM 세대 |
| 같은 쿼리가 서버마다 속도가 크게 다름 | CPU 모델·SIMD 지원(`lscpu`), 하이퍼바이저가 AVX-512를 막았는지 |
| 선택도에 따라 시간이 크게 변함 | 필터가 UDF·복잡한 표현식이라 벡터화되지 않는지([09강](09-udf-networking.md)) |

## 확인 문제

1. vertical과 horizontal 벡터화의 예를 하나씩 드세요.
2. 컴파일러가 단순한 `z[i] = x[i] + y[i]` 루프를 자동 벡터화하지 못하는 경우는 언제인가요?
3. 필터 뒤에 버퍼를 두는 ROF가 해결하는 문제는?
4. LAB 4-3의 결과가 평평하다는 사실에서 무엇을 알 수 있나요?

<details><summary>답</summary>

1. vertical: 두 열 price와 qty를 레인끼리 곱하기. horizontal: 레지스터 하나에 든 부분합 16개를 하나로 더하기, 해시 버킷의 키 4개와 찾는 키를 한 번에 비교하기.
2. x, y, z가 같은 메모리를 가리킬 수 있는지(aliasing) 컴파일러가 모를 때입니다. 겹치면 결과가 달라지므로 보수적으로 스칼라 코드를 냅니다. `restrict`로 겹치지 않는다고 알려 주면 벡터화합니다.
3. 필터 뒤 살아남은 행이 적어 SIMD 레인 대부분이 비는 문제입니다. 버퍼에 모아 레지스터를 가득 채운 뒤 다음 단계(probe 등)로 넘깁니다.
4. 필터가 분기 예측에 의존하지 않는다는 것, 즉 branchless(또는 SIMD 비교 + mask)로 구현되어 있다는 것입니다.

</details>
