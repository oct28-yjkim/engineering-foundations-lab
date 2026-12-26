# 05. 메모리·대용량 딥다이브 — 메모리보다 큰 데이터를 처리하는 법

[← 04 외부 파일](04-external-data.md) · [학습 순서](../learning-path.md) · [다음: 06 Python·운영 →](06-python-operations.md)

[용어 사전](../glossary.md) · [공식 문서: Memory Management](https://duckdb.org/docs/2.0/guides/performance/how_to_tune_workloads) · [Configuration](https://duckdb.org/docs/2.0/configuration/overview)

정렬할 데이터가 메모리보다 많으면 DuckDB는 중간 결과를 임시 폴더에 씁니다. 이 동작을 **스필**이라고 합니다. 메모리 한도(기본 RAM의 80%)를 낮춰 보고, 임시 폴더에 쓸 공간까지 부족할 때 어떤 오류가 나는지 확인합니다.

이 강의를 마치면:

- 메모리 한도를 100MB로 줄이고, 그보다 큰 집계가 spill로 끝나는 것을 숫자로 확인합니다.
- 임시 폴더를 끄면 같은 쿼리가 실패하는 것을 재현하고, 오류 메시지의 해결책을 읽습니다.
- 스레드 수·삽입 순서 보존 설정이 메모리 사용에 주는 영향을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| memory_limit | 책상 크기 | DuckDB가 데이터 블록 등을 관리하는 데 쓰는 메모리의 한도. 기본값은 물리 RAM의 80%입니다. |
| Buffer Manager | 책상 정리 담당 | 블록을 메모리에 올리고, 자리가 없으면 안 쓰는 블록부터 내림 |
| Spill (넘기기) | 책상이 꽉 차면 바닥 상자에 잠시 두기 | 중간 결과를 임시 파일에 쓰고 필요할 때 다시 읽음 |
| temp_directory | 바닥 상자 위치 | 파일 DB는 기본 `<DB파일>.tmp/`, 메모리 DB는 기본 없음 |
| 파이프라인 블로킹 연산 | 다 모아야 끝나는 작업 | 해시 집계, 해시 조인 build, 정렬, 윈도 함수 — 메모리를 많이 씀 |
| Streaming 연산 | 흘려보내기만 하는 작업 | 필터, projection — 메모리를 거의 안 씀 |

## 2. 구조

**그림 5-1. 물리 구조: memory_limit 안 버퍼와 임시 파일**

```mermaid
flowchart LR
    subgraph MEM["memory_limit 안"]
        BM["Buffer Manager"]
        HT["해시 테이블 파티션들"]
        SORT["정렬 중인 묶음"]
        BLK["테이블 블록 캐시"]
    end
    BM --> HT
    BM --> SORT
    BM --> BLK
    HT -- "자리 부족 → 파티션 내리기" --> TMP[("shop.duckdb.tmp/<br/>임시 파일")]
    SORT -- "정렬된 묶음 내리기" --> TMP
    BLK -- "그냥 버림 (파일에서 다시 읽으면 됨)" --> DB[("shop.duckdb")]
    TMP -- "다시 읽어 합치기" --> BM
```

**그림 5-2. 논리 구조: 큰 연산이 디스크로 내려가는 판단**

```mermaid
flowchart LR
    OP["메모리를 쓰는 연산<br/>해시 집계 · 해시 조인 · 정렬"] --> CHK{"memory_limit 안에<br/>들어가나"}
    CHK -->|"예"| IN["메모리에서 끝"]
    CHK -->|"아니오"| SP["파티션·정렬 묶음을<br/>temp_directory로 내림"]
    SP --> RE["파티션 하나씩 다시 읽어 처리"]
    CHK -->|"내릴 수 없는 연산"| OOM["Out of Memory 오류"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class OP,SP,RE proc
```

| 메모리를 쓰는 곳 | 크기를 정하는 것 | 넘칠 때 |
| --- | --- | --- |
| 해시 집계 (`GROUP BY`) | 그룹 수 × 집계 상태 크기 | 파티션 단위로 spill |
| 해시 조인 build | build 쪽 행 수 × 열 크기 | 파티션 단위로 spill |
| 정렬 (`ORDER BY`, 윈도) | 정렬 대상 전체 | 정렬된 묶음을 spill 후 병합 |
| 삽입 순서 보존 | 스레드별로 결과를 순서대로 모아 둠 | `preserve_insertion_order = false`로 줄이기 |
| 테이블 블록 캐시 | 최근 읽은 블록 | 버리고 필요하면 다시 읽음 (spill 아님) |

## 3. 동작 흐름: 그룹 500만 개 집계를 100MB로

**그림 5-3. 동작 흐름: 그룹 500만 개 집계를 100MB로**

```mermaid
sequenceDiagram
    autonumber
    participant S as 스캔 스레드들
    participant H as 해시 집계 (파티션 여러 개)
    participant B as Buffer Manager
    participant T as 임시 폴더
    loop 입력 vector마다
        S->>H: 키별로 파티션에 넣기
        H->>B: 블록 하나 더 필요
        alt 한도 안
            B-->>H: 할당
        else 한도 초과
            B->>T: 덜 쓰는 파티션 블록을 파일로 내림
            B-->>H: 비운 자리 할당
        end
    end
    loop 파티션마다 하나씩
        H->>T: 내렸던 파티션 다시 읽기
        H->>H: 파티션 단위로 최종 집계
    end
    H-->>S: 결과
    Note over T: 쿼리가 끝나면 임시 파일 삭제
```

핵심은 **파티션 단위로 나눠서 한 번에 일부만 메모리에 두는 것**입니다. 그래서 전체 해시 테이블이 메모리보다 커도 끝까지 갑니다. 대신 디스크 쓰기·읽기만큼 느려집니다.

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 메모리 한도 | `SET memory_limit = '4GB';` (기본: RAM의 80%) |
| 현재 사용량 | `SELECT * FROM duckdb_memory();`, `PRAGMA database_size;`의 `memory_usage` |
| 임시 폴더 | `SET temp_directory = '/data/duckdb_tmp';` (처음 쓰기 전에만 변경 가능) |
| 임시 폴더 상한 | `SET max_temp_directory_size = '50GB';` (기본: 남은 디스크의 90%) |
| 스레드 | `SET threads = 4;` (스레드마다 작업 메모리를 따로 씀) |
| 삽입 순서 보존 끄기 | `SET preserve_insertion_order = false;` |
| spill 양 확인 | JSON 프로파일의 `total_bytes_spilled`, `peak_temp_dir_size` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메모리 제한과 데이터 크기 → 임시 디스크 사용과 쿼리 완료 여부

1. **Skydive에 요청** “이 실습에서 ‘메모리 제한과 데이터 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 5-1. 기본 설정 확인’입니다.
3. **결과 확인** **임시 디스크 사용과 쿼리 완료 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** RAM 8GB EC2에서 DuckDB 기본 memory&#95;limit은 얼마이고, Python에서 결과를 pandas로 크게 받으면 무엇이 문제일까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 CLI" -->
```bash
cd "$DUCKDB_LAB" && duckdb shop.duckdb
```

### LAB 5-1. 기본 설정 확인

```sql
SELECT name, value FROM duckdb_settings()
WHERE name IN ('memory_limit', 'threads', 'temp_directory',
               'max_temp_directory_size', 'preserve_insertion_order');
```

```bash
free -h      # 물리 메모리와 물리 메모리와 memory_limit(약 80%) 비교
```

### LAB 5-2. 메모리를 100MB로 줄이고 큰 집계

```sql
SET memory_limit = '100MB';
SET threads = 2;
SET enable_profiling = 'json';
SET profiling_output = 'spill.json';

-- 1,000만 행, 그룹 1,000만 개 (해시 테이블이 100MB를 훌쩍 넘음)
SELECT k, sum(amount) AS s
FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k
ORDER BY s DESC
LIMIT 3;

RESET enable_profiling;
```

쿼리는 정상적으로 3행을 돌려줍니다. 얼마나 넘겼는지 확인합니다.

```bash
python3 - <<'EOF'
import json, os
d = json.load(open(os.path.join(os.environ["DUCKDB_LAB"], "spill.json")))
s = d["system"]
for k in ("peak_buffer_memory", "total_bytes_spilled", "peak_temp_dir_size"):
    print(f"{k:22} {s[k] / 1024 / 1024:8.1f} MB")
EOF
```

출력 예시(환경에 따라 다름):

```text
peak_buffer_memory         95.6 MB     ← 한도(100MB)를 넘지 않음
total_bytes_spilled       261.8 MB     ← 한도의 2배 이상을 디스크로 넘김
peak_temp_dir_size        282.4 MB
```

쿼리가 도는 동안 다른 터미널에서 `ls -lh "$DUCKDB_LAB/shop.duckdb.tmp/"`를 실행하면 임시 파일이 생겼다 사라지는 것을 볼 수 있습니다.

### LAB 5-3. 임시 폴더가 없으면

`.exit`로 나갔다가 새로 엽니다. `temp_directory`는 **처음 쓰기 전에만** 바꿀 수 있기 때문입니다.

<!-- lab: expect-fail -->
```sql
SET temp_directory = '';
SET memory_limit = '100MB';
SET threads = 2;
SELECT k, sum(amount) AS s
FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k ORDER BY s DESC LIMIT 3;
```

예상 출력:

<!-- lab: expect -->
```text
Out of Memory Error: failed to allocate data of size
Database is launched in in-memory mode and no temporary directory is specified.
Unused blocks cannot be offloaded to disk.

Launch the database with a persistent storage back-end
Or set SET temp_directory='/path/to/tmp.tmp'

Possible solutions:
* Reducing the number of threads (SET threads=X)
* Disabling insertion-order preservation (SET preserve_insertion_order=false)
* Increasing the memory limit (SET memory_limit='...GB')

See also https://duckdb.org/docs/current/guides/performance/how_to_tune_workloads
```

**오류 메시지가 해결책 목록을 직접 알려 줍니다.** 메모리 DB(`duckdb`만 실행)는 기본 임시 폴더가 없어서 이 상황이 기본값입니다. 메모리 DB로 큰 작업을 할 때는 `SET temp_directory = '/tmp/duckdb_tmp';`를 먼저 실행합니다.

### LAB 5-4. 스레드 수와 메모리

새로 열어서 실행합니다.

```sql
SET memory_limit = '100MB';
SET enable_profiling = 'json';

SET threads = 1;
SET profiling_output = 't1.json';
SELECT k, sum(amount) AS s FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k ORDER BY s DESC LIMIT 3;

SET threads = 4;
SET profiling_output = 't4.json';
SELECT k, sum(amount) AS s FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k ORDER BY s DESC LIMIT 3;

RESET enable_profiling;
```

```bash
cd "$DUCKDB_LAB" && for f in t1 t4; do
  python3 -c "import json;s=json.load(open('$f.json'))['system'];print('$f', round(s['total_bytes_spilled']/2**20), 'MB spilled')"
done
```

두 숫자와 실행 시간을 기록합니다. 저장소에서 측정했을 때는 1스레드 약 300MB, 4스레드 약 230MB였습니다. **해시 집계는 파티션 단위로 spill하기 때문에 스레드를 늘린다고 spill이 꼭 늘지는 않습니다.** 반면 정렬·윈도 함수·삽입 순서 보존처럼 스레드마다 버퍼를 따로 두는 작업은 스레드가 많을수록 동시에 필요한 메모리가 커집니다. 그래서 OOM 메시지는 스레드 줄이기를 첫 해결책으로 제시합니다. "어느 쪽이 나은가"는 쿼리마다 직접 재 보고 정합니다.

### LAB 5-5. 삽입 순서 보존

```text
.timer on
```

```sql
SET memory_limit = '200MB';
SET preserve_insertion_order = true;
CREATE OR REPLACE TABLE big AS
SELECT order_id + i * 1000000 AS k, amount, city FROM orders, range(8) r(i);

SET preserve_insertion_order = false;
CREATE OR REPLACE TABLE big AS
SELECT order_id + i * 1000000 AS k, amount, city FROM orders, range(8) r(i);

DROP TABLE big;
RESET preserve_insertion_order;
RESET memory_limit;
```

기본값(true)은 결과를 원래 순서대로 쓰기 위해 스레드별 결과를 모아 두어 메모리와 시간을 더 씁니다. 큰 `CREATE TABLE AS`·`COPY`에서 순서가 상관없다면 false가 더 빠르고 가볍습니다(예: 0.56초 → 0.32초).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| memory_limit은 DuckDB 버퍼만 셈 | Python pandas 결과·OS 캐시는 별도라 프로세스 전체는 더 클 수 있음 | 컨테이너·EC2에서는 한도를 RAM의 50~60%로 |
| 메모리 DB는 기본 spill 불가 | 큰 작업에서 바로 OOM | `temp_directory` 지정 |
| 임시 폴더 위치 | 루트 디스크가 작으면 꽉 참 | 넉넉한 디스크(EC2 인스턴스 스토어·EBS)로 지정 |
| 일부 연산은 spill이 제한적 | 아주 큰 `list()`·`string_agg()` 집계, 거대한 단일 그룹은 OOM 가능 | 쿼리 재작성, 단계별로 나누기 |
| spill은 느림 | 디스크 속도만큼 느려짐 | 메모리를 늘리거나, 미리 줄여서(필터·집계) 처리 |
| `temp_directory`는 쓰기 전에만 변경 | 바꾸려 하면 `Cannot switch temporary directory` | 시작 직후 설정, 또는 `duckdb -cmd "SET temp_directory=..."` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Out of Memory Error` | 메시지의 사용량, `temp_directory` 설정, 스레드 수, 순서 보존 |
| 쿼리가 갑자기 몇 배 느려짐 | spill 발생 여부(`total_bytes_spilled`), 임시 폴더 디스크 속도 |
| 디스크가 가득 참 | `<DB>.tmp/` 크기, `max_temp_directory_size` |
| 프로세스가 OS에 의해 죽음 (`Killed`) | `dmesg | grep -i oom`, memory_limit이 컨테이너 한도보다 큰지 |

## 확인 문제

1. RAM 8GB EC2에서 DuckDB 기본 memory_limit은 얼마이고, Python에서 결과를 pandas로 크게 받으면 무엇이 문제일까요?
2. 메모리 DB에서 큰 집계가 OOM이 났습니다. 첫 번째로 할 일은?
3. 같은 쿼리가 threads=8에서 OOM, threads=2에서 성공했습니다. 이유는?

<details><summary>답 보기</summary>

1. 약 6.4GB(80%)입니다. pandas DataFrame은 DuckDB 한도 밖의 메모리를 쓰므로 둘을 합치면 RAM을 넘어 OS가 프로세스를 죽일 수 있습니다. 한도를 낮추거나 결과를 줄여서 받습니다.
2. `SET temp_directory = '/tmp/duckdb_tmp';`로 spill할 곳을 지정합니다(메모리 DB는 기본값이 없음).
3. 정렬·순서 보존 같은 작업은 스레드마다 별도 버퍼를 써서, 스레드가 많을수록 동시에 필요한 메모리가 커지기 때문입니다. (해시 집계처럼 파티션 spill이 잘 되는 연산은 차이가 작을 수 있습니다.)

</details>

---

[← 04 외부 파일](04-external-data.md) · [학습 순서](../learning-path.md) · [다음: 06 Python·운영 →](06-python-operations.md)
