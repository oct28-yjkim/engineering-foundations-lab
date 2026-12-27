# Qdrant LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [07강 피어 장애와 복구](../lessons/07-distributed.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py search/qdrant 07`를 실행했습니다. 기본 실행 대상 7개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639601)

**LAB 7-3·7-4**　피어 이름의 외부 DNS 조회를 차단했습니다. 쓰기 조건 3에서 거부되고 2에서 완료됐으며 노드 복귀 후 복제본 9개와 포인트 7개를 확인했습니다.

## 2026-12-14 선택 LAB 7-6 실측

[읽기·쓰기 프록시 실험](proxy.md)을 WSL2 Ubuntu 24.04.2, Python 3.12.3, Docker Engine 28.0.1, Compose 2.33.1에서 실행했다. Qdrant 1.19.1 피어 세 개와 HAProxy 3.2.28 컨테이너 세 개를 사용했다. `python3 search/qdrant/labs/proxy/run.py --pause`에서 두 번의 입력을 즉시 진행한 실행은 이미지 준비 후 약 43초 걸렸다.

| 검증 항목 | 관찰 결과 |
| --- | --- |
| 사본이 없는 피어 | B는 qdrant1과 qdrant2에 배치됐다. qdrant3에 보낸 쓰기와 검색으로 ID 7을 확인했다. |
| 경로별 각 12건 | qdrant1에 직접 보내면 읽기와 쓰기 모두 12/0/0이었다. 공용, 프록시 두 주소, 한 주소의 경로 분기는 각각 4/4/4였다. |
| 경로 검사 | ID 55를 넣고 POST 검색·삭제·재조회를 했다. 읽기 포트의 갱신과 삭제, 쓰기 포트의 검색, 라우터의 관리 API 요청을 모두 403으로 거부했다. |
| qdrant1 중단 | 헬스 체크 반영 후 0/6/6으로 분산됐다. A의 ID 99 쓰기는 성공했고 B의 ID 9 쓰기는 qdrant2에서 HTTP 500을 반환했다. |
| 피어 복귀 | A 사본 6개와 B 사본 2개가 Active로 돌아왔다. ID 9에 같은 값을 다시 보내고 `consistency=all`로 ID·벡터·페이로드를 검산했다. |
| reader 중단과 복귀 | 자동 경로의 검색 503, 쓰기 200, 공용 검색 200. 복귀 후 자동 경로의 상위 ID는 101, 99, 3이었다. |
| writer 중단과 복귀 | 자동 경로의 쓰기 503, 검색 200, ID 102 미조회. 복귀 후 새 쓰기 200, 상위 ID 102, 101, 99를 확인하고 실습 프로젝트를 정리했다. |

별도 실행에서 실습서의 curl 명령도 두 멈춤 시점에 검증했다. 정상 시 포트 순서대로 검색은 200·200·403·200, 쓰기는 403·200·200이었다. 피어 한 대를 정지한 뒤 진단 CSV에서 DOWN 1개와 UP 2개를 확인했고 라우터의 검색에서 reader 헤더와 ID 99를 확인했다.

초기 구성에서는 피어 정지 시 HAProxy의 20초 대기 한도가 먼저 만료돼 504를 받았다. 이 응답을 Qdrant의 WCF 검증 성공으로 세지 않았다. 실습용 Compose에서 DNS 재시도 시간을 줄이고 프록시의 대기 한도를 늘린 뒤 Qdrant 피어 헤더와 JSON 오류를 함께 확인했다. 이 수치는 실습 환경에 맞춘 값이다. 접수 분포는 새 연결을 쓰는 순차 REST 요청의 결과다. gRPC, 장기 연결, 처리량, TLS, 다중 호스트 환경은 검증 범위에서 제외했다.

## 2026-12-06 강의 표준 재작성 뒤 실측

Ubuntu 24.04(커널 6.18), Docker 29.9, `qdrant/qdrant:v1.19.1`(commit 6ab21ca)에서 `python3 scripts/lab_run.py search/qdrant`가 전부 통과했습니다. 강의 00~07의 expect 블록 44개(07강 `lab_down` 1개는 skip), lab_up·lab_check·lab_down 포함 57초. 이미지는 미리 받아 둔 상태입니다.

