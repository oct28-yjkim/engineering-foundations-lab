# OpenSearch 실습 — 실제 엔진 관측과 트러블슈팅

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 문서를 저장한 뒤 검색 가능해지는 시점과 검색어 분석 방식의 영향을 구분합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 ID를 직접 읽은 결과와 검색 결과를 비교하고, 분석된 토큰과 새로 고침 전후의 차이를 확인하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

**마무리 질문** 검색 성공을 판단할 때 응답 코드와 함께 어떤 문서 ID를 확인해야 할까요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[트랙](../README.md) · [운영 runbook](../operations.md) · [선택 원리 부록](offline.md) · [신규 검증 기록](incident-validation.md) · [과거 기록](validation.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 정상 기능 기준선: 인덱싱·검색·정렬·집계·OCC가 정답과 같은지 `engine_lab.py`로 확인 |
| 관련 강의 | [00 개요](../lessons/00-overview-first-search.md), [01 분석기·매핑](../lessons/01-analysis-mapping.md), [02 쓰기·새로 고침·내구성](../lessons/02-write-refresh-durability.md) |
| 구조 | [그림 0-1 단일 노드 LAB 환경](../lessons/00-overview-first-search.md#2-구조) |
| 제약 | 인증·TLS를 끈 단일 노드(힙 512MB), 합성 문서 6개. 복제본·장애 조치는 검증하지 않음. 비용 없음, 약 3분 |

기본은 **정상 기능 → 동작 원리 → 모니터링 → 제약 → 흔한 문제의 진단·복구**입니다. 기능이 왜 정상인지와 어디를 봐야 하는지부터 익히며, 장애부터 주입하지 않습니다. 모든 명령은 저장소 루트에서 실행합니다. 28주 전체 과정은 선수 조건이 아닙니다.

| 순서 | 실습 | 직접 확인하는 것 |
| --- | --- | --- |
| 1 | 아래 환경 + `engine_lab.py` | 정상 인덱싱·검색·정렬·집계의 정확한 ID/값; text/keyword, refresh, OCC 경계 |
| 2 | [02 쓰기·새로 고침·내구성 강의](../lessons/02-write-refresh-durability.md), [관측 LAB](observation.md) | ACK/GET/search 차이, query 경로, node/index 지표와 측정 한계 |
| 3 | [단계형 사건 LAB](incidents.md) | 5개 문제의 prepare → 읽기 관측 → 선택 조치 → 정확성 검산 |
| 4 (선택) | [확장·복제 LAB](scaling-incidents.md) | 별도 3→4노드에서 replica 배치·red·노드 이탈·routing 편중 |
| 이후 | [심화 커리큘럼](../curriculum.md) | PIT·보안·ANN·복원·소스 연구 등 확인하지 못한 영역 |

단일 노드(1~3단계)와 3→4노드(4단계) 모두 2026-12-06 공통 러너로 실제 실행해 통과했습니다(3→4노드는 GitHub Actions 러너). 실행 결과와 고친 문제는 [검증 기록](validation.md)에 있습니다. 전체를 한 번에 돌리려면 저장소 루트에서 `python3 scripts/lab_run.py search/opensearch`를 실행합니다(끝나면 `lab_down`까지 자동).

## 1. 실제 로컬 OpenSearch 3.9.0 준비

준비물은 Docker Engine(Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu), Compose v2, 이미지 다운로드 네트워크와 디스크입니다. [공식 Docker 설치 안내](https://docs.opensearch.org/latest/install-and-configure/install-opensearch/docker/)는 Docker Desktop에 최소 4GB 메모리 할당, Linux VM의 `vm.max_map_count` 등 host 조건을 설명합니다. 설정 위치는 Linux·WSL·Docker Desktop 버전에 따라 다릅니다. 이 저장소나 runner는 host 설정을 변경하지 않습니다. 3노드 cluster LAB 전에는 `sysctl vm.max_map_count`가 262144 이상인지 확인합니다(`sudo sysctl -w vm.max_map_count=262144`).

[Compose](../compose.yaml)는 노드 memory 2GB 제한·heap 512MB·CPU 2개를 작은 fixture의 출발 예산으로 둡니다. Docker VM 전체 예산과 Java heap, 컨테이너 제한은 서로 다릅니다. 이것이 대량 인덱싱·벡터 검색에 충분하다는 뜻은 아닙니다. OOM/부팅 실패 시 로그·host 조건·예산을 먼저 확인하고 무조건 재시작하지 않습니다.

**보안 경계:** 이 환경은 보안 플러그인·TLS·인증을 끕니다. HTTP는 `127.0.0.1:19200`에만 바인딩하고 transport/성능 포트와 Dashboards는 노출하지 않습니다. 그래도 같은 호스트 사용자·포트 포워딩·같은 컨테이너 네트워크로부터 보호하는 인증 경계는 아닙니다. 공유 서버·원격 VM·운영·실제 문서/개인정보에 사용하지 않습니다. tenant query filter도 인가가 아닙니다. 실제 DLS/FLS·역할·권한 음성 검증은 별도 보안 환경 과제입니다.

`env.sh`의 `lab_up`은 `docker compose up -d --wait`로 healthcheck(`_cluster/health` yellow 이상)가 통과할 때까지 기다립니다. `$OSC`는 단일 노드 Compose 명령을 담은 변수입니다.

```bash
source search/opensearch/labs/env.sh
docker version --format 'client {{.Client.Version}} / server {{.Server.Version}}'
$OSC config --quiet && echo 'compose OK'
lab_up
$OSC ps --format '{{.Service}} {{.Status}}'
os_api GET / | jq -c '{distribution: .version.distribution, number: .version.number, cluster_name}'
python3 -B search/opensearch/labs/engine_lab.py --help | head -1
python3 -B search/opensearch/labs/engine_lab.py --run-local > /tmp/os-engine.json
jq -c '{status, mode, index}' /tmp/os-engine.json
OS_INDEX=$(jq -r .index /tmp/os-engine.json)
```

<!-- lab: expect -->
```text
compose OK
...
opensearch Up
{"distribution":"opensearch","number":"3.9.0","cluster_name":"engineering-foundations-opensearch-lab"}
usage: engine_lab.py [-h] [--run-local]
{"status":"PASS","mode":"local_engine","index":"efl-os-
```

`lab_up`이 `error setting rlimit type 7`(nofile)이나 memlock 오류로 멈추면 Docker 데몬이 컨테이너의 파일·메모리 잠금 한도를 올릴 권한이 없는 환경입니다(컨테이너 안에서 Docker를 돌리는 경우 등). 그때는 `os_limited_host`를 먼저 실행하면 compose의 `ulimits`와 `bootstrap.memory_lock`을 호스트 한도에 맞춰 낮춥니다. 단일 노드는 bootstrap check를 건너뛰므로 동작하지만, 3노드 cluster는 파일 디스크립터 65535 이상을 요구하는 bootstrap check에 걸려 기동하지 않습니다. 로그는 `$OSC logs --tail=60 opensearch`로 봅니다.

<!-- lab: skip reason="호스트 한도가 낮은 환경에서만 필요" -->
```bash
os_limited_host && lab_up
```

`up`은 이미지를 내려받고 로컬 컨테이너·network·named volume을 생성합니다. DB/Kafka의 제품별 Compose와 프로젝트·network·volume이 분리돼 있으며 제품 사이의 연결은 자동 구성하지 않습니다. 전체 위치는 [제품별 Compose 파일](../../../foundations/preparation.md#제품별-compose-파일)에서 확인합니다. Docker daemon이 꺼져 있으면 여기서 중단하고 사용자 환경에서 직접 준비합니다. healthcheck 통과는 아래 fixture 검증이나 HA 보장이 아닙니다.

### REST runner의 쓰기 범위

`--help`와 인자 없는 실행은 네트워크를 호출하지 않습니다. `--run-local`만 쓰기를 시작하며 URL/host/index override는 없습니다. `http://127.0.0.1:19200`의 distribution=`opensearch`, version=`3.9.0`, cluster=`engineering-foundations-opensearch-lab`, node=`opensearch-lab`를 먼저 확인합니다. 이 식별자는 실수 방지이며 서버 진위 인증이 아닙니다.

매번 `efl-os-<UUID>` 신규 index 하나만 생성하고 합성 문서 6개를 넣습니다. 기본 환경 proxy와 redirect는 사용하지 않으며 응답 크기 5MiB, 요청 32회, socket 작업당 timeout 10초를 제한합니다. 전체 실행 wall-clock deadline 보장은 아닙니다. 기존 index 수정·삭제, 전체 index 탐색, 원격 연결, 임의 endpoint 호출 기능은 없습니다.

실패하면 stage·신규 index 식별자를 출력하고 중단합니다. 재시도는 새 index를 만들며 실패한 index를 덮어쓰거나 자동 삭제하지 않습니다. 반복 실행 시 데이터가 누적되므로 출력한 index와 용량을 실습 원장에 기록합니다. 오류 상세에 비밀이 있을 수 있어 원격 응답 body를 그대로 출력하지 않습니다.

### fixture와 정확성 oracle

`title`은 standard analyzer를 쓰는 text, `title.raw`/`tenant`/`doc_id`는 keyword, `price`는 강제 형변환을 끈 integer입니다. dynamic mapping은 strict, primary 1개·replica 0개·자동 refresh off(`-1`)입니다.

| ID | tenant | title | price |
| --- | --- | --- | --- |
| a1 | alpha | Quick brown fox | 10 |
| a2 | alpha | Quick blue fox | 20 |
| a3 | alpha | Brown fox handbook | 30 |
| b1 | beta | Quick brown fox | 15 |
| b2 | beta | Slow green turtle | 5 |
| b3 | beta | Brown fox quick guide | 25 |

아래는 runner가 검사하는 기대값입니다(2026-12-06 실측 통과).

| 순서/쿼리 | 통과 조건 |
| --- | --- |
| bulk create 후 refresh 전 | realtime GET a1은 존재하지만 검색 total은 0 |
| 명시적 refresh 후 | 검색 6건·shard 실패 0·partial/timed-out 응답 거부 |
| tenant=`alpha` filter | a1,a2,a3 (권한 검사가 아닌 query 결과) |
| `title.raw` term=`Quick brown fox` | a1,b1 |
| text match `quick brown`, AND | a1,b1,b3 |
| match phrase `quick brown` | a1,b1 |
| price 10 이상 20 이하 | a1,a2,b1 |
| price 오름차순 | b2,a1,b1,a2,b3,a3 |
| tenant terms aggregation | alpha=3,beta=3 |
| OCC update a1 price 10→11 | 관측한 seq_no/primary_term으로 1회 성공, 같은 token 재사용 409 |
| negative bulk | 중복 a1 create=409, 새 ID의 잘못된 price=400, item별 검사 |
| 최종 refresh 후 전체 비교 | a1 price만 11, 나머지 원본과 동일한 정확한 6개 `_source` 및 bucket |

점수의 소수점·내부 doc ID·segment 수는 oracle로 고정하지 않습니다. bulk HTTP 200이 모든 item 성공을 의미하지 않습니다. 현재 fixture에 한해 bucket이 정확한 것이며 대규모 multi-shard terms 정확성을 증명하지 않습니다. single-node ACK와 OCC 통과도 replica 장애·선출·디스크 손실을 검증하지 않습니다.

## 2. 필수 운영 진단

위 정상 기능을 확인한 다음 [관측 LAB](observation.md)에서 query와 수집 방법·제약을 배우고, [단계형 사건](incidents.md) 중 서로 다른 계층의 최소 두 사건을 수행합니다. [운영 runbook](../operations.md)은 직접 API로 원인을 더 좁히는 자료입니다. 각 사건의 경쟁 가설, HTTP/item 오류, gauge/counter 차이, 조치·되돌림·정확한 문서 검산을 제출합니다. 정상 fixture PASS만으로 이 관문은 통과하지 않습니다.

```bash
python3 -B search/opensearch/labs/observe_lab.py --plan
python3 -B search/opensearch/labs/incident_lab.py --list
```

<!-- lab: expect -->
```text
{"status": "PLAN", "network_calls": 0, "endpoint": "http://127.0.0.1:19200", "documents": 2000, "samples_per_variant": 20, "maximum_requests": 300, "budget_seconds": 120, "writes": "fresh UUID synthetic index; retained, never deleted"}
{"network_access": false, "scenarios": ["refresh", "bulk-errors", "write-block", "allocation", "pagination"], "steps": ["prepare", "observe", "recover", "verify"]}
```

위 명령은 네트워크 호출 없이 범위만 보여줍니다. 실제 호출은 각 문서의 `--run-local`을 별도로 선택합니다. 사건의 `prepare`는 증상 상태를 남기며 자동 복구하지 않습니다. `recover`와 `verify`를 구분해 원인 설명과 회복 검산을 수행합니다.

## 3. 보존·중지·재현

```bash
$OSC images --format json | jq -r '.[] | "\(.Repository):\(.Tag)"'
docker image inspect opensearchproject/opensearch:3.9.0 --format '{{json .RepoDigests}}'
$OSC stop
$OSC up -d --wait          # 같은 컨테이너를 다시 시작하고 healthy까지 대기
os_api GET "/$OS_INDEX/_count" | jq .count
```

<!-- lab: expect -->
```text
opensearchproject/opensearch:3.9.0
...
6
```

`stop` 뒤 `start`만 하면 컨테이너는 바로 `Started`가 되지만 OpenSearch는 아직 요청을 받지 못합니다. `up -d --wait`는 healthcheck가 통과할 때까지 기다리므로 다음 명령이 바로 성공합니다. `stop/start`는 volume을 보존합니다. 위에서 만든 index의 문서 6개가 재시작 뒤에도 남아 있는지 확인합니다(`$OS_INDEX`는 위에서 engine_lab이 만든 index 이름). 학습을 끝낼 때 `lab_down`이 단일 노드·cluster의 컨테이너와 volume을 모두 지웁니다. 실제 프로젝트/volume/index 소유권을 확인한 뒤 실행합니다. 이 환경에 중요한 기존 데이터를 연결하지 않습니다. 엄밀한 재현에는 관측한 image digest·아키텍처·Java/OS·설정·git commit·실행 원장을 저장하고, 관측하지 않은 digest를 문서에 만들어 넣지 않습니다.

## 4. 다음 실험

OS01–04는 analyzer·mapping·visibility, OS05–06은 explain/profile·정답 집합을 더 깊게 다룹니다. OS07–08의 첫 확장 경험은 제공된 [별도 cluster Compose와 수동 카드](scaling-incidents.md)로 진행합니다. 단일 노드 runner가 cluster를 자동 기동하지는 않습니다. OS09–12의 실제 포화·보안·snapshot·ANN, AWS OpenSearch Service와 embedding은 별도 구성 과제입니다. 세부 내용은 [커리큘럼](../curriculum.md)과 [선택 연구](../../../capstones/search-quality-recovery.md)를 따릅니다.

## 부록: 선택 오프라인 원리 모형

Python 3.10 이상 표준 라이브러리만 필요합니다. 모형 학습을 생략해도 운영 과정의 진입에 문제가 없으며, 모형/HTTP mock 테스트의 PASS는 실제 엔진 성공을 의미하지 않습니다.

```bash
python3 -B search/opensearch/labs/offline_lab.py --lab all
python3 -B -m unittest discover -s search/opensearch/labs -p "test_*.py" -v
```

| 이름 | 검산할 원리 | 증명하지 않는 것 |
| --- | --- | --- |
| `bm25` | df·tf·길이 정규화·작은 순위 반례 | Lucene의 정확한 점수·운영 품질 |
| `refresh` | realtime/search 가시성 | translog·fsync·내구성 |
| `distributed-topk` | 후보 절단·집계 누락 | shard scoring·네트워크·복제 |
| `hybrid-filter` | RRF·후보 coverage·filter | embedding·HNSW·보안·성능 |

기존 [검증 기록](validation.md)은 보조 코드 검증의 과거 기록으로 보존합니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 검색 결과 열두 건과 입력 오류 한 건을 어떻게 구별할까?](../lessons/08-routing-and-ingest.md)

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)
