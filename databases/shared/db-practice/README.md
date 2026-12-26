# 주문 한 건으로 배우는 DB 객체와 분산 운영

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 주문을 저장하고 읽는 주소 → 저장 성공과 사본 반영 사이의 차이

1. **Skydive에 요청** “이 문서에서 ‘주문을 저장하고 읽는 주소’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **저장 성공과 사본 반영 사이의 차이**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

주문을 저장하고 다른 주소로 읽었더니 한 건이 사라졌습니다. 저장이 거절됐을까요? 아직 전달되지 않았을까요? 로그인한 사용자에게 보이지 않는 행일까요? 같은 키와 금액을 끝까지 추적해 세 경우를 구별합니다.

[비교 과제와 풀이](workbook.md) · [관리형 DB 기록 판독](managed.md) · [과정별 점검표](coverage.md) · [실행 결과와 한계](validation.md)

## 어디서 시작할까?

| 해 볼 일 | 강의 | 실행 인수 |
|---|---|---|
| 사본 수가 같아도 한 노드가 먼저 차는 이유 계산 | [DB 내부 구조 16](../../db-internals/lessons/16-placement-and-failure.md) | `model` |
| ETL과 대시보드 대기, 워커의 중복 반환 구별 | [OLAP 내부 구조 14](../../olap-internals/lessons/14-operators-and-skew.md) | `model` 후 `ch` |
| 번호·권한·집계·외부 표를 추적하고 새 쓰기 서버로 전환 | [PostgreSQL 08](../../postgresql/lessons/08-objects-and-ownership.md) · [09](../../postgresql/lessons/09-routing-and-replay.md) | `pg` |
| 이력 파티션, 예약 이벤트, Router 주소와 GTID 비교 | [MySQL 08](../../mysql/lessons/08-objects-and-partitions.md) · [09](../../mysql/lessons/09-routing-and-gtid.md) | `my` |
| DDL 지연, 분산 전송 큐, 샤드 변경과 Keeper 과반 상실 | [ClickHouse 08](../../clickhouse/lessons/08-cluster-operations.md) | `ch` |
| 파일 누락과 중복, 매크로와 시퀀스 복원 | [DuckDB 07](../../duckdb/lessons/07-objects-and-files.md) | `du` |
| 쓰기 직후 읽기, 검색 후보와 그래프 이웃 비교 | [Neo4j 06](../../neo4j/lessons/06-routing-and-indexes.md) | `ne` |
| 잘못된 문서 격리, 조정 노드와 검색 샤드 비교 | [OpenSearch 08](../../../search/opensearch/lessons/08-routing-and-ingest.md) | `os` |
| 프록시 장애 후 복구, 사용자 지정 키와 4번째 피어 | [Qdrant 7-6](../../../search/qdrant/labs/proxy.md) · [08](../../../search/qdrant/lessons/08-placement-and-transfer.md) | 별도 명령 후 `qd` |
| 쓰기 재시도, 읽기 지연과 행 권한 구분 | [Supabase 09](../../../platforms/supabase/lessons/09-routing-and-visibility.md) | `su` |

## 준비와 실행

Linux 또는 WSL2에서 저장소 루트를 엽니다. 모형은 Python 3.11 이상 표준 라이브러리로 실행됩니다. 전체 실습은 로컬 Docker 엔진과 이미지 다운로드 공간이 필요합니다. 이 기록의 환경은 메모리 약 15 GiB, Docker 28.0.1, `vm.max_map_count=1048576`입니다. ClickHouse는 최대 8개 컨테이너를 동시에 사용하므로 다른 대형 실습과 겹치지 않게 합니다. 설정값은 실측 환경이며 최소 사양 측정치는 아닙니다.

```bash
python3 databases/shared/db-practice/run.py model
python3 -m venv "$HOME/.venvs/efl-db"
source "$HOME/.venvs/efl-db/bin/activate"
python3 -m pip install -r databases/shared/db-practice/requirements.txt
docker version
python3 -u databases/shared/db-practice/run.py pg
```

마지막 줄의 `pg`를 표의 인수로 바꿔 한 과정만 실행합니다. `all`은 모형, DuckDB, PostgreSQL, MySQL, ClickHouse, Neo4j, OpenSearch, Qdrant, PostgREST 순입니다. 별도 Compose 실습도 포함해 재현하려면 다음 명령을 실행합니다. Bash의 `pipefail`로 실행기 실패를 보존합니다.

```bash
set -o pipefail
python3 -u databases/shared/db-practice/run.py all 2>&1 | tee db-practice.log
python3 search/qdrant/labs/proxy/run.py 2>&1 | tee qdrant-proxy.log
```

- [공통 실행기](run.py)는 첫 검증 실패에서 멈춥니다. 최적화 옵션 `-O`는 허용하지 않습니다. [환경 코드](common.py)는 로컬 소켓을 확인하고 매번 다른 네트워크와 127.0.0.1의 임시 포트를 사용합니다. DB 계정은 실습 안에서만 사용합니다. 운영 서버 연결 정보와 클라우드 자격 증명은 필요하지 않습니다.
- 수업 중에는 해당 실행에서 만든 프로세스만 중지합니다. 종료 시 같은 실행 라벨의 컨테이너와 익명 볼륨, 네트워크를 정리한 뒤 잔여 여부를 확인합니다. 이미지와 가상환경은 재실행용으로 남습니다. 강제 종료 시 출력의 `efldb-…` 값으로 `docker ps -a --filter label=efl.db.practice=실행값`과 `docker network ls --filter label=efl.db.practice=실행값`을 조회합니다. 다른 프로젝트의 볼륨을 일괄 정리하지 마세요.
- 전체 성공은 `PASS` 9줄과 컨테이너 실습별 `cleanup containers=0 networks=0 volumes=0` 7줄로 확인합니다. [프록시 실습](../../../search/qdrant/labs/proxy.md)은 별도 이름과 정리 검사를 사용합니다.
- 관리형 서비스는 [기록 판독](managed.md)으로 연습합니다. `su`는 로컬 PostgreSQL과 PostgREST, `my`는 고정 경로 Router를 사용합니다. 실제 클라우드 영역 장애, 관리형 자동 전환, 엔터프라이즈 기능, 외부 결제 호출은 하지 않습니다.

## 실습 보고서

같은 도착 서버에 여러 요청을 보낸 경우 연결 수와 요청 수를 각각 쓰세요. 성공 응답을 못 받은 경우에는 같은 키로 검산할 때까지 결과를 미확정으로 남깁니다.

| 요청 키·입력 | 접수 서버 | 실제 저장 위치 | 성공 응답 | 다른 주소에서 본 값 | 복구 뒤 고유 건수·합계 |
|---|---|---|---|---|---|
| 예시 · PG 주문 2, 금액 200 | 6001 → p | p, 이후 s | 커밋 성공 | 재생 중지 때 기존 1행 | 재생 후 2행·300 |