| 강의 | 실측으로 확정한 것 |
| --- | --- |
| 00 | 6점 fixture의 dense 순위·tenant 필터, 벡터 이름 순서는 응답마다 바뀜(`jq -S` 필요) |
| 01 | Cosine은 저장 시 정규화, uint8은 300→255·1.7→1로 잘림, `using` 없는 named vector 검색은 이름 빈 오류, 행 2개 정수 멀티벡터는 sparse로 오인되어 거부 |
| 02 | `is_empty`=없음·null·[], `is_null`=null·[null], `""`는 비어 있지 않음. integer 인덱스는 문자열 값을 건너뜀. facet·order_by는 인덱스 필요 |
| 03 | `wait=false`→acknowledged, `wait=true`→completed. `update_filter`·insert_only·update_only는 적용되지 않아도 completed. SIGKILL 뒤 WAL 재생 0/21→21/21, 재시작 후 grey → 빈 PATCH로 깨움 |
| 04 | 기본 full_scan_threshold(10,000KB)에서는 HNSW가 있어도 recall 1.000. 임계값 10에서 m16: ef10≈0.57~0.60, 40≈0.84, 100≈0.95, 200≈0.99. m4·ef_construct16은 200에서도 ≈0.64. int8: 원본 5,004KB → 양자화 1,332KB, rescore 없이 근사 점수, oversampling 4에서 exact와 같음 |
| 05 | RRF(k=2, 0부터 순위) 2,1,4,3 = .833/.75/.333/.25, DBSF(표본 표준편차, μ±3σ) 1.167/1/.5/.333. recommend average_vector = 2·pos − neg |
| 06 | strict mode 400 메시지 3종, 별칭 원자 전환, 스냅샷 체크섬 64자·복원본에 별칭 0개, 키 없음 401·읽기 전용 키 쓰기 403·JWT 컬렉션 제한 |
| 07 | 노드 정지 + 쓰기 일관성 3 → 500, 읽기 all·majority 실패·quorum 성공, 일관성 2로 쓰면 Dead 1, 복귀 후 Active 9·count 7 |

실행마다 흔들리는 값: 04강 recall(±0.03)과 양자화 rescore 결과(분위수 표본 추출)는 정규식·`...`로 범위만 비교하고 실제 숫자는 강의의 "출력 예시"에 남겼습니다.

## 2026-12-06 공통 러너 실측

Ubuntu 24.04, Docker 29.9, `qdrant/qdrant:v1.19.1`에서 `python3 scripts/lab_run.py search/qdrant`가 전부 통과했습니다(README 4블록, advanced 6블록, cluster 9블록, lab_up·lab_check·lab_down 포함 약 3분). 아래 2026-10-04 기록의 "미검증 범위" 중 기본 runner·수동 고급 LAB·3노드 이탈/복귀는 이 실행으로 확인했습니다.

| 확인한 것 | 결과 |
| --- | --- |
| 기본 runner basics·features·incidents | 세 scenario 모두 `LOCAL_ENGINE_PASS` |
| nested filter / MaxSim / strict / alias / snapshot | flat 1,2·nested 2 / ID1=2.0·ID2=1.0 / limit 2 → HTTP 400 / {1,2}→{11}→{1,2} / 새 이름 복원 count 2 |
| 3노드 정상 | peer 3개, 각 peer에서 9개 copy Active |
| qdrant3 정지 + write consistency 3 | 약 0.4초 만에 500, copy는 계속 Active로 표시 |
| 같은 상황의 읽기 | `majority`·`all` 실패, `quorum`·`1`·`2` 성공 |
| write consistency 2로 낮춘 뒤 쓰기 | completed, 그 shard의 qdrant3 copy만 Dead |
| qdrant3 재시작 | 약 10초 안에 9개 copy Active, `all` 읽기 7개, count 7 |

이번 실행에서 고친 문서·구성 문제:

- `compose.yaml`·`compose.cluster.yaml`의 `networks.default.internal: true` 때문에 `127.0.0.1:16333` 등 게시 포트가 열리지 않았습니다. internal 설정을 지웠습니다(포트는 계속 127.0.0.1에만 게시).
- multivector `[[1,0],[0,1]]`처럼 행 2개인 정수 배열은 sparse 벡터로 해석되어 `Conversion between sparse and regular vectors failed`로 거부됩니다. 소수점 표기(`1.0`)로 바꿨습니다.
- 3노드 LAB이 장애 중 `majority` 읽기가 성공한다고 가정했습니다. `majority`는 모든 replica에 묻는 방식이라 실패하는 것이 정상이므로 `quorum`과 비교하는 형태로 바꿨습니다.
- `start qdrant3` 직후 qdrant3의 `/readyz`가 잠시 `some shards are not ready`를 돌려줍니다. 9개 copy가 Active가 될 때까지 기다리는 `qc_wait_active`를 넣었습니다.

## 2026-10-04 정적 검사 기록

검증일 **2026-10-04**, Windows amd64, Python 3.12.14. 이 기록은 코드·문서·구성 검사를 실제 서버 검증과 분리합니다. Docker CLI는 있으나 Docker Desktop Linux engine pipe가 없어 **실제 서버를 시작하지 못했습니다**. 이미지 다운로드·Qdrant API 실행·collection 생성·node stop/start는 하지 않았습니다.

