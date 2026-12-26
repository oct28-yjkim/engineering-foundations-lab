# MySQL 벤치마크 재현 LAB — sysbench

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 동시 접속 수 → 초당 트랜잭션과 지연 분위수

1. **Skydive에 요청** “이 문서에서 ‘동시 접속 수’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **초당 트랜잭션과 지연 분위수**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[MySQL 코스](../README.md) · [벤치마크 지도](../../benchmarks/README.md) · [결과 읽는 법과 함정](../../benchmarks/reading-results.md) · [sysbench](https://github.com/akopytov/sysbench) · [sysbench-tpcc](https://github.com/Percona-Lab/sysbench-tpcc)

**한 줄 요약:** MySQL 생태계의 사실상 표준 부하 도구는 `sysbench`입니다. `oltp_read_write`는 한 트랜잭션에 쿼리 20개(점 조회 10, 범위 조회 4, UPDATE 2, DELETE 1, INSERT 1, BEGIN/COMMIT)를 보냅니다. 이 LAB은 스레드 수를 늘려 포화점을 찾고, **내구성 설정을 풀어도 빨라지지 않는 경우**를 CPU 사용률로 설명합니다.

이 LAB을 마치면:

- sysbench로 테이블을 만들고(prepare) 부하를 걸고(run) 지우는(cleanup) 순서를 익힙니다.
- 출력의 transactions·queries·95th percentile을 읽습니다.
- 병목이 CPU인지 fsync인지 `docker stats`와 설정 변경으로 가립니다.
- TPC-C 유사(sysbench-tpcc) 실행 방법과 공식 TPC-C와의 차이를 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `--tables`, `--table-size` | 장부 권수, 장부당 줄 수 | `sbtest1..N` 테이블, 각 행 수 |
| `--threads` | 동시에 일하는 점원 | 동시 접속 수 (closed loop) |
| `prepare / run / cleanup` | 장부 만들기 / 일하기 / 치우기 | sysbench 명령 3단계 |
| `innodb_flush_log_at_trx_commit` | 영수증을 금고에 넣는 시점 | 1 = 커밋마다 redo log fsync, 2 = OS에 쓰기만(초당 fsync) |
| `sync_binlog` | 거래 일지 fsync 빈도 | 1 = 커밋마다, 0 = OS에 맡김 |
| `cpus: 2.0` | 점원 책상 2개 | 이 저장소 Compose의 MySQL 컨테이너 CPU 한도 |

## 2. 구조

**그림 0-1. 물리 구조: sysbench 컨테이너와 MySQL 컨테이너의 쓰기 경로**

```mermaid
flowchart TB
    SB["sysbench 컨테이너<br/>(efl-sysbench)"] -- "TCP 3306<br/>Docker 네트워크 안" --> MY["mysql 컨테이너<br/>cpus 2.0 · mem 1g<br/>buffer pool 128MiB"]
    MY --> R["redo log<br/>(flush_log_at_trx_commit=1)"]
    MY --> BL["binlog<br/>(sync_binlog=1)"]
    MY --> BP["buffer pool"]
```

이 저장소의 [MySQL Compose](../compose.yaml)는 **호스트 포트를 열지 않습니다.** 그래서 sysbench도 컨테이너로 띄워 같은 Docker 네트워크에서 서비스 이름 `mysql`로 접속합니다.

## 3. LAB

### LAB 1. 준비: MySQL, sysbench 이미지, 전용 계정

```bash
docker compose -f databases/mysql/compose.yaml up -d --wait
docker build -t efl-sysbench databases/mysql/labs/bench      # Ubuntu 24.04 + sysbench 1.0.20 + sysbench-tpcc
source databases/mysql/labs/bench/env.sh
myroot -e "SELECT VERSION()"
myroot -e "CREATE DATABASE IF NOT EXISTS sbtest;
           CREATE USER IF NOT EXISTS 'sb'@'%' IDENTIFIED BY 'sb_lab_pw';
           GRANT ALL ON sbtest.* TO 'sb'@'%'"
docker run --rm efl-sysbench sysbench --version      # sysbench 1.0.20
```

[`env.sh`](bench/env.sh)의 `myroot`는 컨테이너 안의 root 클라이언트, `sb`는 sysbench 컨테이너 실행 함수입니다. 비밀번호는 학습용 더미입니다.

> 이 저장소 작성 환경에서는 프록시 때문에 이미지 빌드(`apt-get`)를 할 수 없어서, 같은 패키지(Ubuntu 24.04 `sysbench 1.0.20`)를 호스트에 설치하고 MySQL 컨테이너 IP로 직접 접속해 아래 숫자를 쟀습니다. 리눅스 호스트라면 `sudo apt install sysbench` 후 `--mysql-host=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' engineering-foundations-mysql-lab-mysql-1)`로 같은 측정을 할 수 있습니다(Docker Desktop은 컨테이너 IP로 접속 불가).

### LAB 2. 데이터 만들기

```bash
sb oltp_read_write --tables=4 --table-size=100000 --threads=4 prepare
myroot -e "SELECT name, ROUND(file_size/1024/1024) AS file_mb
           FROM information_schema.innodb_tablespaces WHERE name LIKE 'sbtest/%'"
```

```text
name	file_mb
sbtest/sbtest1	29
sbtest/sbtest3	29
sbtest/sbtest4	29
sbtest/sbtest2	29
```

테이블 4개 × 10만 행, 파일 합계 약 116MB입니다(`information_schema.tables`의 `data_length`는 통계가 갱신되기 전에는 0으로 보이므로 테이블스페이스 파일 크기를 봅니다). buffer pool(128MiB)에 거의 다 들어가는 크기라 디스크 읽기는 거의 일어나지 않습니다.

### LAB 3. 스레드 수에 따른 처리량과 지연

```bash
for t in 1 4 16; do
  echo "== threads=$t"
  sb oltp_read_write --tables=4 --table-size=100000 --threads=$t --time=30 --percentile=95 run |
    grep -E "transactions:|queries:|ignored errors|avg:|95th|max:"
done
```

예상 출력(요약):

| 스레드 | 트랜잭션/초 | 쿼리/초 | 평균 | p95 | 최대 |
| --- | --- | --- | --- | --- | --- |
| 1 | 400.50 | 8,010 | 2.49ms | 3.30ms | 82.07ms |
| 4 | 827.72 | 16,554 | 4.83ms | 9.22ms | 48.39ms |
| 16 | 1,332.48 | 26,650 | 12.00ms | 31.37ms | 61.68ms |

쿼리/초 ÷ 트랜잭션/초 = 20으로, 트랜잭션 하나에 쿼리 20개라는 정의와 맞습니다. 스레드 16배에 처리량은 3.3배, p95는 9.5배입니다.

### LAB 4. 병목 확인: CPU인가 fsync인가

부하를 거는 동안 MySQL 컨테이너의 CPU를 봅니다.

```bash
(sb oltp_read_write --tables=4 --table-size=100000 --threads=16 --time=20 run > /tmp/sb.txt 2>&1 &)
sleep 10
docker stats --no-stream --format '{{.Name}} CPU={{.CPUPerc}} MEM={{.MemUsage}}' engineering-foundations-mysql-lab-mysql-1
sleep 12; grep transactions: /tmp/sb.txt
```

```text
engineering-foundations-mysql-lab-mysql-1 CPU=202.59% MEM=672.2MiB / 1GiB
    transactions:                        25481  (1272.09 per sec.)
```

CPU 202% = Compose의 `cpus: 2.0` 한도를 다 쓰고 있습니다. 이제 커밋마다 하던 fsync를 풀어 봅니다.

```bash
myroot -e "SET GLOBAL innodb_flush_log_at_trx_commit=2; SET GLOBAL sync_binlog=0"
sb oltp_read_write --tables=4 --table-size=100000 --threads=16 --time=20 run | grep -E "transactions:|95th"
myroot -e "SET GLOBAL innodb_flush_log_at_trx_commit=1; SET GLOBAL sync_binlog=1"    # 반드시 되돌림
```

```text
    transactions:                        24016  (1199.10 per sec.)
         95th percentile:                       39.65
```

**빨라지지 않았습니다**(1,332 → 1,199, 반복 오차 범위). 병목이 CPU인데 fsync를 줄였기 때문입니다. PostgreSQL LAB에서 `synchronous_commit=off`가 41% 효과를 낸 것과 대조됩니다. 벤더 결과에서 "내구성 설정을 풀었더니 몇 배"라는 주장도, 그 환경의 병목이 fsync였다는 전제가 있습니다. 직접 확인할 과제: Compose의 `cpus`를 4.0으로 올린 뒤 같은 두 측정을 반복해 보세요.

redo·binlog의 역할은 [02 버퍼·redo·MVCC](../lessons/02-buffer-redo-mvcc.md)와 [06 binlog·복제](../lessons/06-binlog-replication.md)에서 다룹니다.

### LAB 5. 읽기 전용과 비교

```bash
sb oltp_read_only --tables=4 --table-size=100000 --threads=16 --time=20 run | grep -E "transactions:|95th"
```

```text
    transactions:                        55351  (2765.25 per sec.)
         95th percentile:                       30.81
```

읽기 전용 트랜잭션(쿼리 16개)은 2,765 TPS입니다. 쓰기가 섞이면 절반 이하로 떨어집니다.

### LAB 6. 정리

```bash
sb oltp_read_write --tables=4 cleanup
myroot -e "DROP USER 'sb'@'%'; DROP DATABASE sbtest"
```

## 4. 공식 경로: TPC-C 유사 (sysbench-tpcc)

[sysbench-tpcc](https://github.com/Percona-Lab/sysbench-tpcc)는 TPC-C의 스키마(창고·지역·고객·주문·재고 등 9개 테이블)와 트랜잭션 5종을 sysbench로 옮긴 스크립트입니다. README가 밝히듯 생각 시간이 없는 closed loop라서 **TPC-C 결과(tpmC)로 부를 수 없습니다.** 이 저장소 작성 환경에서는 외부 Lua 스크립트 실행이 제한되어 **실행하지 않았습니다.** 명령은 README의 사용법을 이 LAB의 함수에 맞춘 것입니다.

```bash
myroot -e "CREATE DATABASE IF NOT EXISTS sbtest; CREATE USER IF NOT EXISTS 'sb'@'%' IDENTIFIED BY 'sb_lab_pw'; GRANT ALL ON sbtest.* TO 'sb'@'%'"
sbtpcc --tables=1 --scale=2 --threads=2 prepare        # 창고 2개 (약 200MB)
sbtpcc --tables=1 --scale=2 --threads=8 --time=60 --report-interval=10 run
sbtpcc --tables=1 --scale=2 cleanup
```

| 확인할 것 | 의미 |
| --- | --- |
| `transactions` 줄 | 5종 트랜잭션 합계. New-Order만 센 tpmC와 다름 |
| 스레드 > 창고 수 × 10 | 같은 창고·지역 행에서 경합 증가 (pgbench 스케일 1과 같은 현상) |
| `max-connections=30` | 이 저장소 Compose의 한도. `--threads`를 그 이하로 |

공식 TPC-C에 더 가까운 측정은 [HammerDB](https://www.hammerdb.com/docs/)의 TPROC-C(가상 사용자·생각 시간 옵션 포함)를 씁니다.

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| CPU 2코어·메모리 1GB 한도 | 이 숫자는 한도 안의 값. 한도를 바꾸면 병목도 바뀜 |
| 데이터가 buffer pool에 거의 다 들어감 | 디스크 읽기 성능은 측정 안 됨. `--table-size`를 키워 buffer pool을 넘겨 보기 |
| sysbench와 MySQL이 같은 호스트 | 클라이언트 CPU가 서버와 경쟁 |
| closed loop | 고정 속도는 `--rate=N` |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `Can't connect to MySQL server on 'mysql'` | `sb`가 MySQL Compose 네트워크(`engineering-foundations-mysql-lab_default`)에 붙었는지, MySQL이 healthy인지 |
| `Access denied for user 'sb'` | LAB 1의 계정 생성 단계 |
| `Too many connections` | `--threads`가 `max-connections=30`보다 큼 |
| `Table 'sbtest1' already exists` | 이전 prepare가 남음 → `cleanup` 후 다시 |
| 컨테이너가 OOM으로 재시작 | `docker stats`로 메모리 확인, 스레드 수를 줄이거나 Compose `mem_limit` 조정 |

## 7. 확인 문제

1. 16스레드에서 1,332 TPS, 평균 12.00ms입니다. 리틀의 법칙으로 동시 처리 수를 계산해 보세요.
2. 내구성 설정을 풀어도 TPS가 그대로였습니다. 어떤 증거로 CPU 병목이라고 판단했나요? 반대 가설(디스크가 원래 빨라 fsync가 싸다)을 가리려면 무엇을 더 재야 하나요?
3. sysbench-tpcc 결과를 "MySQL tpmC"라고 쓰면 안 되는 이유 두 가지는?

<details>
<summary>답</summary>

1. 1,332 × 0.012 ≈ 16. closed loop에서 스레드 수와 같습니다.
2. 측정 중 컨테이너 CPU가 한도(200%)에 붙어 있었습니다. 반대 가설은 `cpus`를 올려 CPU 병목을 없앤 뒤 같은 설정 비교를 반복하거나, `performance_schema`의 redo log fsync 대기 시간(`events_waits_summary_global_by_event_name`의 `wait/io/file/innodb/innodb_log_file`)을 비교해 가립니다.
3. 감사를 거친 공식 결과가 아니고, 생각 시간 없이 closed loop로 돌며 New-Order만 따로 세지도 않습니다.

</details>
