# 과정별 실습 점검표

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 과정별 확인할 동작 → 증거가 있는 항목과 추가 실습이 필요한 항목

1. **Skydive에 요청** “이 문서에서 ‘과정별 확인할 동작’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 첫 사례의 조건과 결과를 종이에 나눠 적으세요. 다음 사례에서 조건 하나가 달라졌을 때의 결과를 예상하고 본문과 대조하세요.
3. **결과 확인** **증거가 있는 항목과 추가 실습이 필요한 항목**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실행 안내](README.md) · [비교 과제](workbook.md) · [실행 기록](validation.md)

기준 리비전 [a9cd365](https://github.com/oct28-yjkim/engineering-foundations-lab/tree/a9cd365f5c611a85393286d9ab12852cabdb35b1)과 당시 작업 중인 Qdrant 7-6을 함께 검토했습니다. 분산 운영 90건, 객체 51건, 특화 과정 29건, 문서 수정 9건, 연계 주제 17건입니다. 같은 실험이 여러 질문의 근거가 될 수 있습니다.

**신규**는 이전에 학습 단위가 없던 32개 질문입니다. **보강**과 **설계**는 기존 부분 실습이나 설계 과제를 이어서 풀 때 제출할 항목입니다. **기본**은 기존 과정에서 다루는 내용입니다. **경계**는 적용하지 않는 조건입니다. **수정**은 강의 안에서 고친 항목입니다. 아래 표의 과제 전체를 실행한 것으로 해석하지 마세요. 실제 확인한 조건은 [시험 기록](validation.md)에 한정됩니다.

## PostgreSQL

[08강](../../postgresql/lessons/08-objects-and-ownership.md) · [09강](../../postgresql/lessons/09-routing-and-replay.md) · [학습 순서](../../postgresql/learning-path.md)

### PostgreSQL 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 복제 단위·사본 수 | 복제본을 멈췄을 때 WAL 잔류량과 재접속 뒤 재생 위치를 맞춘다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |
| 보강 | 분할 방식·샤드 키 | 월별 RANGE의 경계일·가지치기를 보고 별도 서버 둘로 키를 나눴을 때의 조회 범위와 비교한다. | [PG 심화 7](../../postgresql/advanced/07-production-and-capstone.md) |
| 보강 | 노드별 용량 산정 | 대소 테이블 두 개를 같은 클러스터에 두고 본체·인덱스·보존 WAL을 서버별로 대조한다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |
| 신규 | 인기 키·부하 편중 | 임시 표에서 고객·주문 기준 90/10과 50/50 대조 | [PG 04강](../../postgresql/lessons/04-planner-indexes.md) |
| 보강 | 쓰기 경로 | 쓰기 주소를 고정한 채 승격 전후 실제 서버와 쓰기 허용 여부를 기록한다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |
| 설계 | 읽기 경로 | 주문 직후 조회를 primary 고정·standby 즉시·재생 위치 대기로 나눠 오래된 응답 수를 센다. | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |
| 설계 | 응답·적용·가시성 | 비동기·동기 flush·remote_apply를 구분하고 반환 시점에 대기 서버에서 보이는 ID를 적는다. | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |
| 보강 | 프록시·접속 분산 | 직접 연결·PgBouncer·역할별 주소를 나눠 비교하고 새 연결과 재사용 연결이 어느 서버에 남는지 확인한다. | [PG 07강](../../postgresql/lessons/07-operations.md) |
| 설계 | 증설·이동·재합류 | 쓰기 차단 뒤 재동기화한 대기 서버의 타임라인·승인 ID와 보존 WAL을 확인한다. | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |
| 기본 | 엔진 작업 스케줄링 | 워커 수별 실행 계획과 긴 스냅샷의 영향을 재현한다. 혼합 부하 중 vacuum 지연은 확장 과제다. | [PG 심화 5](../../postgresql/advanced/05-executor-and-maintenance.md) |
| 신규 | 호스트·가용 영역 | 영역 a 상실 후 WAL 보관과 동기 후보 수 계산 | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |
| 보강 | 장애 전환·복구 | 이전 쓰기 노드 차단부터 앱 재접속·새 쓰기·재합류까지 시간으로 재고 동시 쓰기 창을 검사한다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |
| 보강 | 응답 유실·재시도 | 커밋 응답이 사라진 주문은 요청 키로 조회한다. 트랜잭션 재실행 전후 업무 효과가 한 번인지 본다. | [PG 심화 3](../../postgresql/advanced/03-mvcc-ssi-locking.md) |
| 기본 | 백업·복원 | 복원한 주문을 대조한다. 시점 복구는 목표 앞뒤 표식과 새 타임라인까지 별도 판정한다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |
| 보강 | 경로별 부하 측정 | 같은 요청 ID로 풀 대기·SQL 실행·재생 대기와 오류율을 이어서 기록한다. | [PG 07강](../../postgresql/lessons/07-operations.md) |

### PostgreSQL DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 스키마·테이블·PK·FK | 기존 주문 스키마로 파일 위치와 키 관계를 확인한다. 잘못된 참조와 삭제 정책도 대조한다. | [PG 초기 SQL](../../postgresql/sql/00_setup.sql) |
| 기본 | B-tree·커버링·확장 통계 | 선택도와 heap fetch를 비교하고 통계 전후의 추정 오차를 기록한다. | [PG 04강](../../postgresql/lessons/04-planner-indexes.md) |
| 설계 | GIN·GiST·BRIN 등 인덱스 선택 | 배열 포함·범위 겹침·시간 정렬 데이터에 조건별 후보를 만들어 읽은 블록과 갱신 비용을 비교한다. | [PG 04강](../../postgresql/lessons/04-planner-indexes.md) |
| 신규 | 시퀀스·IDENTITY | 취소 뒤 번호 3과 이력 2건 대조 | [PG 초기 SQL](../../postgresql/sql/00_setup.sql) |
| 신규 | 생성 열·도메인·사용자 정의 타입 | 금액 파생과 음수 거부, 허용 상태 타입 정의 | [PG 초기 SQL](../../postgresql/sql/00_setup.sql) |
| 신규 | 일반 뷰·소유자 권한 | 소유자·호출자별 2행과 1행 | [SU 심화 3](../../../platforms/supabase/advanced/03-rls-api.md) |
| 신규 | 구체화 뷰·REFRESH | 고유 인덱스와 동시 갱신, 1400에서 2100 | [PG 04강](../../postgresql/lessons/04-planner-indexes.md) |
| 신규 | 함수·프로시저·트리거 | 결제 프로시저와 행 트리거로 변경 이력 4건 | [SU 04강](../../../platforms/supabase/lessons/04-data-api.md) |
| 보강 | 역할·기본 권한·RLS 정책 | 기존 읽기 역할 실험에 두 사용자와 새 테이블을 추가해 역할·정책·기본 권한의 교집합을 검산한다. | [PG 심화 7](../../postgresql/advanced/07-production-and-capstone.md) |
| 보강 | 확장·테이블스페이스 | 확장 설치 예시를 넘어 독립 복원 시 누락된 확장·저장 경로를 탐지하고 객체를 재확인한다. | [PG 01강](../../postgresql/lessons/01-storage-wal.md) |
| 설계 | 발행·구독·복제 슬롯 | 물리 슬롯 실습과 별도로 논리 구독을 만들고 스키마 변경·시퀀스·소비 중단을 비교한다. | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |
| 신규 | 외부 테이블·FDW | 독립 서버 조건 전달과 연결 실패 시 로컬 100 확인 | [PG 심화 7](../../postgresql/advanced/07-production-and-capstone.md) |

### PostgreSQL 문서 점검

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 수정 | 기본 Compose와 별도 대기 서버 | 기본 구성과 6-2, 09강 구별 | [PG 심화 6](../../postgresql/advanced/06-recovery-and-replication.md) |

### PostgreSQL 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 보강 | 풀 대기와 재생 대기 | 성능 09강은 풀·SQL 지연을 Docker로, 복제본 위치는 모형으로 비교한다. PG 6-2의 실제 대기 서버를 붙여 같은 주문을 확인한다. | [09-database](../../../observability/distributed-performance/lessons/09-database.md) |
| 보강 | 메이저 버전 전환 | 논리 복제를 활용한 전환에서 DDL·시퀀스·확장 버전과 되돌릴 수 있는 시점을 확인한다. | [PG 06강](../../postgresql/lessons/06-backup-replication.md) |

## MySQL

[08강](../../mysql/lessons/08-objects-and-partitions.md) · [09강](../../mysql/lessons/09-routing-and-gtid.md) · [학습 순서](../../mysql/learning-path.md)

### MySQL 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 복제 단위·사본 수 | 두 서버 ID와 채널 상태를 확인하고 GTID 수신·적용을 구분한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 신규 | 분할 방식·샤드 키 | 이력 파티션 재구성과 복제 전 두 서버 분할 비교 | [MY 01강](../../mysql/lessons/01-foundations-storage.md) |
| 보강 | 노드별 용량 산정 | 원본·복제본의 데이터, 보조 인덱스, binlog, relay log를 합산하고 지연 중 상한을 잡는다. | [MY 01강](../../mysql/lessons/01-foundations-storage.md) |
| 신규 | 인기 키·부하 편중 | 서버별 처리량과 p95, 키 합 4950 확인 | [MY 01강](../../mysql/lessons/01-foundations-storage.md) |
| 보강 | 쓰기 경로 | 쓰기 주소로만 주문을 보내고 역할 변경 전후 서버 UUID를 대조한다. 이전 원본 재접속도 검사한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 기본 | 읽기 경로 | 원본·즉시 읽기·GTID 대기를 비교한다. 제한 시간 초과 시 원본 재조회는 앱 경로에 추가한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 기본 | 응답·적용·가시성 | 수신 확인과 조회 가능 시점을 구분하고 비동기 후퇴 전후의 상태를 기록한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 신규 | 프록시·접속 분산 | Router 고정 포트와 순환 포트 대조. 한 트랜잭션의 서버 수 확인 | [MY](../../mysql/labs/README.md) |
| 설계 | 증설·이동·재합류 | 승격 후보의 GTID 차집합과 업무 ID를 비교해 다시 붙여도 되는지 판단한다. | [MY 평가](../../mysql/assessment.md) |
| 보강 | 엔진 작업 스케줄링 | 독립 키와 한 키 집중 쓰기에서 워커 수별 적용 지연·큐·충돌을 대조한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 신규 | 호스트·가용 영역 | 원본과 라우터를 같은 영역에 둔 실패 사례 판독 | [MY](../../mysql/labs/README.md) |
| 설계 | 장애 전환·복구 | 고장 난 원본의 쓰기 차단을 증명하고 승격 전후 미확정 주문을 대조한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |
| 보강 | 응답 유실·재시도 | 같은 주문 키의 재전송과 다른 금액의 충돌을 구분하고 원장이 한 번만 변했는지 본다. | [MY 03강](../../mysql/lessons/03-locking-transactions.md) |
| 기본 | 백업·복원 | 정상 사건은 남고 잘못된 변경은 빠졌는지 ID와 금액으로 검증한다. | [MY 05강](../../mysql/lessons/05-maintenance-recovery.md) |
| 보강 | 경로별 부하 측정 | 풀 대기·서버 대기·복제 지연을 요청별로 나누고 시간 초과까지 집계한다. | [MY 07강](../../mysql/lessons/07-production-research.md) |

### MySQL DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 테이블·제약·클러스터형/보조 인덱스 | 중복·고아 참조·CHECK 실패를 구별하고 보조 인덱스에서 PK를 따라간 비용을 비교한다. | [MY 엔진 코드](../../mysql/labs/engine_lab.py) |
| 기본 | 테이블스페이스·온라인 DDL | 파일의 페이지와 스키마 변경 방식을 연결해 잠금·임시 공간·재작성 여부를 기록한다. | [MY 01강](../../mysql/lessons/01-foundations-storage.md) |
| 기본 | 뷰·역할·실행 권한 | 기반 테이블 권한 없이 뷰만 읽는 실습이 있다. 호출자 권한 모드로 바꾼 결과를 추가로 비교한다. | [MY 07강](../../mysql/lessons/07-production-research.md) |
| 신규 | AUTO_INCREMENT·생성 열 | 자동 번호 1과 3, 파생 금액 합 2800 | [MY 01강](../../mysql/lessons/01-foundations-storage.md) |
| 신규 | 저장 함수·프로시저 | 저장 함수와 프로시저로 두 건 기록 | [MY 05강](../../mysql/lessons/05-maintenance-recovery.md) |
| 신규 | 트리거·예약 이벤트 | 트리거의 이력과 예약 이벤트 결과 한 건 검산 | [MY 05강](../../mysql/lessons/05-maintenance-recovery.md) |
| 신규 | 파티션 테이블·관리 DDL | 경계 10의 저장 위치를 재구성 전후 대조 | [MY 엔진 코드](../../mysql/labs/engine_lab.py) |
| 기본 | binlog·relay log·GTID | 한 주문의 트랜잭션을 파일부터 적용 집합까지 연결한다. | [MY 06강](../../mysql/lessons/06-binlog-replication.md) |

### MySQL 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 설계 | TLS와 인증서 교체 | 별도 계정·인증서 검증 과제에 기존 풀과 재연결의 차이, 교체 전후 실패 건수를 붙인다. | [MY 평가](../../mysql/assessment.md) |
| 보강 | 다중 리전 복구 | 별도 환경 과제다. 마지막 승인 주문과 복제 지연으로 손실 가능 범위를 산정하고 원래 리전 복귀 순서를 작성한다. | [MY learning-path](../../mysql/learning-path.md) |

## ClickHouse

[08강](../../clickhouse/lessons/08-cluster-operations.md) · [학습 순서](../../clickhouse/learning-path.md)

### ClickHouse 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 설계 | 복제 단위·사본 수 | 논리 샤드별 사본 두 개와 Keeper 상태를 검산할 수 있는 격리 클러스터를 만든다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 설계 | 분할 방식·샤드 키 | 같은 월의 행들이 각 샤드에 어떻게 나뉘는지 확인하고 PARTITION BY와 분산 키를 비교한다. | [CH 02강](../../clickhouse/lessons/02-mergetree-parts-index.md) |
| 보강 | 노드별 용량 산정 | 샤드별 활성 part·merge 임시 공간·전송 큐 바이트를 합산하고 가장 큰 노드부터 점검한다. | [CH 02강](../../clickhouse/lessons/02-mergetree-parts-index.md) |
| 설계 | 인기 키·부하 편중 | 고객 키와 임의 키로 같은 이벤트를 적재해 샤드별 바이트·병합 부채·최신 버전 차이를 낸다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 설계 | 쓰기 경로 | Distributed 전송 큐와 복제 큐를 나눠 추적한다. internal_replication 설정과 실제 도착 ID를 대조한다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 설계 | 읽기 경로 | 조정 노드 한 곳과 여러 곳을 비교한다. 샤드 누락 시에도 부분 합계를 정상으로 오인하지 않는지 본다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 설계 | 응답·적용·가시성 | 전송 동기 여부와 insert_quorum을 한 번에 하나씩 바꿔 성공·실패·미확정과 실제 도착을 맞춘다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 신규 | 프록시·접속 분산 | 접수 3회씩 4대와 실제 저장 9000/1000을 비교 | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 신규 | 증설·이동·재합류 | 독립 3샤드 표로 복사 후 EXCEPT와 원래 주소 재조회 | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 기본 | 엔진 작업 스케줄링 | 기본 비교를 보존하고 적재와 대시보드 쿼리를 함께 실행해 지연과 backlog를 확인한다. | [CH 03강](../../clickhouse/lessons/03-query-execution.md) |
| 설계 | 호스트·가용 영역 | 영역 하나를 잃었을 때 Keeper 투표와 각 샤드의 읽기·쓰기 조건을 각각 판정한다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 설계 | 장애 전환·복구 | 복제본 중단, Keeper 일부·과반 상실, 전송 단절을 따로 재현하고 복귀 뒤 원장을 맞춘다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 보강 | 응답 유실·재시도 | 분산 큐 적체 중 응답 유실을 추가하고 동일 배치 재전송 뒤 원본 ID·MV 집계까지 대조한다. | [CH 04강](../../clickhouse/lessons/04-insert-merge-mutation.md) |
| 기본 | 백업·복원 | 단일 노드 복구는 유지한다. 독립 볼륨의 전체 스키마·권한·MV 신규 반영까지 별도 확인한다. | [CH 07강](../../clickhouse/lessons/07-operations.md) |
| 설계 | 경로별 부하 측정 | 초기 쿼리 ID로 원격 쿼리·큐·merge를 연결하고 같은 부하의 p95와 오류율을 낸다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |

### ClickHouse DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | MergeTree·part·partition·skip index | 기본 키 중복과 part 병합, 조건별 읽은 범위를 구분한다. | [CH 02강](../../clickhouse/lessons/02-mergetree-parts-index.md) |
| 기본 | 집계 상태·증분/갱신형 MV·projection | 늦은 입력과 삭제 뒤 원본·집계 값을 맞추고 projection 선택 여부를 확인한다. | [CH 05강](../../clickhouse/lessons/05-engines-and-mv.md) |
| 기본 | Dictionary·버전 테이블 | 차원 조회와 최신 버전 선택을 구분한다. 원본 변경 뒤 사전 갱신 지연을 덧붙인다. | [CH 06강](../../clickhouse/lessons/06-joins-and-aggregation.md) |
| 설계 | Distributed·ReplicatedMergeTree·Keeper | 로컬과 분산 테이블을 각각 만들고 조정 메타데이터·데이터 part·전송 큐의 위치를 대조한다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 신규 | ON CLUSTER DDL과 분산 DDL 큐 | 중단된 서버 복귀 전후 DDL 큐 완료 3대와 4대 | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |
| 보강 | 사용자·역할·quota·설정 프로필 | 분석과 적재 계정의 읽기·쓰기 및 자원 상한을 분리하고 제한 초과 범위를 확인한다. | [CH 심화 7](../../clickhouse/advanced/07-distributed-and-recovery.md) |

### ClickHouse 문서 점검

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 수정 | 로컬 백업과 독립 복원 범위 | 로컬 File 복원과 독립 사본 분리 | [CH 07강](../../clickhouse/lessons/07-operations.md) |

### ClickHouse 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 설계 | PostgreSQL → Kafka → ClickHouse | 캡스톤에 명세가 있다. 스냅샷·변경 스트림 경계, 재처리·삭제·스키마 변경 후 원본과 MV의 키별 합계를 비교한다. | [data-pipeline-pg-k](../../../capstones/data-pipeline-pg-kafka-ch.md) |

## OpenSearch

[08강](../../../search/opensearch/lessons/08-routing-and-ingest.md) · [학습 순서](../../../search/opensearch/learning-path.md)

### OpenSearch 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 복제 단위·사본 수 | 주 샤드 수 × (1+복제본 수)와 실제 할당·미할당 수가 맞는지 검산한다. | [OS 확장](../../../search/opensearch/labs/scaling-incidents.md) |
| 기본 | 분할 방식·샤드 키 | 같은 문서의 쓰기·수정·조회에 같은 키를 사용하고 분할 전후 ID 집합과 대상 샤드를 대조한다. | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 보강 | 노드별 용량 산정 | 크기가 다른 두 인덱스를 넣어 노드별 저장량을 예측하고 복구 중 임시 공간을 포함한다. | [OS 05강](../../../search/opensearch/lessons/05-operations-snapshot.md) |
| 기본 | 인기 키·부하 편중 | 노드를 늘려도 특정 키 집중이 남는지 확인한다. 요청률과 저장 바이트의 차이를 덧붙인다. | [OS 확장](../../../search/opensearch/labs/scaling-incidents.md) |
| 보강 | 쓰기 경로 | 접수 노드와 primary가 다른 쓰기의 경로를 추적하고 문서·세그먼트 복제별 전파 단위를 비교한다. | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 기본 | 읽기 경로 | 요청 범위별 샤드 수와 집계 오차를 확인한다. 사본 선택 정책별 노드 부하 비교는 추가한다. | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 보강 | 응답·적용·가시성 | 활성 사본 조건, ACK, refresh, 복제본 검색 가능 시점을 별도 시간선에 둔다. | [OS 02강](../../../search/opensearch/lessons/02-write-refresh-durability.md) |
| 신규 | 프록시·접속 분산 | 세 경로 각각 40건 Bulk, 두 조건 검색 40회 | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 기본 | 증설·이동·재합류 | 재배치와 기본 샤드 수 변경을 구분한다. 축소 전후 배수와 ID 검증을 추가한다. | [OS 확장](../../../search/opensearch/labs/scaling-incidents.md) |
| 보강 | 엔진 작업 스케줄링 | 동시 검색량을 고정하고 Bulk 병렬도를 바꿔 대기열·거부·병합 시간·p99를 함께 기록한다. | [OS 05강](../../../search/opensearch/lessons/05-operations-snapshot.md) |
| 설계 | 호스트·가용 영역 | 영역 인식과 강제 인식의 차이를 미할당 사유로 설명한다. 같은 호스트의 레이블 모의는 따로 표시한다. | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 기본 | 장애 전환·복구 | 한 대 복귀 후 문서와 사본을 확인한다. 관리자 과반 상실 실험은 별도 과제다. | [OS 확장](../../../search/opensearch/labs/scaling-incidents.md) |
| 보강 | 응답 유실·재시도 | 응답이 유실된 배치와 항목 오류를 나누고 선택 재시도 뒤 삭제가 되살아나는지 확인한다. | [OS 02강](../../../search/opensearch/lessons/02-write-refresh-durability.md) |
| 기본 | 백업·복원 | 새 인덱스의 문서·쿼리 정답을 검산한다. 쓰기 중 별칭 교체는 별도 검증한다. | [OS 05강](../../../search/opensearch/lessons/05-operations-snapshot.md) |
| 보강 | 경로별 부하 측정 | 접수 요청을 샤드 검색 수·거부율과 연결한다. 단일 지연 평균으로 분산 여부를 판단하지 않는다. | [OS 벤치마크](../../../search/opensearch/labs/benchmark.md) |

### OpenSearch DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 매핑·분석기·문서 버전 | 분석 결과·동적 필드·충돌 응답을 따로 확인한다. | [OS 01강](../../../search/opensearch/lessons/01-analysis-mapping.md) |
| 기본 | 벡터 필드·검색 파이프라인 | 정확 검색을 기준으로 후보와 혼합 점수 처리 결과를 비교한다. | [OS 06강](../../../search/opensearch/lessons/06-vector-hybrid.md) |
| 보강 | 인덱스 템플릿·데이터 스트림·ISM | 템플릿을 적용하고 새 쓰기 인덱스로 rollover한 뒤 기존 문서 조회와 보존 상태를 검산한다. | [OS 05강](../../../search/opensearch/lessons/05-operations-snapshot.md) |
| 설계 | alias·reindex·저장소 | 실시간 쓰기를 유지하면서 인덱스를 다시 만든다. 변경분과 삭제를 따라잡고 별칭 전환·원복의 ID 차이를 검사한다. | [OS 심화 5](../../../search/opensearch/advanced/05-operations-security.md) |
| 신규 | ingest 파이프라인 | 변환 오류 1건의 격리 및 정상 12건 검산 | [OS 06강](../../../search/opensearch/lessons/06-vector-hybrid.md) |
| 설계 | 역할·문서/필드 권한 | 보안 기능이 켜진 별도 환경에서 사용자별 보이는 필드와 허용 작업을 표로 대조한다. | [OS 심화 5](../../../search/opensearch/advanced/05-operations-security.md) |

### OpenSearch 문서 점검

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 수정 | 확장 노드 os-d 역할 | data와 ingest 역할 수정 | [OS 04강](../../../search/opensearch/lessons/04-shards-replicas.md) |
| 수정 | OS07·08에서 확장 실습 찾기 | 심화에 3→4노드 실습 연결 | [OS 심화 4](../../../search/opensearch/advanced/04-distributed-search.md) |

### OpenSearch 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 설계 | 관리자 과반과 장시간 분할 | 한 노드 중단 실습에서 나아가 메타데이터 변경과 기존 인덱스의 요청을 구분하고 복귀 뒤 term과 승인 ID를 본다. | [search-quality-rec](../../../capstones/search-quality-recovery.md) |

## Qdrant

[08강](../../../search/qdrant/lessons/08-placement-and-transfer.md) · [학습 순서](../../../search/qdrant/learning-path.md)

### Qdrant 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 복제 단위·사본 수 | 피어별 local_shards만 합산해 같은 샤드가 서로 다른 피어에 있는지 확인한다. | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 보강 | 분할 방식·샤드 키 | ID와 tenant 키를 바꾸고 실제 조회 대상·기록 위치를 비교한다. 같은 키를 복수 샤드에 배정한 조건도 둔다. | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 보강 | 노드별 용량 산정 | 1 TB·100 GB를 축소 재현해 샤드별 실측 바이트, 가장 찬 노드, 복구 시 필요한 공간을 비교한다. | [QD 운영](../../../search/qdrant/operations.md) |
| 설계 | 인기 키·부하 편중 | 큰 tenant 하나에 읽기와 쓰기를 번갈아 집중해 키별 QPS와 피어별 CPU·디스크를 분리한다. | [QD 기능표](../../../search/qdrant/feature-map.md) |
| 보강 | 쓰기 경로 | 여러 샤드에 걸친 배치와 ordering별 조정 경로를 추적한다. 일부 성공 뒤 동일 ID를 대조한다. | [QD 프록시](../../../search/qdrant/labs/proxy.md) |
| 보강 | 읽기 경로 | 전체 검색·한 키 검색에서 로컬과 원격으로 간 샤드 수 및 최종 top-k를 확인한다. | [QD 프록시](../../../search/qdrant/labs/proxy.md) |
| 기본 | 응답·적용·가시성 | 노드 중단 중 ACK와 오류를 기록하고 재시도 전후 같은 ID와 값을 검산한다. | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 기본 | 프록시·접속 분산 | 순차 REST와 경로 거부·복구 결과를 보존한다. 연결 재사용과 장기 gRPC 편중을 별도 측정한다. | [QD 프록시](../../../search/qdrant/labs/proxy.md) |
| 설계 | 증설·이동·재합류 | 4번째 피어를 추가해 move 전후 사본 수 유지와 replicate 후 증가를 확인한다. 전송 중 변경도 대조한다. | [QD 과정표](../../../search/qdrant/curriculum.md) |
| 설계 | 엔진 작업 스케줄링 | 동일 적재량에서 최적화 병렬도를 달리하고 인덱스 미반영 수·세그먼트 수·검색 p99를 잰다. | [QD 과정표](../../../search/qdrant/curriculum.md) |
| 보강 | 호스트·가용 영역 | 파드가 배치된 호스트·영역과 실제 샤드 사본 위치를 합쳐 한 영역 상실 시 WCF별 가용 여부를 검산한다. | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 기본 | 장애 전환·복구 | 사본 복구와 ID를 대조한다. 접수 경로 장애와 데이터 노드 장애를 구분한다. | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 보강 | 응답 유실·재시도 | 쓰기 도중 응답만 잃은 경우를 추가해 부분 적용·새 버전 보호·재조회 결과를 구분한다. | [QD 03강](../../../search/qdrant/lessons/03-write-path-storage.md) |
| 기본 | 백업·복원 | 복원 ID·벡터와 페이로드를 비교한다. 별칭과 여러 피어의 복구 시점은 따로 확인한다. | [QD 06강](../../../search/qdrant/lessons/06-operations-features.md) |
| 보강 | 경로별 부하 측정 | 같은 부하에서 접수량·내부 통신·CPU·p95/p99·오류율·recall을 동시에 측정한다. | [QD 검증](../../../search/qdrant/labs/validation.md) |

### Qdrant DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 컬렉션·포인트·named vector·multivector | 같은 ID의 벡터 이름과 차원·점수 계약을 검증한다. | [QD 00강](../../../search/qdrant/lessons/00-overview-first-search.md) |
| 기본 | 페이로드·인덱스·HNSW | 중첩 조건의 정답·필터 비용·근사 검색 recall을 구분한다. | [QD 02강](../../../search/qdrant/lessons/02-payload-filter.md) |
| 기본 | sparse 벡터·후보·재순위 | 어느 목록에도 없는 후보가 최종 결과에서 빠지는 반례를 유지한다. | [QD 05강](../../../search/qdrant/lessons/05-query-api.md) |
| 기본 | 별칭·스냅샷·인증 키 | 복원 데이터와 별칭·권한 재설정을 각각 확인한다. | [QD 06강](../../../search/qdrant/lessons/06-operations-features.md) |
| 설계 | 사용자 지정 샤드 키·전송 객체 | 키 생성과 이동·복제 전송 상태를 관찰하고 원복 뒤 활성 사본과 ID를 대조한다. | [QD 기능표](../../../search/qdrant/feature-map.md) |

### Qdrant 문서 점검

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 수정 | 잘못 연결된 LAB 번호 | 읽기 조건과 실패 사례를 7-3으로 연결 | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 수정 | WCF 변경과 Dead 상태 | 일부 사본이 쓰기를 놓친 조건 표시 | [QD 07강](../../../search/qdrant/lessons/07-distributed.md) |
| 수정 | QD04와 LAB 3-5의 산출물 차이 | 08강에서 적재 중 상태를 수집 | [QD 과정표](../../../search/qdrant/curriculum.md) |
| 수정 | 7-6의 배포·실행 구분 | 별도 실행기와 구성 포함. 프록시 복구 검산 | [QD 과정표](../../../search/qdrant/curriculum.md) |

### Qdrant 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 보강 | 앱 LB와 DB 라우팅 | 분산 성능 08강과 Envoy 과정의 가중치·접수 로그를 7-6에 연결한다. 요청 수와 연결 수를 분리한다. | [08-balancing](../../../observability/distributed-performance/lessons/08-balancing.md) |
| 보강 | 파드 배치와 샤드 배치 | 기존 노드 업그레이드 강의의 분산 제약을 가져와 호스트·영역 라벨과 사본 위치를 교차 검증한다. | [10-node-upgrade](../../../managed-cloud/gcp-reliability/lessons/10-node-upgrade.md) |
| 보강 | 과부하 제어와 재시도 폭증 | 제한 시간·대기열·동시 실행 상한을 바꾸고 거부율·재시도 배수·정상 회복 시간을 동시에 기록한다. | [12-backpressure](../../../observability/distributed-performance/lessons/12-backpressure.md) |

## Supabase

[09강](../../../platforms/supabase/lessons/09-routing-and-visibility.md) · [학습 순서](../../../platforms/supabase/learning-path.md)

### Supabase 분산 운영

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 신규 | 복제 단위·사본 수 | 로컬 물리 복제와 별도 API로 전달 지연 재현 | [SU 스택](../../../platforms/supabase/labs/compose.yaml) |
| 경계 | 분할 방식·샤드 키 | 행 접근 정책으로 물리 샤딩을 검증할 수 없다. 분산 저장은 별도 과정에서 다룬다. | [SU 03강](../../../platforms/supabase/lessons/03-rls.md) |
| 보강 | 노드별 용량 산정 | 테이블·복제 로그·실제 객체 바이트를 따로 산정하고 복구 공간을 계산한다. | [SU 06강](../../../platforms/supabase/lessons/06-storage.md) |
| 보강 | 인기 키·부하 편중 | 특정 tenant에 구독을 집중해 RLS 평가 비용·전달 지연과 DB 연결 점유를 비교한다. | [SU 과정표](../../../platforms/supabase/curriculum.md) |
| 보강 | 쓰기 경로 | 호스팅에서 변경 API와 함수 호출이 어느 DB로 갔는지 확인하고 응답 ID와 매칭한다. | [SU 00강](../../../platforms/supabase/lessons/00-overview-first-request.md) |
| 신규 | 읽기 경로 | 원본과 대기의 GET 결과를 역할별 비교 | [SU 04강](../../../platforms/supabase/lessons/04-data-api.md) |
| 보강 | 응답·적용·가시성 | 커밋·API 재조회·이벤트 수신·복제본 가시성의 시간선을 한 ID로 대조한다. | [SU 05강](../../../platforms/supabase/lessons/05-realtime.md) |
| 보강 | 프록시·접속 분산 | 직접·세션 풀·트랜잭션 풀을 비교하고 연결 재사용·세션 상태와 요청 경로를 확인한다. | [SU 00강](../../../platforms/supabase/lessons/00-overview-first-request.md) |
| 경계 | 증설·이동·재합류 | 샤드 이동은 제외한다. 복제본 추가·삭제 시 클라이언트 주소 변경을 선택 실습으로 둔다. | [SU 스택](../../../platforms/supabase/labs/compose.yaml) |
| 보강 | 엔진 작업 스케줄링 | API·Realtime·작업자의 연결 상한을 바꾸고 풀 대기와 DB 잠금 대기를 구분한다. | [SU 08강](../../../platforms/supabase/lessons/08-operations.md) |
| 신규 | 호스트·가용 영역 | API·DB·파일 세 영역의 중단 영향 계산 | [SU 로컬](../../../platforms/supabase/labs/local-lab.md) |
| 보강 | 장애 전환·복구 | DB 연결 단절 뒤 풀 재연결·RLS 재검사·이벤트 누락 보정을 하나의 사용자 요청으로 확인한다. | [SU 05강](../../../platforms/supabase/lessons/05-realtime.md) |
| 설계 | 응답 유실·재시도 | 같은 사용자와 요청 키로 동시에 재시도해 DB 변경 1회와 타 사용자 접근 거부를 확인한다. | [SU 심화 5](../../../platforms/supabase/advanced/05-storage-functions.md) |
| 기본 | 백업·복원 | 두 사용자로 데이터·정책·파일 해시를 재검산한다. 호스팅 PITR은 별도 과제다. | [SU 08강](../../../platforms/supabase/lessons/08-operations.md) |
| 보강 | 경로별 부하 측정 | 게이트웨이·풀·SQL·이벤트 전달 시간을 같은 ID로 묶고 지연이 생긴 지점을 찾는다. | [SU 08강](../../../platforms/supabase/lessons/08-operations.md) |

### Supabase DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 역할·스키마·RLS·열 권한 | 동일 쿼리를 두 사용자로 실행해 빈 결과·거절·허용을 구분한다. | [SU 01강](../../../platforms/supabase/lessons/01-postgres-roles.md) |
| 기본 | 호출자 권한 뷰·함수·RPC | 뷰와 함수의 실행 문맥을 바꿔 결과 행과 롤백 범위를 확인한다. | [SU 심화 3](../../../platforms/supabase/advanced/03-rls-api.md) |
| 기본 | publication·replica identity·슬롯 | 발행 대상과 변경 전 값·슬롯 지연을 대조한다. | [SU 05강](../../../platforms/supabase/lessons/05-realtime.md) |
| 기본 | 버킷·객체 메타데이터·파일 | 행과 실제 파일의 수명 및 복구 시점 차이를 확인한다. | [SU 06강](../../../platforms/supabase/lessons/06-storage.md) |
| 보강 | 마이그레이션·객체 의존성 | 새 DB와 기존 DB의 변경 결과를 비교한다. 뷰·정책·함수·인덱스가 모두 같은지 확인한다. | [SU 08강](../../../platforms/supabase/lessons/08-operations.md) |

### Supabase 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 설계 | 복구 후 API와 파일 정합성 | DB 백업 시점과 파일 시점을 어긋나게 한 뒤 각 사용자의 접근 결과와 파일 해시를 대조한다. | [SU 과정표](../../../platforms/supabase/curriculum.md) |

## DuckDB

[07강](../../duckdb/lessons/07-objects-and-files.md) · [학습 순서](../../duckdb/learning-path.md)

### DuckDB DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 연결된 DB·외부 파일·파티션 | 메모리와 파일 DB를 붙이고 Parquet 경로의 가지치기와 이동 후 의존성을 확인한다. | [DU 00강](../../duckdb/lessons/00-overview-first-query.md) |
| 보강 | 뷰·저장된 쿼리 | 기반 파일 이름이 바뀌었을 때 실패 원인과 복구를 직접 확인한다. | [DU 벤치 코드](../../duckdb/labs/bench/bench.py) |
| 신규 | 매크로·시퀀스 | 복원 뒤 계산 결과 27과 다음 번호 43 | [DU 00강](../../duckdb/lessons/00-overview-first-query.md) |
| 보강 | ART 인덱스와 zonemap | 점 조회와 범위 스캔을 분리해 인덱스 유무·정렬 순서별 메모리와 적재 비용을 잰다. | [DU 01강](../../duckdb/lessons/01-storage.md) |
| 보강 | 확장·SECRET | 선택 원격 읽기에서 자격 증명 범위와 세션 수명, 파일 접근 실패 시 동작을 확인한다. | [DU 04강](../../duckdb/lessons/04-external-data.md) |

### DuckDB 특화 과정

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 파일 잠금과 MVCC | 두 프로세스 잠금과 한 프로세스 안의 쓰기 충돌을 구분한다. 읽기 전용과 갱신 시 허용 조합을 기록한다. | [DU 03강](../../duckdb/lessons/03-transactions.md) |
| 보강 | Quack과 다중 클라이언트 | 선택 절차는 있고 자동 실행에서는 제외한다. 두 클라이언트의 충돌과 서버 재시작 뒤 재연결을 확인한다. | [DU 03강](../../duckdb/lessons/03-transactions.md) |
| 기본 | 폴더 분할과 행 그룹 | Hive 경로 가지치기와 정렬로 건너뛴 행 그룹을 구분한다. 작은 파일을 늘린 비용도 비교한다. | [DU 04강](../../duckdb/lessons/04-external-data.md) |
| 기본 | 스레드와 spill | 메모리 한도·동시 쿼리 수별 임시 파일과 벽시계 시간을 비교한다. | [DU 02강](../../duckdb/lessons/02-execution.md) |
| 기본 | WAL 재생과 논리 복원 | 복구 후 행 수 외에 키·금액·뷰와 외부 파일 의존성도 점검한다. | [DU 03강](../../duckdb/lessons/03-transactions.md) |
| 신규 | 파일 세대 교체 중 읽기 | 부분 파일 2행, 완료 3행, 혼합 5행 대조 | [DU 04강](../../duckdb/lessons/04-external-data.md) |
| 경계 | 내장 엔진의 RF·샤드 승격 | 파일 소유 프로세스와 서비스 계층의 책임을 나눈다. 기본 과정에 3노드 복제를 요구하지 않는다. | [DU 03강](../../duckdb/lessons/03-transactions.md) |

## Neo4j

[06강](../../neo4j/lessons/06-routing-and-indexes.md) · [학습 순서](../../neo4j/learning-path.md)

### Neo4j DB 객체

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 노드·레이블·관계·속성 | 관계 방향과 MERGE의 패턴 범위를 바꿔 중복이 생기는 조건을 확인한다. | [NE 00강](../../neo4j/lessons/00-overview-first-graph.md) |
| 기본 | 유일 제약·range/text 인덱스 | 시작점과 db hits를 비교하고 Community 제약을 분리한다. | [NE 03강](../../neo4j/lessons/03-indexes-plans.md) |
| 신규 | 전문 검색·벡터 인덱스 | 전문 검색 후보 두 건과 벡터·매장 조건 한 건 | [NE 03강](../../neo4j/lessons/03-indexes-plans.md) |
| 보강 | 프로시저·플러그인 의존성 | 선택 GDS 절차를 유지하고 dump 복원 뒤 필요한 확장과 저장 데이터가 각각 준비됐는지 확인한다. | [NE 04강](../../neo4j/lessons/04-paths.md) |

### Neo4j 특화 과정

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 슈퍼노드와 편중 | 특정 노드의 차수와 탐색 비용을 비교한다. 저장 장비와 그래프 정점을 구분한다. | [NE 02강](../../neo4j/lessons/02-storage.md) |
| 기본 | 트랜잭션 경합과 메모리 | 잠금 대기·교착과 쿼리 메모리 한도를 구별하고 종료 뒤 정합성을 본다. | [NE 05강](../../neo4j/lessons/05-operations.md) |
| 보강 | 드라이버 재시도 | 일시적 오류의 재시도 원칙과 MERGE 반례가 있다. 재실행해도 관계와 외부 효과가 중복되지 않는지 시험한다. | [NE 05강](../../neo4j/lessons/05-operations.md) |
| 기본 | 오프라인 dump·load | 복구한 노드 수·관계 수·유일 제약과 대표 경로를 대조한다. | [NE 05강](../../neo4j/lessons/05-operations.md) |
| 신규 | 읽기·쓰기 세션과 북마크 | 작성 세션의 북마크를 다음 읽기로 전달 | [NE 00강](../../neo4j/lessons/00-overview-first-graph.md) |
| 경계 | 클러스터와 온라인 백업 | Community 실습은 단일 서버다. 지원 환경에서만 데이터베이스별 primary·secondary 배치, 리더 전환, 라우팅 갱신을 실습한다. | [NE 00강](../../neo4j/lessons/00-overview-first-graph.md) |

## DB 내부 구조

[16강](../../db-internals/lessons/16-placement-and-failure.md) · [학습 순서](../../db-internals/learning-path.md)

### DB 내부 구조 특화 과정

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 일관 해싱과 키 이동 모형 | 키 이동 비율을 유지하고 가상 노드 수를 바꾼 부하 차이를 설명한다. | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 기본 | 2PC와 과반 모형 | 참여자의 준비 상태와 복제 합의의 투표 조건을 구분한다. 실제 합의 프로토콜 구현은 포함하지 않는다. | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 기본 | 분산 조인 모형 | 행 수와 평균 크기로 broadcast·shuffle 이동량을 계산하고 실측과 구분한다. | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 신규 | 사본 배치와 장애 영역 | 6개 조각의 GB·요청량·영역 상실 계산 | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 신규 | 읽기·쓰기 요청 경로 모형 | 접수 위치별 메시지 4/2, 이전 값 1개 구별 | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 보강 | 분산 복구 | 로컬 로그 복구와 2PC를 연결한다. 준비 후 조정자가 중단되면 어떤 로그를 읽어 결정을 복원하는지 재연한다. | [DI 14강](../../db-internals/lessons/14-logging-recovery.md) |

### DB 내부 구조 문서 점검

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 수정 | CAP를 제품군으로 단정한 표 | 분할 시 읽기·쓰기 조건으로 표 수정 | [DI 15강](../../db-internals/lessons/15-distributed.md) |

## OLAP 내부 구조

[14강](../../olap-internals/lessons/14-operators-and-skew.md) · [학습 순서](../../olap-internals/learning-path.md)

### OLAP 내부 구조 특화 과정

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 기본 | 실행 스케줄링 | 정적 할당과 morsel pull 모형을 비교하고 실제 엔진의 스레드 수 실험과 구별한다. | [OL 06강](../../olap-internals/lessons/06-scheduling.md) |
| 기본 | 셔플과 증설 모형 | 조인 전략별 전송과 노드 추가 시 캐시 변화를 계산한다. 데이터 사본 이동으로 집계하지 않는다. | [OL 12강](../../olap-internals/lessons/12-cloud-warehouses.md) |
| 기본 | 조인과 직렬화 비용 | 동일 결과의 전송 형식별 바이트와 조인 알고리즘별 자원 사용량을 확인한다. | [OL 09강](../../olap-internals/lessons/09-udf-networking.md) |
| 신규 | 실제 분산 조인 편중 | 실제 분산 조인 실행 로그의 시간·메모리·전송량 비교 | [OL 12강](../../olap-internals/lessons/12-cloud-warehouses.md) |
| 신규 | 쿼리 간 자원 배정과 워커 상실 | ETL 대기 15/16과 3/4, 워커 결과 재전송 모형 | [OL 06강](../../olap-internals/lessons/06-scheduling.md) |
| 경계 | 서비스의 쓰기 프록시와 승격 | 원리 과정의 평가에서는 제외하고 제품별 운영 실습으로 연결한다. | [OL 12강](../../olap-internals/lessons/12-cloud-warehouses.md) |

## 관리형 DB

[관리형 서비스 기록 판독](managed.md)

### 관리형 DB 특화 과정

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 보강 | 공통 04 · HA와 읽기 복제본 | 용어와 세 공급자의 전환 명령이 있다. 연결 유지 중 단절·재접속·읽기 지연·최초 정상 주문을 공통 표로 받는다. | [관리형 공통](../../../managed-cloud/shared/lessons/04-database.md) |
| 보강 | AWS RDS · Multi-AZ | 기본은 단일 AZ 복구다. 두 Multi-AZ 구성과 읽기 복제본의 역할 차이를 실제 접속 대상과 재연결 시간으로 비교한다. | [RDS](../../../managed-cloud/aws/lessons/04-rds.md) |
| 보강 | GCP Cloud SQL · REGIONAL | Auth Proxy 연결과 읽기 분산의 역할을 구분하고 선택 전환 전후 기존 연결·새 연결·마지막 ID를 확인한다. | [Cloud SQL](../../../managed-cloud/gcp/lessons/04-cloud-sql.md) |
| 보강 | Azure PostgreSQL · HA | 선택 전환을 지원하는 환경에서 영역 구성과 기존 세션의 동작을 비교한다. 단순 재시작 시간과 구분한다. | [Azure](../../../managed-cloud/azure/lessons/04-postgresql.md) |

### 관리형 DB 연계·확장

| 구분 | 확인할 내용 | 실습 결과 또는 제출할 과제 | 함께 볼 자료 |
|---|---|---|---|
| 보강 | Redis·Valkey | 캐시 키와 TTL은 LiteLLM에 있다. 별도 과정 후보로 슬롯 편중, 복제본 승격, 영속화와 복구, 클라이언트 재연결을 묶는다. | [04-data](../../../managed-cloud/shared/service-map/04-data.md) |
| 보강 | DynamoDB | 서비스 비교와 재고 조건부 쓰기는 이미 있다. 편중된 파티션 키, 보조 인덱스의 읽기 가시성, 재시도·비용을 한 원장으로 확인한다. | [04-data](../../../managed-cloud/shared/service-map/04-data.md) |
| 보강 | 문서 DB·MongoDB | 호환 서비스 비교에서 독립 엔진으로 확장하려면 복제 세트·샤드 키·라우터·읽기 및 쓰기 보장을 한 실습으로 묶는다. | [04-data](../../../managed-cloud/shared/service-map/04-data.md) |
| 보강 | Cassandra 계열 | 일관 해싱 소개를 이어 받아 복제 위치·읽기 및 쓰기 일관성 수준·복구 전후 값 차이를 비교한다. | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 보강 | Aurora와 RDS Proxy | 서비스 비교표에 있다. 읽기와 쓰기 주소·풀 재사용·역할 전환 뒤 세션 동작을 비교한다. | [04-data](../../../managed-cloud/shared/service-map/04-data.md) |
| 보강 | 분산 SQL | Spanner 등 사례를 다룬다. 독립 과정에서는 단일 범위와 범위 간 트랜잭션의 합의·지연·재시도를 비교한다. | [DI 15강](../../db-internals/lessons/15-distributed.md) |
| 보강 | 클라우드 웨어하우스 | 분산 조인과 캐시 모형을 유지하고 지원 환경에서 실제 쿼리 이력·전송 비용을 확인한다. | [OL 12강](../../olap-internals/lessons/12-cloud-warehouses.md) |