### 수행한 검사

| 검사 | 결과 | 입증하지 못하는 것 |
| --- | --- | --- |
| Python client 단위 테스트 | socket 차단 mock 테스트 **21개 PASS** | 실제 서버의 요청 수락·검색·WAL·optimizer·복제 |
| 최적화 모드 | 같은 suite `python -O` **21개 PASS** | 다른 Python/OS/서버 버전의 동일 동작 |
| 기본 `--plan --scenario all` | 무송신 계획 출력 PASS | 실제 collection 생성/회복 |
| 단일 Compose | `config --services`=qdrant, 정규화 JSON 확인 | 이미지 존재/실제 기동·network·volume 동작 |
| 선택 cluster Compose | qdrant1/2/3, 별도 project·volume·loopback REST·1GiB/node 설정 확인 | bootstrap·3 peer/9 copies·노드 장애·가용성 |
| bash 수동 안내 | fenced block `bash -n` 구문 오류 0(2026-12-06 PowerShell에서 전환); JSON 본문은 `jq`로 파싱 검사 | 해당 요청의 실제 실행과 기대값 |
| 공개 source/API | annotated tag와 peeled SHA 구분, Docker CMD·config·OpenAPI·RRF 코드 대조 | upstream suite·Rust build·버전 간 호환성 |
| 문서 연결 | 저장소 Markdown 303개·내부 링크 2,159개 검사, 오류 0; Qdrant 공식 문서 URL 25개 HTTP 200 확인 | 외부 문서의 장기 유지·모든 기능의 실제 동작 |
| 변경 형식 | `git diff --check` PASS | 문서의 실제 렌더링·제품 성능 |

태그 `v1.19.1`의 실제 commit은 **`6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de`**입니다. `de333e3c04660fe475d6275e9efc9fb9f54138fe`는 annotated tag object이며 구현 revision으로 사용하지 않습니다. [고정 소스 지도](../source-reading.md)

코드 테스트는 literal ID/점수와 별도 rank 계산으로 oracle을 검산합니다. float oracle의 1ULP 차이는 근사 비교로 처리하며 서버 점수 tolerance는 `1e-5`입니다. 정상·비정상 URL/버전·기존 collection 거부, 요청/응답 크기·시간/횟수 상한, redirect/재시도 부재, raw error 비출력, 실제 socket 차단도 검사합니다. mock의 PASS를 API 실행 PASS로 승격시키지 않습니다.

### 재실행

저장소 루트에서 다음 검사는 서버 없이 실행할 수 있습니다.

```text
python -B -m unittest discover -s search/qdrant/labs -p test_qdrant_lab.py -v
python -B -O -m unittest discover -s search/qdrant/labs -p test_qdrant_lab.py -v
python -B search/qdrant/labs/qdrant_lab.py --plan --scenario all
docker compose -f search/qdrant/compose.yaml config --services
docker compose -f search/qdrant/compose.cluster.yaml config --services
```

실제 엔진 시험은 Docker를 준비한 후 [환경](../environment.md)→[LAB 안내](README.md)→강의 00~07 순서로 진행합니다(2026-12-06 강의 재구성 뒤 기준). 자신의 실행일·OS·engine/Compose·image digest·서버 응답 version·collection·요청 원장·실제 결과를 추가 기록합니다. 기존 기록을 덮어쓰지 않습니다.

### 2026-10-04 당시 미검증 범위

- 기본 runner의 실제 1.19.1 API 응답, dense/sparse/RRF 결과, 잘못된 입력 거부와 복구
- nested/MaxSim/strict mode/alias/snapshot 수동 LAB의 실제 결과·timeout 이후 상태
- 3노드 bootstrap, replica 배치/transfer, write/read consistency와 한 노드 이탈/복귀
- Docker 이미지 pull·startup·internal network/loopback의 OS별 동작, persistence·재시작
- ANN 인덱스 사용/Recall@k·quantization·memory tier·cold/warm 성능·장시간 부하
- 인증·TLS·JWT/tenant 인가, remote backup·host/AZ 손실·partition·upgrade/reshard

기능 설명과 실행 절차가 제공돼도 실측은 별도 관문입니다. [기능 지도](../feature-map.md)의 E/R 항목은 추가 환경·구현 또는 조사 과제이며 자동 제공으로 해석하지 않습니다. 회사 리소스·credential·사용자 데이터에는 접근하지 않았습니다.

## 추가 실습 검증 기록

2026-12-15 · WSL2 · `run.py qd`

- [08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?](../lessons/08-placement-and-transfer.md)

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)
