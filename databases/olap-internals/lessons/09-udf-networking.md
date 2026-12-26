# 09. UDF 최적화와 네트워크 프로토콜 — 엔진 바깥과 만나는 두 경계

[학습 순서](../learning-path.md) · [← 08 다중 조인](08-multiway-joins.md) · [다음: 10 옵티마이저 →](10-optimizer.md)

[용어 사전](../glossary.md#09-udf네트워크) · 원 강의 [#11 Server-side Logic Execution](https://www.youtube.com/watch?v=FaS-E-oq-X4), [#12 Networking Protocols](https://www.youtube.com/watch?v=0tfDldfzlR8) · 필수 논문 [Froid (VLDB 2018)](https://15721.courses.cs.cmu.edu/spring2024/papers/11-udfs/p432-ramachandra.pdf), [Don't Hold My Data Hostage (VLDB 2017)](https://15721.courses.cs.cmu.edu/spring2024/papers/12-networking/p1022-muehleisen.pdf)

계산이 빨라도 사용자 정의 함수(UDF)를 행마다 부르거나 결과를 텍스트로 바꿔 보내는 데 오래 걸릴 수 있습니다. 같은 계산을 SQL에 직접 넣었을 때와 결과를 열 단위로 보냈을 때 각각 어느 단계가 빨라지는지 측정합니다.

이 강의를 마치면:

- 절차형 UDF가 느린 이유(RBAR, 블랙박스)와 Froid가 IF/ELSE를 CASE WHEN으로 바꿔 인라인하는 과정을 설명합니다.
- 같은 계산을 Python UDF, Arrow UDF, SQL 매크로로 실행해 수십 배 차이를 측정합니다.
- 결과 형식(TSV, JSON, RowBinary, Native, Arrow, Parquet)별 크기·압축률·시간을 재고, kernel bypass·io_uring·eBPF가 왜 나왔는지 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| UDF | 직접 만든 계산 도구 | 사용자가 정의한 함수. SQL 함수, 절차형(PL/pgSQL, T-SQL), 외부 언어(Python) |
| RBAR | 한 줄씩 고통스럽게 | Row By Agonizing Row. UDF를 행마다 따로 호출 |
| 블랙박스 | 안을 볼 수 없는 상자 | 최적화기가 함수 내부에서 무엇을 하는지 몰라 실행 순서를 바꾸거나 일을 나누기 어려운 상태 |
| 인라인 | 도구 대신 그 동작을 직접 적기 | 함수 호출 자리에 함수 본문(SQL 식)을 펼쳐 넣음 |
| Froid | UDF → SQL 번역기 | SQL Server 2019의 scalar UDF inlining. 문장을 영역별 SQL로 바꿔 LATERAL로 연결 |
| Wire protocol | 택배 포장 규격 | 서버·클라이언트가 TCP 위에서 주고받는 메시지 형식(PostgreSQL, MySQL 등) |
| 행 단위 / 열 단위 직렬화 | 상자마다 한 사람 짐 / 품목별로 상자 | 결과를 행씩 보낼지, 열 벡터씩 보낼지 |
| Arrow / ADBC | 표준 열 상자 | 메모리 형식 그대로 보내 직렬화를 없앰. ADBC는 Arrow 기반 DB 연결 API |
| Kernel bypass | 우체국 거치지 않기 | DPDK·RDMA로 OS 네트워크 스택을 건너뜀 |
| io_uring / eBPF | 접수 창구 줄이기 / 일을 커널에 맡기기 | 시스템 호출 횟수 줄이기 / 작은 로직을 커널 안에서 실행 |

## 2. 구조: Froid가 UDF를 인라인하는 법

**그림 9-1. 논리 구조: Froid가 UDF를 쿼리로 인라인하는 과정**

```mermaid
flowchart LR
    subgraph U["절차형 UDF"]
        u1["IF qty >= 5<br/>  rate = 0.9<br/>ELSIF price > 500<br/>  rate = 0.95<br/>ELSE rate = 1.0<br/>RETURN qty*price*rate"]
    end
    subgraph R["영역별 SQL"]
        r1["SELECT CASE WHEN qty>=5 THEN 0.9<br/>WHEN price>500 THEN 0.95<br/>ELSE 1.0 END AS rate"]
        r2["SELECT qty*price*rate AS ret"]
    end
    subgraph Q["하나의 쿼리"]
        q1["SELECT ... FROM sales<br/>CROSS APPLY (영역1)<br/>CROSS APPLY (영역2)"]
    end
    U -- "1. 영역(region)으로 나눔" --> R
    R -- "2. LATERAL/APPLY로 연결" --> Q
    Q -- "3. 옵티마이저가 상수 접기·<br/>죽은 코드 제거·decorrelation" --> P["보통 쿼리처럼 벡터화·병렬 실행"]
```

**그림 9-2. 물리 구조: 결과가 서버에서 클라이언트로 가는 길**

```mermaid
flowchart TB
    subgraph SRV["DB 서버 프로세스"]
        EX["실행 엔진<br/>열 벡터 결과"]
        SER["직렬화<br/>행 단위(PG 프로토콜) 또는 열 단위(Arrow)"]
        EX --> SER
    end
    SER --> SK["커널 소켓 버퍼"]
    SK -- "네트워크" --> CK["클라이언트 소켓"]
    subgraph CLI["클라이언트 프로세스"]
        DRV["드라이버<br/>역직렬화"]
        DF["DataFrame"]
        DRV --> DF
    end
    CK --> DRV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class EX,SER,DRV proc
    class SK,CK store
    class DF ext
```

| UDF 종류 | 인라인 가능? | 강의 포인트 |
| --- | --- | --- |
| SQL 식 함수(매크로) | 쉬움 | 사실상 텍스트 치환 |
| 절차형(IF, 대입, RETURN) | Froid로 가능 | 루프는 못 함 |
| 루프 포함 | Apfel(재귀 CTE로 변환, SIGMOD 2021) | 옵티마이저가 LATERAL을 잘 못 풀면 원본보다 느릴 수도 |
| 동적 SQL(문자열 조립 후 EXECUTE) | 불가 | GitHub 조사에서 5% 미만이라 무시해도 됨 |
| 외부 언어(Python, Java) | 불가 | 벡터 단위 호출(Arrow)로 호출 횟수라도 줄임 |

## 3. 동작 흐름: 결과가 클라이언트에 도착하기까지

**그림 9-3. 동작 흐름: 결과가 클라이언트에 도착하기까지**

```mermaid
sequenceDiagram
    autonumber
    participant E as 실행 엔진(열 벡터)
    participant S as 직렬화
    participant K as 커널(TCP)
    participant C as 클라이언트(pandas 등)
    E->>S: 열 벡터
    S->>S: 행 단위 텍스트로 바꿈 (TSV/JSON: 숫자→문자열)
    S->>K: send() 시스템 호출, 사용자→커널 버퍼 복사
    K->>C: 네트워크
    C->>C: 문자열 파싱 → 다시 열로 모음
    Note over S,C: Arrow/Native는 2단계와 5단계가 거의 없음<br/>(메모리 형식 그대로)
```

"Don't Hold My Data Hostage"(Raasveldt·Mühleisen 2017)는 같은 결과를 여러 DB에서 받는 시간을 쟀습니다. 같은 머신인데도 일부 시스템은 실행보다 **결과 전송에 몇 배** 더 걸렸습니다. 결론은 (1) 열 단위로 벡터씩, (2) 빠른 네트워크에서는 무거운 압축(gzip) 대신 가벼운 압축이나 무압축, (3) 텍스트 대신 바이너리, (4) 고정 길이 값은 패딩 없이 그대로였습니다. DuckDB와 Arrow 생태계가 여기서 나왔습니다.

## 4. 기능 한눈에

| 항목 | 내용 | 강의 포인트 |
| --- | --- | --- |
| ODBC(1992) / JDBC(1997) | 표준 연결 API, 드라이버가 변환 | 행 단위 API라 열 엔진에는 비효율 |
| PostgreSQL wire protocol | 가장 많이 재사용되는 프로토콜 | Redshift·CockroachDB·DuckDB 서버 확장 등. 프로토콜만 맞추면 부족하고 카탈로그·함수까지 맞춰야 pgAdmin 같은 도구가 동작 |
| Arrow Flight / ADBC | Arrow 배치를 그대로 전송 | DuckDB, Snowflake, BigQuery, Dremio 지원 |
| DPDK | 사용자 공간에서 NIC 폴링 | TCP 스택을 직접 구현해야 해서 어려움 |
| RDMA / RoCE | 원격 메모리 직접 읽기·쓰기 | 전용 하드웨어 필요 |
| io_uring | 제출·완료 링 버퍼 | 시스템 호출·블로킹 감소. 디스크·네트워크 둘 다 |
| eBPF | 로직을 커널로 내림 | CMU의 PostgreSQL 프록시 연구(Tigger): 인증은 사용자 공간, 패킷 전달은 eBPF. [eBPF 코스](../../../observability/ebpf/README.md) 참고 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　함수 호출 단위와 데이터 이동 → 왕복 횟수와 전송 크기

1. **Skydive에 요청** “이 실습에서 ‘함수 호출 단위와 데이터 이동’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 9-1. UDF 세 가지 방식 비교 (DuckDB)’입니다.
3. **결과 확인** **왕복 횟수와 전송 크기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 옵티마이저 입장에서 절차형 UDF가 "블랙박스"라서 생기는 문제 세 가지는?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 9-1. UDF 세 가지 방식 비교 (DuckDB)

Python 패키지가 필요합니다(`pip install duckdb pyarrow`, [LAB 안내](../labs/README.md)).

```bash
python3 -I "$OLAP_LABS/udf.py"
```

예상 출력:

<!-- lab: expect -->
```text
세금 sum(round(price*1.1, 2)), sales 500만 행
  Python UDF(행 단위)       결과   2,750,700,800.55   1.995초
  Arrow UDF(벡터 단위)       결과   2,750,700,097.92   1.022초
  SQL 매크로(인라인)           결과   2,750,700,844.26   0.048초
할인 규칙(IF/ELSE), sales 500만 행
  Python UDF(행 단위)       결과   7,064,484,321.37   0.893초
  CASE WHEN 매크로          결과   7,064,484,321.37   0.022초
```

| 방식 | 세금 계산 | 할인 규칙 |
| --- | --- | --- |
| Python UDF(행 단위) | 약 1.8초 | 약 0.78초 |
| Arrow UDF(벡터 단위) | 약 1.3초 | - |
| SQL로 인라인 | 약 0.036초 (**50배**) | 약 0.027초 (**29배**) |

- 할인 규칙의 매크로는 Froid가 만드는 모양(IF/ELSE → CASE WHEN) 그대로입니다. 인라인하면 엔진의 벡터화·병렬 실행을 그대로 탑니다.
- Arrow UDF는 호출 횟수를 행 수에서 벡터 수로 줄이지만, 데이터를 Python 쪽으로 넘기는 비용이 남습니다.
- **세금 결과가 세 방식 모두 조금씩 다릅니다.** Python `round()`, Arrow `round`(기본 짝수 반올림), DuckDB `round`(0에서 먼 쪽 반올림)의 규칙이 달라서입니다. UDF를 다른 언어로 옮길 때는 결과 검증이 필수입니다.

### LAB 9-2. 결과 형식별 전송량 (ClickHouse)

같은 100만 행을 7가지 형식으로 받아 크기, zstd 압축 후 크기, 서버 처리 시간을 잽니다.

```bash
Q="SELECT * FROM sales LIMIT 1000000"
printf '%-12s %12s %12s %6s\n' 형식 원본바이트 zstd바이트 ms
for f in TSV CSV JSONEachRow RowBinary Native ArrowStream Parquet; do
  raw=$(chq "$Q FORMAT $f" | wc -c)
  z=$(chqz "$Q FORMAT $f" | wc -c)
  ms=$(cht "$Q FORMAT $f" | sed -n 2p | awk -F'│' '{gsub(/ /,"",$2); print $2}')
  printf '%-12s %12s %12s %6s\n' "$f" "$raw" "$z" "$ms"
done
```

출력 예시(행 순서가 실행마다 조금 달라 바이트 수는 근사값):

```text
형식       원본바이트 zstd바이트     ms
TSV              72773319     16100690    104
CSV              78772608     16327808    104
JSONEachRow     159770771     18014647    242
RowBinary        68988365     15475919     85
Native           69002402     11689638     96
ArrowStream      27568960     18134067    117
Parquet          10741369     10646164    131
```

- **JSON은 TSV의 2.2배**입니다. 행마다 열 이름을 반복하기 때문입니다. 서버 시간도 2배 이상입니다.
- 텍스트(TSV)와 행 단위 바이너리(RowBinary)는 크기가 비슷합니다. 이 데이터는 `url` 같은 긴 문자열이 대부분이라, 숫자를 바이너리로 바꾸는 이득이 작습니다.
- **Native(ClickHouse의 열 단위 형식)는 zstd로 압축하면 가장 작은 축**입니다. 같은 열의 값이 붙어 있어 압축이 잘 됩니다. 같은 데이터를 행 단위(RowBinary)로 압축하면 약 3분의 1 더 큽니다.
- ArrowStream이 원본에서 작은 것은 ClickHouse가 Arrow 출력을 기본으로 LZ4로 압축하기 때문입니다(`output_format_arrow_compression_method`). 이미 압축된 것을 zstd로 다시 압축하면 오히려 덜 줄어듭니다. Parquet도 이미 zstd라 거의 변하지 않습니다.

### LAB 9-3. 시스템 호출이 얼마나 되나

```bash
for f in TSV Parquet; do
  echo "== $f"
  strace -c -f -e trace=network,read,write curl -sS --noproxy '*' -u "$CH_USER:$CH_PASS" \
    "$CH_URL/?database=lab" --data-binary "SELECT * FROM sales LIMIT 1000000 FORMAT $f" -o /dev/null 2>&1 \
    | grep -E 'recvfrom|write$|total'
done
```

출력 예시(요지, 호출 수는 네 번째 열):

```text
== TSV
 56.25    0.010543          14       726           recvfrom
 38.87    0.007285           0      9289           write
100.00    0.041354           4     10074         3 total
== Parquet
 69.70    0.013558           9      1379           write
 26.48    0.005150          37       138           recvfrom
100.00    0.019451          12      1578         3 total
```

같은 100만 행인데 TSV는 클라이언트 쪽 시스템 호출이 약 1만 번, Parquet은 약 1,600번입니다. 보내는 바이트가 7분의 1이니 받는 횟수(`recvfrom`)와 파일에 쓰는 횟수(`write`)가 함께 줄었습니다. 호출마다 커널↔사용자 공간 전환과 버퍼 복사가 있습니다. io_uring은 이런 호출을 링 버퍼로 묶어 줄이고, kernel bypass는 커널을 아예 건너뜁니다. (`strace`가 없으면 `sudo apt-get install strace`. 컨테이너에 따라 ptrace가 막혀 있을 수 있습니다.)

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| 인라인 못 하는 UDF | 루프, 동적 SQL, 외부 언어 | Arrow 벡터 UDF, 결과 캐시, 로직을 앱으로 |
| 인라인한 쿼리가 거대해짐 | LATERAL·상관 서브쿼리 범벅 | 임의 쿼리를 풀 수 있는 unnesting 필요([10강](10-optimizer.md)) |
| 반올림·NULL·오버플로 의미 차이 | 언어마다 규칙이 다름 | 이식 후 결과 비교 테스트 |
| 프로토콜 호환 | 새 DB가 PostgreSQL 프로토콜을 흉내 내도 카탈로그가 다르면 도구가 깨짐 | 카탈로그 테이블·함수까지 구현 |
| Kernel bypass | 전용 NIC·디버깅 어려움 | 클라우드에서는 io_uring 정도가 현실적 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `ModuleNotFoundError: duckdb` | `python3 -c "import duckdb, pyarrow"` | `pip install duckdb pyarrow` (CLI `duckdb-cli`와 별개) |
| udf.py가 DB 파일 잠김 오류 | 다른 duckdb 프로세스가 쓰기 모드로 열고 있음 | 다른 `dq` 실행이 끝난 뒤 다시 실행 |
| `chqz` 결과가 원본과 크기가 같음 | 압축이 안 됨 | URL에 `enable_http_compression=1`, 헤더 `Accept-Encoding: zstd`가 있는지(env.sh의 `chqz` 사용) |

## 확인 문제

1. 옵티마이저 입장에서 절차형 UDF가 "블랙박스"라서 생기는 문제 세 가지는?
2. Froid가 IF/ELSE와 변수 대입을 각각 무엇으로 바꾸나?
3. LAB 9-1에서 Arrow UDF가 Python UDF보다 빠르지만 매크로보다 훨씬 느린 이유는?
4. LAB 9-2에서 Native를 zstd로 압축한 크기가 RowBinary를 압축한 것보다 작은 이유는?
5. "빠른 네트워크에서는 gzip 같은 무거운 압축이 손해"인 이유는?

<details><summary>답</summary>

1. 비용과 선택도를 몰라 계획을 잘 못 세우고, 행마다 따로 호출해야 하며(RBAR), 병렬화하거나 다른 연산과 순서를 바꾸지 못합니다. UDF 안의 쿼리도 행마다 다시 실행됩니다.
2. IF/ELSE는 CASE WHEN 식으로, 변수 대입은 `SELECT 식 AS 변수` 형태의 서브쿼리로 바꾸고, 영역들을 OUTER APPLY(LATERAL)로 이어 붙입니다.
3. Arrow UDF는 호출을 벡터 단위로 묶지만, 여전히 엔진 밖(Python)으로 데이터를 넘기고 결과를 받아와야 합니다. 매크로는 엔진 안의 벡터화 연산으로 끝납니다.
4. 열 단위 형식은 같은 열의 값들이 붙어 있어 비슷한 패턴이 연속되므로 압축기가 더 잘 찾습니다. 행 단위는 서로 다른 타입의 값이 번갈아 나옵니다.
5. 압축·해제에 쓰는 CPU 시간이 네트워크로 아끼는 시간보다 커지기 때문입니다. 네트워크가 빠를수록 절약되는 시간이 작습니다.

</details>
