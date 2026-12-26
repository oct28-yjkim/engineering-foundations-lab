# 04. 저장 모델과 압축 — 행으로 둘까, 열로 둘까

[학습 순서](../learning-path.md) · [← 03 버퍼 풀](03-buffer-pool.md) · [다음: 05 해시 테이블 →](05-hash-tables.md)

[용어 사전](../glossary.md#04-저장-모델과-압축) · 원 강의 [#06 Column-Store Databases](https://www.youtube.com/watch?v=yWnToWrskXE) · 노트 [06-storage3.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/06-storage3.pdf)

주문 한 건을 고칠 때는 그 주문의 정보가 한곳에 모여 있으면 편합니다. 한 달 매출을 더할 때는 금액만 모여 있으면 됩니다. 같은 표를 **행과 열** 중 어느 쪽으로 묶어 저장하느냐에 따라 읽는 양과 압축 효율이 달라집니다.

이 강의를 마치면:

- OLTP, OLAP, HTAP를 대표 쿼리로 구분합니다.
- NSM·DSM·PAX의 읽기량 차이를 계산합니다.
- RLE, 비트 패킹, 델타, 사전, 비트맵 인코딩이 각각 어떤 데이터에 맞는지 고릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| OLTP | 편의점 계산대 | 짧은 트랜잭션이 적은 행을 자주 읽고 씀(댓글 1건, 장바구니 1건) |
| OLAP | 분기 결산 | 많은 행을 훑어 집계(특정 날 피츠버그에서 가장 많이 팔린 물건) |
| HTAP | 계산대 옆 결산실 | 주문 처리와 매출 분석을 한 시스템에서 함께 지원하는 방식. SingleStore와 TiDB가 예입니다. |
| NSM(행 저장) | 학생별 신상 카드 | 한 튜플의 모든 열을 연속 저장 |
| DSM(열 저장) | 과목별 성적표 | 열마다 따로 저장 |
| PAX | 반별로 묶은 과목 성적표 | 행 그룹으로 나눈 뒤 그 안에서 열별로. Parquet·ORC의 구조 |
| 늦은 실체화 | 필요할 때만 꺼내기 | 압축·열 상태로 최대한 처리하고 마지막에 튜플을 조립 |
| RLE | "흰 돌 857개" | 같은 값이 연속되면 (값, 개수) |
| 사전 인코딩 | 학교 이름을 코드로 | 값을 작은 정수 코드로 바꾸고 사전을 따로 둠 |

## 2. 구조: 세 가지 저장 모델

**그림 4-1. 물리 구조: NSM·DSM·PAX의 페이지 배치**

```mermaid
flowchart LR
    subgraph NSM["NSM: 페이지 = 행 묶음"]
        N1["id,name,age,city | id,name,age,city | ..."]
    end
    subgraph DSM["DSM: 열마다 파일"]
        D1["id id id ..."]
        D2["name name ..."]
        D3["age age age ..."]
    end
    subgraph PAX["PAX(Parquet 행 그룹)"]
        P1["행 그룹 1: id들 | name들 | age들"]
        P2["행 그룹 2: id들 | name들 | age들"]
        P3["푸터: 열 위치·통계(맨 마지막에 기록)"]
    end
```

**그림 4-2. 논리 구조: 같은 테이블을 워크로드가 읽는 방향**

```mermaid
flowchart LR
    T["테이블 = 행 × 열"] --> OLTP["OLTP 쿼리<br/>행 하나의 모든 열"]
    T --> OLAP["OLAP 쿼리<br/>열 몇 개의 모든 행"]
    OLTP -- "한 페이지에서 끝" --> NSM["NSM이 유리"]
    OLAP -- "필요한 열 파일만" --> DSM["DSM이 유리"]
    NSM -. "둘의 절충" .-> PAX["PAX<br/>행 그룹 안에서 열로"]
    DSM -.-> PAX
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class T store
    class OLTP,OLAP proc
```

DSM에서 튜플을 다시 맞추는 방법은 보통 **고정 길이 오프셋**입니다. 각 열의 i번째 값이 i번째 튜플입니다. 가변 길이 문자열은 사전 압축으로 고정 길이 코드로 바꿉니다.

## 3. 동작 흐름: 위키백과 예제 두 쿼리

**그림 4-3. 동작 흐름: 위키백과 예제 두 쿼리**

```mermaid
sequenceDiagram
    autonumber
    participant Q1 as OLTP: 로그인 시각 갱신
    participant Q2 as OLAP: .gov 로그인 월별 집계
    participant N as 행 저장
    participant C as 컬럼 저장
    Q1->>N: 인덱스 → record ID → 페이지 1개에서 행 전체
    Q1->>C: 컬럼 수만큼 페이지를 따로 읽고 씀(1000컬럼이면 1000페이지)
    Q2->>N: 모든 페이지를 읽음, 필요 없는 컬럼까지 버퍼 풀로
    Q2->>C: hostname·lastLogin 컬럼만 읽음, 압축된 채로 필터
```

## 4. 기능 한눈에

| 압축 방식 | 잘 맞는 데이터 | 강의 포인트 |
| --- | --- | --- |
| RLE | 정렬된 저카디널리티(성별, 지역) | 정렬하지 않으면 오히려 커짐. 최적 정렬 열 선택은 NP-hard |
| 비트 패킹 | 범위가 작은 정수 | INT로 선언한 나이를 6~8비트로. 큰 예외값은 패치 테이블(Redshift mostly8) |
| 비트맵 | 값 종류가 아주 적을 때 | 우편번호 4만 종이면 폭발. 현실은 Roaring bitmap |
| 델타 | 단조 증가(타임스탬프, ID) | 이전 값과의 차이만. RLE와 겹쳐 쓰면 더 작음 |
| frame of reference | 값이 몰려 있는 정수 | 전역 최솟값 기준 차이 |
| 사전 | 반복되는 문자열 | 순서 보존 사전이면 `LIKE 'And%'`를 정수 범위 비교로. `SELECT DISTINCT`는 사전만 봐도 됨 |
| 범용(zstd, LZ4) | 무엇이든 | DBMS 입장에서는 불투명한 블록이라 풀어야 읽음. MySQL 압축 페이지는 mod log로 일부 우회 |

역사 한 줄: PAX는 Anastasia Ailamaki(2001)의 제안이고, 오늘날 Parquet·ORC·Meta Nimble·SpiralDB Vortex가 같은 생각입니다. Parquet 메타데이터는 Thrift로 직렬화되어 부분만 읽기 어렵고([Parquet 형식 문서](https://parquet.apache.org/docs/file-format/metadata/)), 새 포맷들은 FlatBuffers 같은 방식으로 이를 개선합니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　행과 열의 저장 순서 → 읽은 바이트 수와 압축 크기

1. **Skydive에 요청** “이 실습에서 ‘행과 열의 저장 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 행 저장과 열 저장의 읽기량’입니다.
3. **결과 확인** **읽은 바이트 수와 압축 크기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 1000행에서 city가 2종류일 때 RLE가 정렬 여부에 따라 얼마나 달라졌나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 행 저장과 열 저장의 읽기량

```bash
source databases/db-internals/labs/env.sh
dbi nsm
```

예상 출력:

<!-- lab: expect -->
```text
행 1000개, 행 크기 24B, 페이지 4096B
[NSM 행 저장] 한 페이지에 행 170개. 두 컬럼만 필요해도 전 페이지 6개 읽음
[DSM 컬럼 저장] 컬럼별 페이지 수 {'id': 1, 'name': 2, 'age': 1, 'city': 2}. 필요한 ['age', 'city']만 읽으면 3개
결과: Busan 143명, 평균 나이 34.48
[OLTP] id=7 한 행 전체 읽기: NSM 1페이지, DSM 컬럼 4개에서 1페이지씩 = 4페이지(튜플 재조립 비용)
[PAX] 페이지 안에서만 컬럼별로 묶음: 한 페이지 = 한 행 그룹, 그 안은 컬럼 순서 (Parquet row group과 같은 생각)
```

### 5-2. 압축 방식 비교

```bash
source databases/db-internals/labs/env.sh
dbi compress
```

예상 출력:

<!-- lab: expect -->
```text
[1] RLE (run-length): 정렬된 city 컬럼
  원본 1000개 값 -> (값, 개수) [['Busan', 143], ['Seoul', 857]]. 정렬해야 효과가 큼
  정렬 안 된 city: run 286개

[2] 사전(dictionary) 인코딩: name 컬럼
  사전 {'Choi': 0, 'Kim': 1, 'Lee': 2, 'Park': 3}, 코드 앞 8개 [1, 2, 3, 0, 1, 2, 3, 0]
  원본 문자열 3500B -> 코드 2비트 x 1000 = 250B + 사전. 사전을 정렬해 두면 name > 'L' 같은 범위 조건을 코드로 바로 비교 가능

[3] 비트 패킹: age 컬럼(20~49)
  int32 4000B -> 6비트씩 = 750B

[4] 델타 + 비트 패킹: 1분 간격 타임스탬프
  앞 4개 [1700000002, 1700000061, 1700000123, 1700000180] -> 기준값 1700000002 + 차이 [59, 62, 57]...
  int64 8000B -> 8B + 6비트 x 999 = 757B

[5] 비트맵 인코딩: city 값마다 비트 벡터 하나 (값 종류가 적을 때만)
  Seoul: 1의 개수 857, 앞 16비트 0111111011111101
  Busan: 1의 개수 143, 앞 16비트 1000000100000010
  비트맵 2개 = 250B. 값이 1만 종류면 1만 x 1000비트 = 1.25MB -> 손해

[6] 범용 압축(zlib)과 비교: 블록 단위라 압축을 풀어야 읽을 수 있음
  name CSV 4499B -> zlib 57B. 하지만 쿼리 시 전부 풀어야 함(사전·RLE는 압축된 채 비교 가능)
```

zlib가 숫자상으론 가장 작지만, 쿼리할 때마다 블록 전체를 풀어야 합니다. 사전·RLE·비트 패킹은 압축된 상태로 비교·집계가 가능하다는 점이 핵심입니다.

### 5-3. 진짜 열 DB로 확인(선택)

같은 저장소의 [DuckDB 코스](../../duckdb/README.md)에서 `PRAGMA storage_info`로 열별 압축 방식(RLE, Dictionary, BitPacking 등)을 직접 볼 수 있습니다.

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 열 저장의 점 조회 | 튜플 재조립 비용. "열 스토어는 점 조회에서 행 스토어만큼 빠를 수 없다"(SingleStore 발표) |
| 갱신 | 열마다 다른 페이지를 고쳐야 함. 그래서 OLAP는 대부분 추가 위주·불변 파일 |
| 사전 갱신 | 코드 사이에 빈칸이 없으면 새 값 삽입 시 재인코딩 |
| 손실 압축 | DBMS가 알아서 하지 않음. 사람이 집계 테이블(1초 온도 → 10분 평균)을 만들도록 지시 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| Parquet로 바꿨는데 압축률이 낮음 | 정렬이 안 돼서 RLE가 안 먹음 | 저카디널리티 열로 정렬 후 쓰기 |
| 열 DB에 한 건씩 INSERT하니 느림 | 열마다 파일·압축 블록을 건드림 | 배치로 모아서 적재 |
| 사전 인코딩인데 메모리가 큼 | 고유값이 너무 많음(UUID) | 사전 대신 일반 압축, 또는 열 분리 |

## 8. 확인 문제

1. 1000행에서 `city`가 2종류일 때 RLE가 정렬 여부에 따라 얼마나 달라졌나요?

<details><summary>답</summary>
정렬하면 run 2개, 정렬하지 않으면 run 286개였습니다. RLE는 같은 값이 연속되어야 효과가 있습니다.
</details>

2. 순서를 보존하는 사전 인코딩이 `WHERE name LIKE 'And%'`를 빠르게 하는 원리는?

<details><summary>답</summary>
사전이 정렬되어 있으면 'And'로 시작하는 값들의 코드가 연속 구간(예: 10~20)이 되므로, 문자열 비교 대신 `code BETWEEN 10 AND 20` 정수 비교로 바꿀 수 있습니다.
</details>

3. PAX가 NSM과 DSM의 장점을 어떻게 섞었나요?

<details><summary>답</summary>
행 그룹 단위로 나눠 한 그룹의 튜플이 가까이 있어 재조립이 싸고(NSM의 장점), 그룹 안에서는 열별로 모여 있어 필요한 열만 읽고 압축이 잘 됩니다(DSM의 장점).
</details>
