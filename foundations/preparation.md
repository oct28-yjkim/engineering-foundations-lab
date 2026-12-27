# 실습 준비

[학습자료 목록](catalog.md) · [명령 입력](#명령은-어디에-입력하나요) · [실습 파일 받기](#강의에-나온-파일은-어디에-있나요) · [Compose 파일](#제품별-compose-파일)

실습할 과정을 정했다면 먼저 [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에서 필요한 도구를 확인하세요. 강의에 파일 경로가 나온다면 [교재를 내려받고 작업 폴더로 이동](#강의에-나온-파일은-어디에-있나요)합니다.

아래에서는 DuckDB를 예로 들어 명령을 입력하는 곳과 실습 파일을 찾는 법을 익힙니다. 다른 과정을 듣는다면 DuckDB 설치는 건너뛰고 해당 과정의 환경 안내를 따르세요.

<a id="skydive"></a>

## ChatGPT Skydive와 한 단계씩 실습하기

실습을 마치면 **무엇을 바꿨고, 어떤 결과가 나왔으며, 그 결과를 어디서 확인했는지** 설명할 수 있어야 합니다. 강의의 LAB이나 실습 문서에서 **ChatGPT Skydive와…**를 펼치세요. 화살표 왼쪽은 살펴볼 조건이고 오른쪽은 결과에서 찾을 근거입니다.

1. **준비합니다.** 교재와 실습 창을 나란히 열고 키, 고객 정보, 개인 알림을 가리세요. Windows 또는 macOS용 ChatGPT에서 Skydive를 시작합니다. [공식 시작 안내](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows)에서 지원 환경과 화면 권한을 확인할 수 있습니다.
2. **범위를 고릅니다.** 교재 사이트에서는 실습 단계를 선택하고 **Skydive 요청 복사**를 눌러 대화창에 붙여 넣으세요. GitHub에서 읽는다면 **Skydive에 요청** 문장을 말하거나 입력하세요. 복사 버튼은 요청문만 복사합니다.
3. **먼저 예상합니다.** “지금 바꿀 조건 하나와 그대로 둘 조건을 짚어 줘. 답은 내가 예상할 때까지 기다려 줘.”라고 요청하세요. 예상값과 이유를 한 줄씩 적습니다.
4. **직접 실행합니다.** 해당 단계의 준비물을 갖추고 명령 한 묶음이나 화면 조작 한 가지를 진행합니다. SQL은 DB 입력창에서, Bash 명령은 터미널에서 실행하세요. 유료 자원 생성, 권한 변경, 삭제는 대상과 비용, 정리 방법을 먼저 확인하세요. Skydive를 중단하려면 **Stop**을 누르거나 Esc를 두 번 누르세요.
5. **근거를 대조합니다.** “내 화면의 실제 출력에서 판단에 쓴 줄과 단위를 짚어 줘. 예상과 다르면 처음 달라진 단계만 알려 줘.”라고 요청하세요. 결과가 맞으면 조건 하나만 바꿔 다시 예측합니다. 장애 실습이라면 같은 요청을 정상일 때, 장애 중, 복구 후에 한 번씩 비교하세요.
6. **내 말로 설명합니다.** 마무리 질문에 답하고 “내 설명 중 화면에서 확인할 수 없는 주장을 하나 골라 줘.”라고 요청하세요. 준비 절차를 되짚으며 이번에 만든 실습 자원만 정리하고 기록을 남기세요.

[무료 실습 12강의 재검증 결과와 실행 로그](#free-lab-recheck)에서 내 실습과 같은 조건을 찾아 대조할 수 있습니다.

### 첫 실습에서 무엇을 보면 될까요?

| 연습 | 바꿀 조건 | 화면에서 확인할 근거 | 설명할 수 있어야 하는 이유 |
| --- | --- | --- | --- |
| [가상 서점 전화](../managed-cloud/connect/lessons/01-call.md) | 같은 반품 1번을 영업 중과 마감 후에 누릅니다. | 03 대기열과 04 상담원 상태를 함께 읽습니다. | 같은 팀을 선택해도 대기열에 들어가지 못하는 이유 |
| [행사 도서 반품 규정](../ai-agents/rag/lessons/01-first.md) | 질문을 고정하고 근거 문장만 교체합니다. | `근거 부족` 두 번 뒤에 `3일`이 나오는지 봅니다. | 일반 도서 규정만으로 행사 도서에 답할 수 없는 이유 |
| [PostgreSQL 첫 쿼리](../databases/postgresql/lessons/00-overview-first-query.md) | 같은 주문을 필터링 전후, 집계 후로 나누어 봅니다. | 제공 데이터에서 필터 통과 19,590행과 제외 80,410행을 더하면 100,000행입니다. | 최종 결과가 네 행이어도 읽은 주문은 더 많은 이유 |

### 실행기 계획과 내 결과를 구분하기

강의에 표시된 숫자는 문서를 작성할 때 공통 실행기가 분류한 **명령 블록 수**입니다. 준비 명령이 포함될 수 있습니다. **출력 대조**는 정해진 기준과 비교할 블록, **실행 후 직접 확인**은 자동 출력 비교가 없는 블록, **기본 제외**는 비용이나 별도 환경 등의 이유로 건너뛰는 블록입니다. 자동 검사 통과만으로 전체 실습을 완료했다고 판단하지 마세요.

예를 들어 [교재를 받은 뒤](#강의에-나온-파일은-어디에-있나요) 저장소 루트의 Bash에서 다음 명령으로 Connect 01의 실행 계획만 봅니다.

```bash
python3 scripts/lab_run.py managed-cloud/connect 01-call.md --list
```

이 예제는 로컬에서 실행할 수 있습니다. 직접 아래 명령을 실행하고 터미널의 통과·실패·출력 불일치·건너뜀 건수와 `connect-01.json`의 단계별 기록을 확인하세요. 가상 서점에서 눌러 본 버튼의 결과는 따로 기록합니다.

```bash
python3 scripts/lab_run.py managed-cloud/connect 01-call.md --json connect-01.json
```

예상과 다르면 작업 폴더, 입력값, 버전, 단위 순으로 하나씩 확인합니다. 오류를 내도록 설계된 단계에서는 오류 종류와 원인까지 비교합니다. 실습 장비가 없다면 본문의 예시로 경로를 설명하고 실측은 **미확인**으로 남기세요.

| 단계 | 예상 | 직접 본 근거 | 판정과 다음 질문 |
| --- | --- | --- | --- |
| Connect 01 · 마감 후 | 반품 팀에서 대기할 것 같다. | 03에 ‘진입 안 함’, 04에 ‘알림 없음’이 보였다. | 예상과 다르다. 영업시간 확인은 언제 일어날까? |
| 내 실습 | 바꿀 조건과 예측 | 실제 출력 한 줄 또는 화면 상태 | 일치·불일치·미확인 중 하나와 이유 |

<a id="free-lab-recheck"></a>

### 무료 실습 재검증 기록 · 2026-12-27

[이전 교재](https://github.com/oct28-yjkim/engineering-foundations-lab/tree/cf43a7e1d2ead2b68d8986f9dbe57049b6dada45)에서 실패하거나 출력이 달랐던 **11개 과정, 12개 강의의 16개 명령 블록**을 수정하고 다시 실행해 모두 통과했습니다. 강의 이름을 누르면 해당 실습으로 이동합니다. **통과**를 누르면 GitHub Actions에서 실제 실행 기록을 볼 수 있습니다.

| 실습 | 수정 전 | 다시 확인한 결과 | 실행 로그 |
| --- | --- | --- | --- |
| [PostgreSQL 01](../databases/postgresql/lessons/01-storage-wal.md#lab-recheck) | 출력 불일치 2 | 체크포인트 요청 증가, WAL 재생 완료, `id=1` 복구 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639592) |
| [MySQL 03](../databases/mysql/lessons/03-locking-transactions.md#lab-recheck) | 출력 불일치 1 | 교착 1213 한 건, 커밋 한 건, 최종 두 행의 값은 각각 1 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639571) |
| [ClickHouse 03](../databases/clickhouse/lessons/03-query-execution.md#lab-recheck) | 출력 불일치 1 | 메모리 오류 241 이후 디스크에 35조각 기록, 결과 세 행 일치 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639266) |
| [Qdrant 07](../search/qdrant/lessons/07-distributed.md#lab-recheck) | 출력 불일치 2 | 쓰기 조건 3에서 실패, 2에서 완료, 복귀 후 복제본 9개 정상 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639601) |
| [Supabase 05](../platforms/supabase/lessons/05-realtime.md#lab-recheck) | 출력 불일치 1 | 두 명이 구독한 상태에서 Alice 1건, Bob 0건 수신 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639533) |
| [OpenBao 02](../secrets-management/shared/lessons/02-auth-policy-token.md#lab-recheck) | 출력 불일치 1 | 발급 600초, 부모 폐기 후 부모·자식 403, 독립 토큰 200 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039431) |
| [온프레미스 모니터링 04](../observability/onprem-monitoring/lessons/04-service-discovery.md#lab-recheck) | 실행 실패 1 | 서버 폐기 뒤 수집 대상 4대 정상, InstanceDown 0건 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639563) |
| [Cilium C-02](../service-network/cilium-gateway/lessons/02-routing-tls.md#lab-recheck) | 실행 실패 1 | 200건 중 v1 179건, v2 21건, 헤더 추가와 경로 변경 확인 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039176) |
| [Istio I-03](../service-network/istio/lessons/03-security-mtls-authz.md#lab-recheck) | 실행 실패 1 | 신원 오타로 403과 거부 로그 발생, 수정 후 200 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885815) |
| [Istio I-04](../service-network/istio/lessons/04-ambient-ztunnel-waypoint.md#lab-recheck) | 실행 실패 1 | 파드 두 개의 UID 유지, HBONE 전환, HTTP 200과 양쪽 신원 확인 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043369228/job/160917101707) |
| [분산 학습 02](../ai-mlops/distributed-training/lessons/02-collectives.md#lab-recheck) | 실행 실패 1 | 50 Mbit/s 제한에서 세 크기 모두 정답, 16 MiB의 busbw 6.1 MB/s | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039447) |
| [llm-d D06~08](../ai-inference/llm-d/labs/README.md#lab-recheck) | 실행 실패 3 | 두 장애에서 각각 503, 복구 후 4/4건과 12/12건 성공, 최종 검사·정리 통과 | [통과](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885260) |

GitHub Actions의 표준 Ubuntu 러너에서 확인했습니다. Cilium과 Istio는 전용 kind 클러스터에서 문제가 된 구간과 준비 단계를 실행했습니다. llm-d는 CPU 모의 서버를 사용했습니다. 이전에 환경 제약으로 실행하지 못한 138개 블록과 유료 단계는 이번 집계에서 제외했습니다.

**Skydive와 비교하기**　“내 화면에서 이 실습의 성공을 보여 주는 줄을 찾아 줘. 매번 달라질 수 있는 숫자와 꼭 같아야 하는 조건을 구분해 줘.” 예를 들어 Cilium의 179건과 21건은 한 번의 관측값입니다. 실제 응답이 두 버전에 도달했는지, 총 200건인지, 설정 비율과 얼마나 차이가 나는지 확인하세요.

## 명령은 어디에 입력하나요?

실습 글에는 두 종류의 입력창이 자주 나옵니다. 터미널을 열면 먼저 명령을 해석하는 프로그램인 셸이 기다립니다. 이곳에서 데이터베이스를 실행하면 같은 창에서 입력을 받는 프로그램이 바뀝니다.

| 글에서 보이는 예 | 입력할 곳 |
| --- | --- |
| `cd`, `pwd`, `source`, `python3` | 터미널의 Bash 셸 |
| `SELECT`, `WITH` | DuckDB 또는 PostgreSQL 같은 데이터베이스의 SQL 입력창 |
| ‘예상 출력’ 아래의 표와 숫자 | 직접 입력한 명령의 결과와 비교할 부분 |

[DuckDB 설치 안내의 1절](../databases/duckdb/labs/README.md)에서 내 운영체제에 해당하는 명령을 골라 설치합니다. 아래 예시는 Ubuntu의 Bash 기준입니다. Windows에서는 WSL2에 설치한 Ubuntu 터미널을 사용하세요.

터미널에 `duckdb`를 입력하고 엔터를 누릅니다. DuckDB가 열리면 `SELECT 1 + 2;`를 입력해 보세요. 표에 **3**이 보이면 [주문 세 건을 세는 SQL](systems-foundations.md)도 여기서 실행할 수 있습니다. SQL을 다 썼는데 다음 줄에서 계속 입력을 기다린다면 맨 끝에 `;`를 붙였는지 확인하세요. DuckDB에서 `.quit`을 한 줄로 입력하면 Bash로 돌아옵니다.

## 강의에 나온 파일은 어디에 있나요?

이제 주문 100만 건을 다뤄 보고 싶습니다. 이번에는 직접 입력하기 어려우니 교재에 들어 있는 데이터 생성 파일을 씁니다. Git이 설치된 Bash에서 아래 명령으로 교재와 실습 파일을 한 번만 내려받으세요. **이미 받았다면 이 명령은 건너뜁니다.**

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
```

다음은 새 터미널을 열 때마다 작업할 폴더로 이동하는 방법입니다. 이미 다른 위치에 받았다면 첫 줄의 경로를 실제 폴더에 맞춥니다.

```bash
cd ~/engineering-foundations-lab
pwd
ls README.md STUDY_GUIDE.md databases/duckdb/labs/env.sh
```

`pwd`는 지금 있는 폴더를 보여 줍니다. `ls`로 위 파일 세 개를 모두 찾았다면 강의에서 말하는 **저장소 루트**에 도착했습니다. `No such file or directory`가 나오면 먼저 `pwd` 결과를 확인하세요. 이미 `databases` 안으로 들어간 상태라면 같은 경로를 한 번 더 찾아서 생기는 문제일 수 있습니다.

여기서 [DuckDB 실습 준비 3절](../databases/duckdb/labs/README.md)의 `source databases/duckdb/labs/env.sh`부터 이어갑니다. `source`는 현재 셸에 실습용 명령을 불러옵니다. 새 창에서 `lab_up`을 찾을 수 없다고 하면 그 창에서도 같은 폴더로 이동해 `source`부터 다시 실행합니다. `OK: orders 1000000행`이 보이면 [첫 집계 실습](../databases/duckdb/lessons/00-overview-first-query.md)으로 넘어갑니다.

## 제품별 Compose 파일

Docker Compose를 쓰는 과정이라면 먼저 실습할 제품의 파일 경로를 확인하세요. **저장소 루트**에서 아래 명령을 실행하면 PostgreSQL 실습에 있는 서비스 이름이 표시됩니다. 컨테이너는 시작되지 않습니다.

```bash
docker compose -f databases/postgresql/compose.yaml config --services
```

`-f` 다음에 사용할 파일 경로를 적습니다. 다른 제품은 아래 표에서 경로를 골라 바꾸세요. 제품 이름을 누르면 실행과 종료 방법을 확인할 수 있습니다.

| 과정 | 기본 구성 파일 |
| --- | --- |
| [PostgreSQL](../databases/shared/environment.md) | [databases/postgresql/compose.yaml](../databases/postgresql/compose.yaml) |
| [ClickHouse](../databases/shared/environment.md) | [databases/clickhouse/compose.yaml](../databases/clickhouse/compose.yaml) |
| [MySQL](../databases/mysql/labs/README.md) | [databases/mysql/compose.yaml](../databases/mysql/compose.yaml) |
| [Kafka](../streaming/kafka/labs/local-lab.md) | [streaming/kafka/compose.yaml](../streaming/kafka/compose.yaml) |
| [OpenSearch](../search/opensearch/labs/README.md) | [search/opensearch/compose.yaml](../search/opensearch/compose.yaml) |
| [Qdrant](../search/qdrant/labs/README.md) | [search/qdrant/compose.yaml](../search/qdrant/compose.yaml) |
| [OpenBao](../secrets-management/shared/labs/README.md) | [secrets-management/openbao/compose.yaml](../secrets-management/openbao/compose.yaml) |
| [Vault](../secrets-management/shared/labs/README.md) | [secrets-management/vault/compose.yaml](../secrets-management/vault/compose.yaml) |

각 기본 구성은 독립적으로 실행합니다. 실습용 데이터만 쓰고, 여러 제품의 파일을 한 명령에 합치지 마세요. [주문 데이터 파이프라인](../capstones/data-pipeline-pg-kafka-ch.md)은 데이터베이스와 Kafka의 연결을 직접 설계하는 프로젝트입니다.

- 기존 PostgreSQL·ClickHouse 데이터는 새 환경에 자동으로 연결되지 않습니다. 재사용하려면 [백업과 이전 절차](../databases/shared/compose-migration.md)를 먼저 확인하세요.
- 여러 노드가 필요하면 [OpenSearch 확장](../search/opensearch/labs/scaling-incidents.md)이나 [Qdrant 복제와 복구](../search/qdrant/labs/cluster.md)의 별도 구성을 사용합니다.
- [Hadoop](../data-processing/hadoop/labs/README.md)과 [온프레미스 모니터링](../observability/onprem-monitoring/README.md#빠른-시작)은 `labs/` 아래에 실행 파일이 있습니다. 다른 도구는 [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/) 표에서 **실행 환경**을 누르세요.

## 실행 결과는 어떻게 비교하나요?

같은 입력으로 두 번 실행해서 결과가 같은지 먼저 확인합니다. 속도를 비교한다면 [실험 방법](experiment-method.md)을 읽고, 바꾼 조건과 측정값을 [실험 보고서](templates/experiment-report.md)에 적어 보세요.
