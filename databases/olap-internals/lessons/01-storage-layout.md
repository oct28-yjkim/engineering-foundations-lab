# 01. 저장 레이아웃 — 행·열·PAX와 Parquet 파일 속

[학습 순서](../learning-path.md) · [← 00 현대 OLAP](00-overview.md) · [다음: 02 인코딩·압축 →](02-encoding-compression.md)

[용어 사전](../glossary.md#01-저장-레이아웃) · 원 강의 [#02 Data Formats & Encoding I](https://www.youtube.com/watch?v=1hdynBJo3ew) (83분) · 필수 논문 [An Empirical Evaluation of Columnar Storage Formats (VLDB 2024)](https://15721.courses.cs.cmu.edu/spring2024/papers/02-data1/p148-zeng.pdf)

한 달 매출을 계산하는 데는 주문 날짜와 금액만 있으면 됩니다. 열별로 저장하면 다른 열을 건너뛸 수 있습니다. **Parquet와 ORC**가 행 묶음마다 날짜의 최솟값과 최댓값까지 기록해 두면 해당 월이 빠진 묶음도 건너뛸 수 있습니다.

이 강의를 마치면:

- NSM(행)·DSM(열)·PAX(행 묶음 안에서 열) 배치를 그림으로 그리고 각자 유리한 쿼리를 말합니다.
- Parquet 파일의 footer → row group → column chunk → page 구조를 직접 열어 봅니다.
- 정렬 순서와 row group 크기가 "건너뛰는 양"을 어떻게 바꾸는지 숫자로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| NSM (N-ary Storage Model) | 학생 카드 한 장에 모든 정보 | 한 행의 모든 열을 붙여 저장(행 지향) |
| DSM (Decomposition Storage Model) | 과목별 성적표 | 열마다 따로 저장(열 지향) |
| PAX | 반별 묶음 안에 과목별 성적표 | 여러 행을 한 묶음으로 나눈 뒤 각 묶음 안에서 같은 열의 값끼리 모아 저장하는 방식 |
| Row group | 반 | PAX의 행 묶음. Parquet 용어(ORC는 stripe) |
| Column chunk | 반 안의 한 과목 성적표 | row group 안 한 열의 데이터 |
| Page | 성적표 한 장 | column chunk를 다시 나눈 단위, 인코딩·압축 단위 |
| Footer | 책 뒤쪽 인덱스 | 파일 끝에 있는 메타데이터: 스키마, row group 위치, 통계 |
| Zone map | 반별 최고점·최저점 | 묶음마다 min/max. 조건과 범위가 안 겹치면 건너뜀 |
| Tuple reconstruction(stitch) | 과목별 성적표를 학생별로 다시 합치기 | 열로 나눠 둔 값을 같은 행끼리 다시 붙이기 |

## 2. 구조: 세 가지 배치와 Parquet 파일

**그림 1-1. 물리 구조: NSM·DSM·PAX의 바이트 배치**

```mermaid
flowchart LR
    subgraph NSM["NSM (행)"]
        direction TB
        n1["id1 날짜1 가격1"] --- n2["id2 날짜2 가격2"] --- n3["id3 날짜3 가격3"]
    end
    subgraph DSM["DSM (열)"]
        direction TB
        d1["id1 id2 id3 ..."] --- d2["날짜1 날짜2 날짜3 ..."] --- d3["가격1 가격2 가격3 ..."]
    end
    subgraph PAX["PAX = Parquet·ORC"]
        direction TB
        g1["row group 0<br/>[id 묶음][날짜 묶음][가격 묶음]"] --- g2["row group 1<br/>[id 묶음][날짜 묶음][가격 묶음]"] --- ft["footer<br/>스키마·위치·min/max"]
    end
```

**그림 1-2. 논리 구조: 같은 표 sales를 세 배치가 묶는 단위**

```mermaid
flowchart LR
    T["표 sales<br/>id · sale_date · price"] --> R["행 단위로 묶기"] --> NSM["NSM"]
    T --> C["열 단위로 묶기"] --> DSM["DSM"]
    T --> RC["행 그룹으로 자른 뒤<br/>그 안에서 열 단위"] --> PAX["PAX (Parquet·ORC)"]
    PAX --> ST["row group마다 열 통계<br/>min · max · null 수"]
    ST -. "조건과 안 겹치면 건너뜀" .-> RC
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class T store
    class NSM,DSM,PAX proc
```

**그림 1-3. 물리 구조: Parquet 파일 내부 (row group·column chunk·footer)**

```mermaid
flowchart TB
    F["sales.parquet (74MB)"] --> RG0["row group 0<br/>122,880행"]
    F --> RG1["row group 1"]
    F --> RGn["... row group 40"]
    F --> FT["footer (37,886바이트)<br/>+ 4바이트 footer 길이 + 'PAR1'"]
    RG0 --> CC1["column chunk: sale_date<br/>min 2024-01-01 / max 2024-01-18"]
    RG0 --> CC2["column chunk: price"]
    CC1 --> PG["data page들<br/>(dictionary page + 인코딩된 값)"]
```

| 배치 | 유리한 쿼리 | 불리한 쿼리 |
| --- | --- | --- |
| NSM | 한 행 전체 읽기·쓰기(OLTP) | 열 몇 개만 훑는 집계: 안 쓰는 열까지 읽음 |
| DSM | 열 몇 개 집계, 압축 효율 높음 | 행 전체 복원: 열 파일마다 오가야 함 |
| PAX | 둘의 절충: 열 지향의 이점 + 한 행의 값이 같은 묶음 안에 있음 | 아주 넓은 테이블은 묶음당 행 수가 줄어 벡터화 여지가 작아짐 |

**왜 footer가 끝에 있나?** Parquet은 HDFS 시절에 태어났고, HDFS는 파일 끝에 덧붙이기만 됩니다. 데이터를 다 쓴 뒤에야 위치·통계를 알 수 있으니 맨 끝에 씁니다. 읽을 때는 마지막 8바이트(footer 길이 4바이트 + `PAR1`)부터 봅니다.

## 3. 동작 흐름: `WHERE sale_date = '2025-06-01'`을 S3의 Parquet에서

**그림 1-4. 동작 흐름: `WHERE sale_date = '2025-06-01'`을 S3의 Parquet에서**

```mermaid
sequenceDiagram
    autonumber
    participant E as 실행 엔진
    participant S3 as 객체 저장소
    E->>S3: GET 마지막 8바이트 (byte range)
    S3-->>E: footer 길이 37,886 + "PAR1"
    E->>S3: GET footer
    S3-->>E: 41개 row group의 sale_date min/max
    E->>E: zone map 비교: 겹치는 row group은 1개뿐
    E->>S3: GET 그 row group의 sale_date·price column chunk 바이트 범위만
    S3-->>E: 2개 column chunk
    E->>E: 디코딩 → 필터 → 집계
```

강의 포인트: S3에서도 **byte range 요청**이 되므로 파일 전체를 받지 않습니다. footer → 필요한 row group → 필요한 열만 읽습니다.

## 4. 기능 한눈에: 파일 형식 설계 결정 (필수 논문의 분류)

| 설계 항목 | Parquet | ORC | 강의·논문의 평가 |
| --- | --- | --- | --- |
| 행 묶음 | row group (행 수 또는 크기 기준) | stripe (크기 기준 64MB) | 벡터화·스레드 병렬에 충분한 행이 들어가야 함 |
| 메타데이터 위치 | footer (Thrift) | footer (protobuf) | 둘 다 끝. zone map 통계는 Parquet에 2018~19년 추가 |
| 타입 시스템 | 물리 타입 몇 개 + 논리 타입 확장 | 더 풍부한 타입 | 논리 타입으로 확장하는 방식이 단순 |
| 인코딩 | 모든 타입에 dictionary | 문자열만 dictionary | 실측은 Parquet 쪽이 유리([02강](02-encoding-compression.md)) |
| 블록 압축 | Snappy·zstd·gzip 선택 | zlib·zstd 등 | 요즘 디스크·네트워크가 빨라 CPU 비용이 더 문제 |
| 필터 | zone map, bloom filter(split block) | zone map, bloom | split block bloom은 캐시 라인 하나 안에서 검사 |
| 중첩 데이터 | Dremel shredding | length/presence | [02강](02-encoding-compression.md) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　행과 열을 놓는 순서 → 조회에 필요한 바이트 수

1. **Skydive에 요청** “이 실습에서 ‘행과 열을 놓는 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. Parquet 파일을 끝에서부터 열기’입니다.
3. **결과 확인** **조회에 필요한 바이트 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** PAX가 순수 DSM보다 행 복원에 유리한 이유는?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 1-1. Parquet 파일을 끝에서부터 열기

```bash
tail -c 8 "$OLAP_WORK/data/sales.parquet" | od -An -c
tail -c 8 "$OLAP_WORK/data/sales.parquet" | head -c 4 | od -An -tu4
```

예상 출력:

<!-- lab: expect -->
```text
 376 223  \0  \0   P   A   R   1
      37886
```

마지막 4바이트가 매직 넘버 `PAR1`, 그 앞 4바이트(리틀 엔디언)가 footer 길이 37,886바이트입니다. 74MB 파일에서 메타데이터는 0.05%입니다.

### LAB 1-2. footer에 든 것: row group과 zone map

```bash
dq "SELECT count(DISTINCT row_group_id) AS row_groups,
           min(row_group_num_rows) AS min_rows, max(row_group_num_rows) AS max_rows
    FROM parquet_metadata('data/sales.parquet')"
dq "SELECT row_group_id, stats_min, stats_max, compression, encodings
    FROM parquet_metadata('data/sales.parquet')
    WHERE path_in_schema = 'sale_date' AND row_group_id IN (0, 1, 40)"
```

| row_group_id | stats_min | stats_max |
| --- | --- | --- |
| 0 | 2024-01-01 | 2024-01-18 |
| 1 | 2024-01-18 | 2024-02-05 |
| 40 | 2025-12-19 | 2025-12-31 |

41개 row group(122,880행씩, 마지막은 84,800행)이 날짜 순으로 깔끔하게 나뉘어 있습니다. 데이터가 날짜 순으로 들어갔기 때문입니다.

### LAB 1-3. 정렬 순서가 건너뛰는 양을 결정한다

```bash
dq "COPY (SELECT * FROM sales ORDER BY hash(sale_id))
    TO 'data/sales_shuffled.parquet' (FORMAT parquet, ROW_GROUP_SIZE 122880)"
for f in sales sales_shuffled; do
  dq "EXPLAIN ANALYZE SELECT count(*), sum(price) FROM 'data/$f.parquet'
      WHERE sale_date = DATE '2025-06-01'" | grep -E 'Row Groups Scanned|Total Time'
done
```

| 파일 | Row Groups Scanned | 시간(예) |
| --- | --- | --- |
| 날짜 순 | 1 / 41 | 0.018초 |
| 섞인 순서 | 41 / 41 | 0.034초 |

같은 데이터, 같은 결과(6,840행)인데 섞인 파일은 모든 row group의 min/max가 2024-01-01~2025-12-31이라 하나도 못 건너뜁니다. 로컬 디스크에서는 2배 차이지만 S3에서는 요청 수가 41배라 차이가 훨씬 큽니다. **자주 거르는 열로 정렬해 쓰는 것**이 가장 싼 최적화입니다.

### LAB 1-4. row group 크기의 trade-off

```bash
for rg in 10000 122880 1000000; do
  dq "COPY sales TO 'data/rg_$rg.parquet' (FORMAT parquet, ROW_GROUP_SIZE $rg)"
  echo "== ROW_GROUP_SIZE $rg: $(du -h "$OLAP_WORK/data/rg_$rg.parquet" | cut -f1)"
  dq "EXPLAIN ANALYZE SELECT sum(price) FROM 'data/rg_$rg.parquet'
      WHERE sale_date = DATE '2025-06-01'" | grep -E 'Row Groups Scanned'
done
```

| row group 크기 | 파일 크기 | 건너뛰기 | 해석 |
| --- | --- | --- | --- |
| 10,000행 | 95MB | 2 / 489 | 잘게 나눌수록 정밀하게 건너뛰지만, 묶음마다 dictionary·메타데이터를 따로 둬서 파일이 커짐 |
| 122,880행 | 71MB | 1 / 41 | DuckDB 기본값 |
| 1,000,000행 | 57MB | 1 / 5 | 압축은 좋지만 한 번에 읽는 단위가 커서 덜 건너뜀, 병렬 단위도 줄어듦 |

### LAB 1-5. 열 지향의 이득을 바이트로 (ClickHouse)

```bash
cht "SELECT sum(price) FROM sales"
cht "SELECT * FROM sales FORMAT Null"
cht "SELECT sum(price) FROM sales WHERE sale_date = '2025-06-01'"
```

| 쿼리 | read_rows | read |
| --- | --- | --- |
| 열 1개 집계 | 5,000,000 | 38 MiB |
| 모든 열 | 5,000,000 | 348 MiB |
| 열 1개 + 날짜 조건 | 16,384 | 192 KiB |

열 하나만 읽으면 9분의 1, 정렬 키(`ORDER BY (sale_date, store_id)`) 조건까지 걸면 granule(8,192행) 2개만 읽습니다. ClickHouse의 granule은 Parquet의 row group보다 훨씬 작은 건너뛰기 단위입니다.

```bash
chq "EXPLAIN indexes = 1 SELECT sum(price) FROM sales WHERE sale_date = '2025-06-01'" \
  | grep -E 'Keys|Condition|Parts|Granules'
```

예상 출력:

<!-- lab: expect -->
```text
│  Keys:
      Parts: 1 | Granules: 2
          Keys:
          Parts: 1/5
          Granules: 135/611
          Keys:
          Condition: (sale_date in [20240, 20240])
          Parts: 1/1
          Granules: 2/135
```

part 단위 min/max로 612개 granule 중 약 135개(part 하나)를 고르고, 그 안에서 정렬 키 인덱스로 2개까지 줄입니다. 가운데 숫자는 백그라운드 병합 상태에 따라 조금 달라질 수 있습니다.

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| Parquet 파일은 불변 | 한 행만 고쳐도 파일을 다시 써야 함 | Delta·Iceberg가 "삭제 벡터 + 새 파일"로 관리 |
| zone map은 정렬·클러스터링에 의존 | 섞인 데이터는 하나도 못 건너뜀(LAB 1-3) | 자주 거르는 열로 정렬, 주기적 재정렬(클러스터링) |
| 아주 넓은 테이블(수백 열) | footer가 커지고 row group당 행 수가 작아짐 | 필요한 열만 별도 테이블로, row group을 바이트 기준으로 |
| 가변 길이 값(문자열) | 오프셋 계산으로 바로 못 찾음 | dictionary로 고정 길이 코드화([02강](02-encoding-compression.md)) |
| 작은 파일 수만 개 | footer 읽기·요청 수가 데이터보다 비쌈 | 수백 MB로 합치기(compaction) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 조건이 있는데 Parquet 스캔이 느림 | `EXPLAIN ANALYZE`의 `Row Groups Scanned`, `parquet_metadata`의 그 열 min/max가 겹치는지 |
| ClickHouse가 전체 granule을 읽음 | `EXPLAIN indexes = 1`의 `Condition`, 조건 열이 `ORDER BY` 키의 앞쪽인지 |
| 파일이 예상보다 큼 | row group 크기, 열마다 `encodings`(PLAIN이면 dictionary가 안 걸림) |

## 확인 문제

1. PAX가 순수 DSM보다 행 복원에 유리한 이유는?
2. 섞인 파일(LAB 1-3)에서 row group 크기를 10,000으로 줄이면 건너뛰기가 나아질까요?
3. Parquet footer가 파일 끝에 있는 역사적 이유는?
4. row group을 무조건 크게 하면 안 되는 이유 두 가지는?

<details><summary>답</summary>

1. 한 행의 모든 열 값이 같은 row group 안에 모여 있어서, 묶음 하나만 읽으면 그 행들을 복원할 수 있습니다. DSM은 열 파일마다 멀리 떨어진 위치를 오가야 합니다.
2. 거의 아닙니다. 날짜가 무작위로 섞여 있으면 1만 행짜리 묶음도 대부분 전체 범위(2024~2025)를 덮어서 min/max가 조건과 겹칩니다. 문제는 크기가 아니라 정렬입니다.
3. Parquet이 쓰이던 HDFS는 파일 끝에 덧붙이기만 허용했고, 메타데이터(위치·통계)는 데이터를 다 쓴 뒤에야 알 수 있기 때문입니다.
4. 건너뛰는 단위가 커져 불필요하게 읽는 양이 늘고, 병렬로 나눌 단위(스레드·노드에 배정할 묶음)가 줄어듭니다. 메모리에 한 묶음을 올릴 때 부담도 커집니다.

</details>
