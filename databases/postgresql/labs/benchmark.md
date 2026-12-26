# PostgreSQL 벤치마크 재현 LAB — pgbench

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 동시 클라이언트 수 → pgbench의 처리량과 지연 시간

1. **Skydive에 요청** “이 문서에서 ‘동시 클라이언트 수’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **pgbench의 처리량과 지연 시간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[PostgreSQL 코스](../README.md) · [벤치마크 지도](../../benchmarks/README.md) · [결과 읽는 법과 함정](../../benchmarks/reading-results.md) · [공식 문서: pgbench](https://www.postgresql.org/docs/18/pgbench.html)

**한 줄 요약:** `pgbench`는 PostgreSQL에 들어 있는 공식 부하 도구입니다. 기본 스크립트는 TPC-B를 흉내 낸 은행 송금 트랜잭션이고, 스케일 팩터 1 = 계좌 10만 행입니다. 이 LAB은 **클라이언트 수 → 내구성 설정 → 데이터 크기** 순으로 하나씩 바꿔 TPS와 지연 분위수가 왜 그렇게 변하는지 대기 이벤트로 확인합니다.

이 LAB을 마치면:

- `pgbench -i`로 데이터를 만들고 `-c/-j/-T`로 부하를 건 뒤 TPS·평균 지연을 읽습니다.
- 트랜잭션 로그(`-l`)로 p50/p95/p99를 직접 계산합니다.
- `synchronous_commit=off`가 TPS를 올리는 이유와 그 대가를 설명합니다.
- 스케일보다 클라이언트가 많을 때 생기는 행 잠금 경합을 `pg_stat_activity`로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 스케일(`-s`) | 은행 지점 수 | 지점(branches) 1행·창구(tellers) 10행·계좌(accounts) 10만 행 × 스케일 |
| 클라이언트(`-c`) | 동시에 온 손님 | DB 접속 수. 각자 트랜잭션을 끝내야 다음을 보냄(closed loop) |
| 스레드(`-j`) | 손님을 부르는 직원 | pgbench 쪽 작업 스레드. CPU 코어 수 이하로 |
| `tpcb-like` | 송금 한 건 | UPDATE 계좌 → SELECT 잔액 → UPDATE 창구 → UPDATE 지점 → INSERT 이력 |
| `select-only` | 잔액 조회만 | 계좌 점 조회 1개 |
| `synchronous_commit` | 영수증을 금고에 넣고 돌려주기 | `on`이면 WAL이 디스크에 flush된 뒤 COMMIT 응답 |

## 2. 구조와 동작 흐름

**그림 0-1. 동작 흐름: pgbench 트랜잭션 1건의 커밋 경로**

```mermaid
sequenceDiagram
    autonumber
    participant B as pgbench 클라이언트 (c개)
    participant P as backend 프로세스
    participant W as WAL buffer
    participant D as WAL 파일(디스크)
    B->>P: BEGIN#59; UPDATE accounts ...
    P->>P: 계좌 행 잠금, 새 버전 작성
    B->>P: UPDATE tellers / UPDATE branches
    Note over P: branches는 스케일당 1행 → 여기서 줄 섬
    B->>P: INSERT history#59; COMMIT
    P->>W: 커밋 레코드
    W->>D: flush (synchronous_commit=on이면 기다림)
    D-->>P: 완료
    P-->>B: COMMIT 응답 → 다음 트랜잭션
```

TPS를 정하는 것은 ① CPU(쿼리 처리) ② WAL flush 대기 ③ 같은 행을 갱신하려는 잠금 대기입니다. LAB은 이 셋을 하나씩 드러냅니다.

## 3. LAB

모든 명령은 저장소 루트에서 실행합니다. 강의용 `lab` DB와 섞이지 않도록 **`bench` DB를 따로** 만듭니다. pgbench는 PostgreSQL 컨테이너 안에 들어 있으므로 호스트에 설치할 것이 없습니다.

### LAB 1. 준비와 데이터 생성

```bash
source databases/postgresql/labs/env.sh
pg_up
pg -c "SELECT version()"
pg -c "CREATE DATABASE bench"
pgsh "pgbench -U lab -i -s 10 --quiet bench"
pgsh "psql -U lab -d bench -Atc \"SELECT pg_size_pretty(pg_database_size('bench')), (SELECT count(*) FROM pgbench_accounts)\""
```

예상 출력(PostgreSQL 18.7):

```text
done in 0.82 s (drop tables 0.00 s, create tables 0.01 s, client-side generate 0.52 s, vacuum 0.09 s, primary keys 0.20 s).
201 MB|1000000
```

스케일 10 = 계좌 100만 행, 약 200MB입니다. 기본 `shared_buffers`(128MB)보다 크지만 OS 페이지 캐시에는 다 들어갑니다.

### LAB 2. 클라이언트 수에 따른 TPS

```bash
for c in 1 4 16; do
  echo "== clients=$c"
  pgsh "pgbench -U lab -c $c -j $(( c<4 ? c : 4 )) -T 30 -n bench" | grep -E "failed|latency average|tps"
done
```

`-n`은 실행 전 VACUUM을 생략합니다(LAB 1에서 이미 함). 예상 출력(4 vCPU):

| 클라이언트 | TPS | 평균 지연 |
| --- | --- | --- |
| 1 | 1,647 | 0.607ms |
| 4 | 4,309 | 0.928ms |
| 16 | 7,431 | 2.153ms |

클라이언트를 16배 늘려도 TPS는 4.5배입니다. 그 사이 평균 지연은 3.5배가 됐습니다. **처리량이 덜 늘고 지연이 늘기 시작하는 지점**이 이 환경의 포화 근처입니다.

### LAB 3. 지연 분위수 직접 계산

pgbench는 평균만 출력합니다. `-l`로 트랜잭션별 로그를 남기면 3번째 열이 지연(마이크로초)입니다.

```bash
pgsh "cd /tmp && rm -f pgbench_log.* && pgbench -U lab -c 16 -j 4 -T 20 -n -l bench >/dev/null 2>&1
      cat pgbench_log.* | awk '{print \$3}' | sort -n |
      awk '{a[NR]=\$1} END{printf \"n=%d p50=%.2fms p95=%.2fms p99=%.2fms max=%.2fms\n\", NR, a[int(NR*0.5)]/1000, a[int(NR*0.95)]/1000, a[int(NR*0.99)]/1000, a[NR]/1000}'"
```

예상 출력:

```text
n=130756 p50=2.00ms p95=5.49ms p99=8.36ms max=85.28ms
```

평균(2.15ms)은 p50과 비슷하지만 p99는 4배, 최대값은 40배입니다. 평균만 보면 꼬리를 놓칩니다.

### LAB 4. 읽기 전용과 비교

```bash
pgsh "pgbench -U lab -S -c 16 -j 4 -T 20 -n bench" | grep -E "latency average|tps"
```

```text
latency average = 0.169 ms
tps = 94756.622759 (without initial connection time)
```

같은 16클라이언트에서 쓰기 트랜잭션의 약 13배입니다. 쓰기 TPS를 정하는 것은 **잠금과 WAL**이라는 뜻입니다.

### LAB 5. 내구성 설정 바꾸기 — `synchronous_commit=off`

```bash
pgsh "PGOPTIONS='-c synchronous_commit=off' pgbench -U lab -c 16 -j 4 -T 20 -n bench" | grep -E "latency average|tps"
```

```text
latency average = 1.532 ms
tps = 10444.460898 (without initial connection time)
```

7,431 → 10,444 TPS(+41%). COMMIT이 WAL flush를 기다리지 않기 때문입니다. 대가: 서버가 갑자기 죽으면 **응답까지 받은 최근 커밋**(기본 최대 `wal_writer_delay`의 3배, 약 600ms 분량)을 잃을 수 있습니다. 데이터가 깨지지는 않습니다. [공식 문서: 비동기 커밋](https://www.postgresql.org/docs/18/wal-async-commit.html)

벤더 결과를 볼 때 이 설정이 꺼져 있으면 같은 조건이 아닙니다.

### LAB 6. 스케일보다 클라이언트가 많을 때 — 행 잠금 경합

```bash
pgsh "pgbench -U lab -i -s 1 --quiet bench" >/dev/null 2>&1
pgsh "pgbench -U lab -c 16 -j 4 -T 20 -n bench" | grep -E "latency average|tps"
```

```text
latency average = 6.911 ms
tps = 2315.205447 (without initial connection time)
```

스케일 10에서 7,431이던 TPS가 2,315로 떨어졌습니다. 실행 중에 무엇을 기다리는지 봅니다(두 번째 터미널, 또는 아래처럼 백그라운드 실행).

```bash
(pgsh "pgbench -U lab -c 16 -j 4 -T 12 -n bench" >/dev/null 2>&1 &)
sleep 5
for i in 1 2 3; do
  pgsh "psql -U lab -d bench -Atc \"SELECT coalesce(wait_event_type,'CPU')||':'||coalesce(wait_event,'-'), count(*)
        FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid() GROUP BY 1 ORDER BY 2 DESC\""
  echo --; sleep 1
done
```

예상 출력(표본마다 다름):

```text
Lock:transactionid|7
Lock:tuple|6
Client:ClientRead|2
CPU:-|1
--
Lock:transactionid|11
CPU:-|3
Lock:tuple|2
```

16개 중 10개 이상이 **다른 트랜잭션이 끝나기를**(`transactionid`) 또는 **같은 행 잠금 순서를**(`tuple`) 기다립니다. 지점 행이 1개뿐이라 모든 송금이 한 줄로 섭니다. 잠금 대기의 원리는 [03 잠금](../lessons/03-locks.md)과 [15-445 2PL](../../db-internals/lessons/12-concurrency-2pl.md)에서 다룹니다.

pgbench 문서도 "스케일은 최소한 클라이언트 수 이상"을 권장합니다. 다시 스케일 10으로 돌려 둡니다.

```bash
pgsh "pgbench -U lab -i -s 10 --quiet bench" >/dev/null 2>&1
```

### LAB 7. 정리

```bash
pg -c "DROP DATABASE bench"
```

컨테이너는 다른 강의에서 계속 쓰므로 그대로 둡니다. 완전히 지우려면 `docker compose -f databases/postgresql/compose.yaml down -v`.

## 4. 공식 경로: TPC-C 유사 부하 (HammerDB, sysbench-tpcc)

pgbench는 TPC-B 유사입니다. 여러 테이블에 걸친 주문 처리(TPC-C 유사)를 원하면 아래 두 가지를 씁니다. 이 저장소 작성 환경에서는 외부 스크립트 실행 제한으로 **실행하지 않았습니다.**

| 도구 | 워크로드 | 비고 |
| --- | --- | --- |
| [HammerDB](https://www.hammerdb.com/docs/) | TPROC-C(TPC-C 파생), TPROC-H | PostgreSQL·MySQL·Oracle·SQL Server. 결과 단위 NOPM(분당 New-Order) |
| [sysbench-tpcc](https://github.com/Percona-Lab/sysbench-tpcc) | TPC-C 유사 | sysbench 1.0.14+, `--db-driver=pgsql` 지원. 명령은 [MySQL LAB](../../mysql/labs/benchmark.md#4-공식-경로-tpc-c-유사-sysbench-tpcc) 참고 |

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| pgbench와 서버가 같은 컨테이너 | 클라이언트도 같은 CPU를 씀. 실제 측정은 클라이언트를 다른 서버에 둠 |
| closed loop | 서버가 멈춘 동안의 대기가 기록되지 않음. `--rate`로 고정 속도 실행 가능 ([함정 설명](../../benchmarks/reading-results.md#4-closed-loop와-coordinated-omission)) |
| 데이터가 메모리에 다 들어감 | 디스크 읽기 성능은 측정 안 됨. 스케일 1000(약 15GB)부터 메모리를 넘기 시작 |
| TPC-B 유사 | 공식 TPC 결과가 아님. "pgbench TPS"로만 표기 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `pgbench: error: connection ... failed` | `pg_up`을 먼저 실행했는지, `-U lab` 빠뜨렸는지 |
| `FATAL: sorry, too many clients already` | `-c`가 `max_connections`(기본 100)보다 큼 |
| TPS가 실행마다 크게 다름 | 측정 시간(`-T`)을 늘리고 3회 이상 반복해 중앙값 사용, 노트북 절전 모드 확인 |
| `relation "pgbench_accounts" does not exist` | `bench` DB에 `-i`를 먼저 실행 |

## 7. 확인 문제

1. 클라이언트 16에서 TPS 7,431, 평균 지연 2.15ms일 때 리틀의 법칙(동시 처리 수 = 처리량 × 지연)으로 계산한 동시 처리 수는? 16과 비교하면?
2. `synchronous_commit=off`로 TPS가 41% 올랐습니다. MySQL LAB에서 비슷한 설정이 효과가 없었던 이유와 무엇이 다른가요?
3. 스케일 1·클라이언트 16에서 `Lock:transactionid` 대기가 많았습니다. 어느 테이블의 몇 행 때문인가요?

<details>
<summary>답</summary>

1. 7,431 × 0.00215 ≈ 16. 클라이언트 16개가 항상 일하고 있다는 뜻으로, closed loop에서는 이 값이 클라이언트 수와 같아집니다.
2. MySQL 컨테이너는 CPU 2코어 한도에서 CPU가 202%로 포화돼 fsync가 병목이 아니었습니다. 병목이 아닌 곳을 줄여도 처리량은 그대로입니다.
3. `pgbench_branches`의 1행. 스케일 1이면 지점이 1개뿐이라 모든 트랜잭션이 같은 행을 UPDATE합니다.

</details>
