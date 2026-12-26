# 07. 병렬 해시 조인 — 가장 비싼 연산을 코어 여러 개로

[학습 순서](../learning-path.md) · [← 06 스케줄링](06-scheduling.md) · [다음: 08 다중 조인 →](08-multiway-joins.md)

[용어 사전](../glossary.md#07-병렬-해시-조인) · 원 강의 [#09 Parallel Hash Join Algorithms](https://www.youtube.com/watch?v=S40K8iGa8Ek) · 필수 논문 [An Experimental Comparison of Thirteen Relational Equi-Joins in Main Memory (SIGMOD 2016)](https://15721.courses.cs.cmu.edu/spring2024/papers/09-hashjoins/schuh-sigmod2016.pdf)

고객 표에 주문을 연결할 때는 한쪽 표로 **해시 테이블**을 만들고 다른 쪽에서 같은 키를 찾습니다. 어느 쪽으로 만들면 메모리를 적게 쓸까요? 여러 코어가 표를 공유하는 방식과 키를 기준으로 먼저 나누는 방식을 비교합니다.

이 강의를 마치면:

- 해시 조인의 세 단계(partition·build·probe)와 radix 파티셔닝의 히스토그램·prefix sum을 설명합니다.
- 해시 테이블 다섯 가지(chained, linear probing, Robin Hood, Hopscotch, Cuckoo)의 차이를 탐색 거리로 측정합니다.
- ClickHouse의 조인 알고리즘 5가지와 build 쪽 선택이 시간·메모리를 몇 배 바꾸는지 직접 잽니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Build | 출석부 만들기 | 한쪽 표의 키로 해당 행을 빠르게 찾을 수 있도록 해시 테이블을 미리 만드는 단계 |
| Probe | 출석부에서 이름 찾기 | 다른 쪽 표를 읽으면서 각 행의 키와 일치하는 행을 해시 테이블에서 찾는 단계 |
| Partition | 성씨별로 반 나누기 | 두 테이블을 같은 해시 함수로 쪼개 같은 조각끼리만 조인 |
| Radix partition | 키 하위 비트로 반 배정 | 해시값의 하위 몇 비트로 파티션 번호를 정함. 히스토그램 → prefix sum → 정확한 위치에 한 번만 씀 |
| Linear probing | 자리 있으면 옆자리 | 충돌하면 다음 슬롯을 차례로 확인 |
| Robin Hood | 먼 데서 온 손님에게 자리 양보 | 원래 자리에서 더 멀리 밀려난 키가 슬롯을 빼앗음 → 최악 거리 감소 |
| Cuckoo | 뻐꾸기처럼 밀어내기 | 해시 함수 2개, 자리가 차면 기존 키를 다른 자리로 쫓아냄. 조회는 최대 2곳 |
| Hopscotch | 이웃 칸 안에 보장 | 키가 원래 위치에서 정해진 거리(예: 32칸) 안에만 있게 유지 |
| 채움 비율(load factor) | 좌석 점유율 | 키 수 / 슬롯 수. 높을수록 메모리 절약, 충돌 증가 |

## 2. 구조: radix 파티션 해시 조인

**그림 7-1. 논리 구조: radix 파티션 해시 조인 단계**

```mermaid
flowchart LR
    subgraph R["작은 테이블 R"]
        r["행들"]
    end
    subgraph S["큰 테이블 S"]
        s["행들"]
    end
    r -- "1. 히스토그램<br/>2. prefix sum<br/>3. 하위 비트로 분배" --> RP["R0 R1 R2 R3"]
    s -- "같은 해시로 분배" --> SP["S0 S1 S2 S3"]
    RP -- "파티션마다 build<br/>(L2 캐시 크기)" --> HT["해시 테이블 0~3"]
    SP -- "같은 번호끼리 probe" --> HT
    HT --> OUT["조인 결과"]
```

**그림 7-2. 물리 구조: 파티션을 CPU 캐시에 맞추는 이유**

```mermaid
flowchart TB
    subgraph CORE["CPU 코어"]
        L1[("L1 캐시 · TLB")]
        L2[("L2 캐시<br/>파티션 하나의 해시 테이블")]
    end
    L3[("L3 캐시 (코어 공유)")]
    DRAM[("메모리<br/>R·S 파티션 전체")]
    DRAM -- "파티션 i 하나만 올림" --> L3 --> L2
    L2 -- "probe가 캐시 안에서 끝남" --> L1
    NP["파티션 안 한 큰 해시 테이블"] -. "무작위 접근마다 캐시·TLB 미스" .-> DRAM
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class L1,L2,L3,DRAM store
    class NP ext
```

| 방식 | 대표 | 장점 | 단점 |
| --- | --- | --- | --- |
| No-partition(공유 해시 테이블) | Blanas 2011, 대부분 시스템 기본 | 단순, 추가 패스 없음 | 테이블이 캐시보다 크면 probe마다 캐시·TLB 미스 |
| Radix partition | Balkesen 2013 | 파티션이 캐시에 들어가 probe가 빠름 | 데이터를 한 번 더 씀, 파티션 수·패스 수 튜닝 필요(TLB 엔트리 수 한도) |
| Sort-merge | MPSM 등 | 정렬된 입력이면 매우 빠름, 메모리 적음 | 정렬이 비쌈 |

Umbra 팀(Bandle 2021)은 "radix가 전체 시스템 안에서도 빠를 수 있지만 **언제 켤지 판단하기가 어렵다**"고 결론 냈습니다. 실제 TPC-H에서 조인이 차지하는 시간 비중도 생각보다 작습니다.

## 3. 동작 흐름: radix 파티셔닝이 래치 없이 병렬로 쓰는 법

**그림 7-3. 동작 흐름: radix 파티셔닝이 래치 없이 병렬로 쓰는 법**

```mermaid
sequenceDiagram
    autonumber
    participant T as 스레드 4개
    participant H as 히스토그램
    participant O as 출력 배열
    T->>H: 1패스: 각자 맡은 행의 파티션별 개수만 셈
    H->>H: prefix sum으로 (파티션, 스레드)마다 시작 위치 계산
    H-->>T: "스레드 2는 파티션 5의 1,280번부터 써라"
    T->>O: 2패스: 정해진 위치에 바로 씀 (래치·재할당 없음)
    Note over T,O: 쓰기는 software write-combine 버퍼에 모았다가<br/>캐시를 거치지 않는 streaming store로
```

## 4. 기능 한눈에

| 해시 테이블 | 충돌 처리 | 강의 포인트 |
| --- | --- | --- |
| Chained | 버킷마다 연결 리스트 | HyPer는 64비트 포인터의 상위 16비트에 작은 bloom filter를 넣어 빈 체인을 바로 건너뜀 |
| Linear probing | 다음 슬롯 | 가장 단순하고 캐시 친화적. Schuh 논문의 "대부분 충분"의 주인공 |
| Robin Hood | 거리 큰 키가 자리 차지 | 평균은 같고 **최대 거리**가 줄어듦 |
| Hopscotch | 이웃 범위 보장 | 꽉 차면 테이블을 키움 |
| Cuckoo | 해시 2개, 쫓아내기 | probe가 O(1) 보장, 삽입이 비쌀 수 있음(순환 시 재해시) |
| 해시 함수 | xxHash, CityHash, CRC32(하드웨어 명령) | 암호학적 해시는 불필요. 빠르고 충돌 적으면 됨 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조인 키의 분포 → 파티션별 건수와 가장 무거운 작업

1. **Skydive에 요청** “이 실습에서 ‘조인 키의 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 해시 테이블 탐색 거리’입니다.
3. **결과 확인** **파티션별 건수와 가장 무거운 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** radix 파티셔닝에서 히스토그램과 prefix sum을 먼저 계산하는 이유는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 7-1. 해시 테이블 탐색 거리

키 16,384슬롯 테이블에 채움 비율을 바꿔 가며 넣고, 키를 찾을 때 원래 위치에서 몇 칸 이동했는지 셉니다.

```bash
olap hashtable
```

예상 출력(90% 부분):

<!-- lab: expect -->
```text
채움 비율 50%: 키 8,192개
  linear probing  평균 거리  0.49  최대  28
  robin hood      평균 거리  0.49  최대   7
  chaining        평균 체인  1.49  최대   5
채움 비율 70%: 키 11,468개
  linear probing  평균 거리  1.17  최대  59
  robin hood      평균 거리  1.17  최대  12
  chaining        평균 체인  1.71  최대   9
채움 비율 90%: 키 14,745개
  linear probing  평균 거리  4.50  최대 596
  robin hood      평균 거리  4.50  최대  28
  chaining        평균 체인  1.90  최대   7
```

평균 거리는 Robin Hood와 linear probing이 **정확히 같습니다**(키들의 거리 합은 배치 순서와 무관). Robin Hood는 그 합을 고르게 나눠 **최악의 경우**를 596에서 28로 줄입니다. 채움 비율 50%에서는 linear probing도 최대 28이라, 메모리를 넉넉히 쓰면 단순한 방식으로 충분하다는 논문 결론과 맞습니다.

### LAB 7-2. radix 파티셔닝을 직접 돌려 보기

```bash
olap radix
```

예상 출력:

<!-- lab: expect -->
```text
200,000개 키 → 16개 파티션(하위 4비트), 스레드 4개
파티션 크기 최소 12,346 / 최대 12,642 / 평균 12,500
출력 배열이 파티션 순서로 정확히 채워졌나: True
```

스레드 4개가 히스토그램 → prefix sum으로 각자 쓸 위치를 미리 알고 한 번에 썼는데, 결과 배열이 파티션 순서로 빈틈없이 채워졌습니다. 래치가 하나도 필요 없었다는 뜻입니다.

### LAB 7-3. ClickHouse 조인 알고리즘 5가지

환불·취소 주문만 담은 작은 테이블(약 25만 행)을 만들고, 매출 500만 행과 조인합니다. ClickHouse 테이블이 없으면 [00강](00-overview.md)의 `olap_up`, `olap_ch_load`를 먼저 실행하세요.

```bash
chq "DROP TABLE IF EXISTS refunds"
chq "CREATE TABLE refunds ENGINE = MergeTree ORDER BY sale_id AS
     SELECT sale_id, price AS refund_amount FROM sales WHERE status <> 'paid'"
Q="SELECT count(), sum(r.refund_amount) FROM sales s JOIN refunds r ON s.sale_id = r.sale_id"
chq "$Q"
for a in hash parallel_hash grace_hash partial_merge full_sorting_merge; do
  echo -n "$a: "; cht "$Q" join_algorithm=$a | sed -n 2p
done
```

예상 출력(열: ms, 읽은 행, 읽은 크기, 메모리):

<!-- lab: expect -->
```text
248655	124297430.99999996
hash: 1. │ 44 │   5248655 │ 41.94 MiB │ 56.19 MiB │
parallel_hash: 1. │ 63 │   5248655 │ 41.94 MiB │ 44.61 MiB │
grace_hash: 1. │ 43 │   5248655 │ 41.94 MiB │ 47.68 MiB │
partial_merge: 1. │ 82 │   5248655 │ 41.94 MiB │ 9.56 MiB │
full_sorting_merge: 1. │ 87 │   5248655 │ 41.94 MiB │ 47.40 MiB │
```

- 해시 테이블이 작으면(25만 키) 해시 방식이 빠릅니다. `parallel_hash`는 해시 테이블을 여러 조각으로 나눠 동시에 build합니다(파티셔닝의 일종).
- `partial_merge`는 오른쪽을 정렬해 블록 단위로 디스크에도 내릴 수 있게 만든 방식이라 **메모리가 3분의 1**이고 대신 느립니다.

### LAB 7-4. build 쪽을 잘못 고르면

ClickHouse는 원래 JOIN의 **오른쪽**으로 해시 테이블을 만듭니다. 최신 버전은 옵티마이저가 작은 쪽으로 바꿔 주는데, 이 기능을 끄고 일부러 큰 테이블(500만 행)을 build 쪽에 둡니다.

```bash
Q2="SELECT count(), sum(r.refund_amount) FROM refunds r JOIN sales s ON s.sale_id = r.sale_id"
for a in hash parallel_hash grace_hash full_sorting_merge; do
  echo -n "큰 쪽 build, $a: "
  cht "$Q2" join_algorithm=$a query_plan_join_swap_table=false | sed -n 2p
done
echo -n "옵티마이저에 맡김: "; cht "$Q2" | sed -n 2p
```

예상 출력:

<!-- lab: expect -->
```text
큰 쪽 build, hash: 1. │ 255 │   5248655 │ 41.94 MiB │ 336.80 MiB │
큰 쪽 build, parallel_hash: 1. │ 111 │   5248655 │ 41.94 MiB │ 303.99 MiB │
큰 쪽 build, grace_hash: 1. │ 174 │   5248655 │ 41.94 MiB │ 354.91 MiB │
큰 쪽 build, full_sorting_merge: 1. │ 88 │   5248655 │ 41.94 MiB │ 48.41 MiB │
옵티마이저에 맡김: 1. │ 55 │   5248655 │ 41.94 MiB │ 53.10 MiB │
```

| 상황 | 시간 | 메모리 |
| --- | --- | --- |
| 작은 쪽 build(hash) | 약 51ms | 약 49MiB |
| 큰 쪽 build(hash) | 약 330ms (6.5배) | 약 343MiB (7배) |
| 큰 쪽 build, 병렬 build | 약 132ms | 약 302MiB |
| 큰 쪽, 정렬 병합 | 약 94ms | 약 47MiB |
| 옵티마이저가 자동으로 바꿈 | 약 56ms | 약 50MiB |

알고리즘 선택보다 **build 쪽 선택**이 훨씬 큰 차이를 만듭니다. 정렬 병합(full_sorting_merge)이 큰 쪽 build에서 해시를 이긴 것은 `sales`가 이미 `sale_id` 순서와 거의 같은 순서로 저장되어 있어 정렬이 싸기 때문입니다. 이 build 쪽 결정은 [10강](10-optimizer.md)의 옵티마이저, 그 근거가 되는 행 수 추정은 [11강](11-cost-models.md)에서 다룹니다.

### LAB 7-5. DuckDB는 어느 쪽으로 build했나

```bash
dq "CREATE OR REPLACE TABLE refunds AS SELECT sale_id, price AS refund_amount FROM sales WHERE status <> 'paid'"
dq "EXPLAIN ANALYZE SELECT count(*), sum(r.refund_amount) FROM refunds r JOIN sales s ON s.sale_id = r.sale_id" | sed -n '/Hash Join/,$p'
```

`Hash Join` 아래 왼쪽이 probe, 오른쪽이 build입니다. SQL에 `refunds`를 먼저 썼어도 오른쪽(build)에 `refunds`가 옵니다. `sales` 스캔에는 `Dynamic Filters: sale_id IN PRF(sale_id)`가 붙는데, build를 끝낸 해시 테이블의 키 범위·필터를 probe 쪽 스캔에 미리 밀어 넣어 읽을 행을 줄이는 기법입니다.

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| build 쪽이 메모리를 넘음 | 해시 테이블은 build 입력 전체를 담음 | grace hash(파티션을 디스크로), 정렬 병합, 메모리 한도 설정 |
| 키 쏠림(skew) | 한 키에 행이 몰리면 한 파티션·한 스레드만 바쁨 | 무거운 키를 따로 처리, broadcast |
| 파티션 수 튜닝 | 너무 많으면 TLB 미스, 너무 적으면 캐시 초과 | 다중 패스 radix, 하드웨어별 설정 |
| build 쪽 오판 | 행 수 추정이 틀리면 큰 쪽으로 build | 실행 중 재최적화(적응형, [10강](10-optimizer.md)) |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `Memory limit exceeded` | `cht`의 mem 열, build 쪽 행 수 | 작은 테이블을 오른쪽에, `join_algorithm='grace_hash'` 또는 `partial_merge` |
| LAB 7-3 결과 행 수가 다름 | `chq "SELECT count() FROM refunds"`가 248655인지 | 데이터를 다시 만들었으면 `olap_ch_load` 후 `refunds`를 다시 생성 |
| `query_plan_join_swap_table` 설정이 없다는 오류 | `chq "SELECT version()"` | 이 LAB은 ClickHouse 26.8 기준. 옛 버전은 원래 오른쪽 build라 설정 없이 Q2만 실행 |

## 확인 문제

1. radix 파티셔닝에서 히스토그램과 prefix sum을 먼저 계산하는 이유는?
2. LAB 7-1에서 Robin Hood가 평균 거리를 줄이지 못하는데도 쓰이는 이유는?
3. Schuh 등의 13개 알고리즘 비교 결론을 실무 관점으로 한 문장으로 말하면?
4. LAB 7-4에서 큰 테이블로 build하면 메모리가 7배가 되는 이유는?
5. DuckDB의 dynamic filter가 조인을 빠르게 하는 원리는?

<details><summary>답</summary>

1. 각 스레드가 각 파티션의 어디부터 쓸지 미리 정확히 알 수 있어서, 래치나 배열 재할당 없이 한 번만 쓰면 되기 때문입니다.
2. 실제 성능은 최악 경우(긴 탐색 체인)에 크게 흔들립니다. 최대 거리를 줄이면 예측 가능하고, 찾는 키가 없을 때 탐색을 일찍 끝낼 수도 있습니다.
3. 하드웨어에 맞춰 튜닝한 radix 파티셔닝이 대체로 가장 빠르지만, 단순한 linear probing 해시 테이블도 대부분 충분하고 유지보수가 훨씬 쉽습니다.
4. 해시 테이블은 build 쪽 행을 전부 메모리에 올립니다. 25만 행 대신 500만 행을 담았기 때문입니다.
5. build가 끝나면 실제 존재하는 키 범위(최솟값·최댓값, 필터)를 알 수 있습니다. 이것을 probe 쪽 스캔의 조건으로 넣으면 조인에 참여할 수 없는 행과 행 그룹을 읽기 단계에서 건너뜁니다.

</details>
