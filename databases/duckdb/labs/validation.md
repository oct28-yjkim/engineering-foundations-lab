# DuckDB 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · 읽기·쓰기·알고리즘·커넥터

[브라우저에서 실행](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html) · [08강 로컬 재현](../lessons/08-connectors.md) · [검증 코드](connectors.py)

### 브라우저에서 조건 하나씩 바꾸기

Edge에서 DuckDB-Wasm 패키지 `1.33.1-dev136.0`이 로드한 엔진은 `v2.0.1`이었습니다. SQL 결과를 조건별로 대조하고 조회 네 종류는 `EXPLAIN ANALYZE`의 연산자도 확인했습니다. 6개 탭의 12개 조건이 통과했습니다. 파일 탭은 변경 전과 후를 한 번씩 더 실행해 같은 이름으로 다시 내보낼 때도 확인했습니다.

| 실험 | 첫 조건에서 관측 | 두 번째 조건에서 관측 |
| --- | --- | --- |
| [읽기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#read) | 100 이상은 1·3·5번, 470 | 150 이상은 3·5번, 350 |
| [집계](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#group) | 도시명은 `Hash Group By`, 230·40·410 | 고객 번호는 `Perfect Hash Group By`, 320·230·130 |
| [조인](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#join) | gold는 4건 450, `Hash Join` | basic은 2건 230, `Hash Join` |
| [정렬](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#sort) | 전체 6건, `Order By` | 상위 2건 200·150, `Top N` |
| [쓰기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#write) | A에서 170, B에서 커밋 전 120 → 후 170 | A에서 170, B에서 롤백 전 120 → 후 120 |
| [커넥터](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#files) | 변경 전 내보내기. CSV 680, 표 730, Parquet 680 | 변경 후 내보내기. CSV 680, 표 730, Parquet 730 |

브라우저의 가상 파일로는 OS 파일 잠금이나 장애 후 복구를 판정하지 않았습니다. 작은 표에서 관찰한 실행 계획은 버전과 통계에 따라 바뀔 수 있습니다.

### 로컬 재실행

WSL2에서 DuckDB CLI와 Python 패키지 2.0.1, pandas 3.0.5, PyArrow 26.0.1을 사용했습니다. 저장소 루트에서 `python3 scripts/lab_run.py databases/duckdb`로 **74개 블록 실행 성공, 실패 0개, 예상 출력 불일치 0개**를 확인했습니다. 실행 성공은 명령이 각 블록의 성공·예상 실패 조건을 만족했다는 뜻입니다. 아래에서 관측한 수치 중 실행 시간과 임시 공간은 환경에 따라 달라집니다.

| 강의 | 실행 성공 / 자동 실행 제외 | 관측 결과 |
| --- | ---: | --- |
| [00](../lessons/00-overview-first-query.md) | 8 / 2 | 주문 100만 건 집계와 파일 직접 읽기 |
| [01](../lessons/01-storage.md) | 11 / 1 | 날짜 정렬 전 9/9 → 후 4/9. 별도 인덱스 실험은 단건 Index Scan, 50만 행 Sequential Scan 5/9 |
| [02](../lessons/02-execution.md) | 8 / 1 | 실행 계획에서 주문 쪽 9/9, 고객 쪽 1/1 그룹 스캔 확인 |
| [03](../lessons/03-transactions.md) | 7 / 5 | 동시 수정 충돌 재현. 강제 종료 후 1,001행과 값 424242 복구 |
| [04](../lessons/04-external-data.md) | 13 / 2 | Hive 파티션 조건으로 `Scanning Files: 1/4` 확인 |
| [05](../lessons/05-memory.md) | 8 / 1 | 메모리 100MB 실험에서 `total_bytes_spilled` 222.3 MB 관측. 임시 저장을 끈 경우 OOM 재현 |
| [06](../lessons/06-python-operations.md) | 16 / 0 | 등록 해제 후 `saved_goals`만 남음. 다시 열어 4건, 목표액 합계 49,500,000,000 확인 |
| [07](../lessons/07-objects-and-files.md) | 0 / 1 | 별도 실행. 두 세대 5행·3키·5,600, 최신 세대 3행·3키·3,300, 복원 합계 2,300 |
| [08](../lessons/08-connectors.md) | 3 / 1 | 실행 계획 4종과 두 연결 값 대조, 파일 재개방 합계 730, SQLite는 별도 실행 |

자동 실행에서 제외한 14개 중 두 항목은 따로 실행했습니다. `python3 databases/shared/db-practice/run.py du`는 읽기 전용 프로세스 두 개까지 통과했습니다. `INSTALL sqlite` 후 `python3 databases/duckdb/labs/connectors.py sqlite`로 SQLite를 읽기 전용으로 연결했습니다. 연결을 끊은 뒤 로컬 표에서 basic 2건 230, gold 4건 450을 확인했습니다.

나머지 제외 블록은 대화형 CLI 진입, 별도 터미널, 서버 모드와 원격 파일 등입니다. `python3 scripts/lab_run.py databases/duckdb --list`에서 개별 사유를 볼 수 있습니다. PostgreSQL·MySQL 서버와 JDBC·ODBC는 선택 기준을 설명했고 이번 검증에서는 외부 서버나 유료 인프라에 연결하지 않았습니다.

## 2026-12-15 · WSL2 · `run.py du`

- [07. 파일을 하나 더 썼더니 매출이 왜 늘었을까?](../lessons/07-objects-and-files.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
