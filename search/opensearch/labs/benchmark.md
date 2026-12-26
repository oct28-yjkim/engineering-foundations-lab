# OpenSearch 벤치마크 재현 LAB — OpenSearch Benchmark와 로컬 워크로드

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 색인과 검색 부하 → 처리량과 상위 지연 분위수

1. **Skydive에 요청** “이 문서에서 ‘색인과 검색 부하’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **처리량과 상위 지연 분위수**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[OpenSearch 코스](../README.md) · [벤치마크 지도](../../../databases/benchmarks/README.md) · [결과 읽는 법과 함정](../../../databases/benchmarks/reading-results.md) · [공식 문서: OpenSearch Benchmark](https://docs.opensearch.org/latest/benchmark/)

| 칸 | 내용 |
| --- | --- |
| 목적 | OpenSearch Benchmark로 로컬 합성 로그 워크로드의 인덱싱 처리량·검색 지연 시간을 재고 포화 지점을 찾음 |
| 관련 강의 | [02](../lessons/02-write-refresh-durability.md), [05](../lessons/05-operations-snapshot.md) |
| 구조 | [그림 0-1 단일 노드 LAB 환경](../lessons/00-overview-first-search.md#2-구조) + 같은 호스트의 OSB 프로세스 |
| 제약 | 측정기와 대상이 같은 호스트라 서로 자원을 다툼. 절대값이 아니라 조건 간 비교만 의미 있음. 비용 없음, 약 10분 |

**한 줄 요약:** OpenSearch의 공식 측정 도구는 **OpenSearch Benchmark(OSB)**입니다. 인덱스 매핑·문서 코퍼스·작업 일정을 묶은 **워크로드**를 실행하고 처리량, latency, service time을 보고합니다. 공식 워크로드(`http_logs`, `nyc_taxis`, `big5` 등)는 데이터를 내려받아야 하므로, 이 LAB은 같은 구조의 **작은 로컬 워크로드**(합성 웹 로그 20만 건)를 만들어 인덱싱 처리량과 검색 지연을 재고, 목표 처리량을 넘겼을 때 latency와 service time이 갈라지는 것을 확인합니다.

이 LAB을 마치면:

- OSB 워크로드 파일(`workload.json`, `index.json`, 코퍼스)의 구조를 읽고 직접 만듭니다.
- `--pipeline=benchmark-only`로 이미 떠 있는 클러스터를 측정합니다.
- latency(대기 포함)와 service time(서버 처리)의 차이로 포화를 진단합니다.
- 공식 워크로드를 같은 명령으로 돌리는 방법을 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 워크로드 | 시험 세트 | 인덱스 정의 + 문서 코퍼스 + 작업(schedule) 목록 |
| 코퍼스 | 시험용 자료 묶음 | 한 줄에 JSON 문서 하나인 파일 |
| `benchmark-only` | 이미 있는 교실에서 시험 | OSB가 클러스터를 설치하지 않고 주어진 주소만 측정 |
| `target-throughput` | 문제를 내는 속도 | 초당 요청 수. 이 속도로 일정하게 보냄 |
| service time | 학생이 푸는 시간 | 요청을 보내고 응답을 받기까지 |
| latency | 문제를 받기로 한 시각부터 답까지 | service time + 예정 시각보다 늦게 보낸 대기 시간 |

## 2. 워크로드 구조

[logs-lab](bench/logs-lab/workload.json) 워크로드(공식 `http_logs`를 줄인 모양):

| 파일 | 내용 |
| --- | --- |
| [index.json](bench/logs-lab/index.json) | 매핑: `@timestamp`(date), `clientip`(ip), `request`(text + keyword), `status`·`size`(integer), `latency_ms`(float). 샤드 1·복제본 0 |
| [workload.json](bench/logs-lab/workload.json) | 코퍼스 정의 + schedule: 인덱스 재생성 → bulk 인덱싱(2 클라이언트, 5,000건씩) → refresh → force-merge → 검색 5종 |
| `documents.json` | [gen_docs.py](bench/gen_docs.py)가 만드는 20만 건(약 28MB). 저장소에는 넣지 않음 |

검색 작업 5종은 각각 워밍업 100회(집계는 20회) 뒤 300회(100회)를 목표 처리량으로 보냅니다.

| 작업 | 쿼리 | 시험하는 것 |
| --- | --- | --- |
| `match-all` | 전체 | 상위 10건 반환 비용의 바닥값 |
| `term-status-500` | `status = 500` | 정수 필드 정확 일치 |
| `range-latency` | `latency_ms >= 100` | 수치 범위(BKD 트리) |
| `hourly-histogram` | 시간별 버킷 + p99 집계 | doc values 집계 |
| `match-request` | `request`에 "orders" | 전문 검색(역인덱스, BM25) |

## 3. LAB

### LAB 1. 준비

```bash
docker compose -f search/opensearch/compose.yaml up -d --wait
curl -s --noproxy '*' http://127.0.0.1:19200 | grep '"number"'
python3 -m venv ~/osb-venv && source ~/osb-venv/bin/activate
pip install opensearch-benchmark
opensearch-benchmark --version
cd ~/engineering-foundations-lab/search/opensearch/labs/bench
python3 gen_docs.py 200000 > logs-lab/documents.json
```

예상 출력:

```text
    "number" : "3.9.0",
opensearch-benchmark 2.5.0
document-count=200000 uncompressed-bytes=28272855
```

문서 수나 생성 규칙을 바꾸면 마지막 줄의 두 값을 `--workload-params="document_count:...,uncompressed_bytes:..."`로 넘깁니다.

> 이 저장소 작성 환경은 컨테이너의 `memlock`·`nofile` ulimit 설정이 막혀 있어 Compose 대신 같은 이미지·메모리(힙 512MB, 컨테이너 2GB, CPU 2개)로 `docker run`해서 쟀습니다. 일반 리눅스·WSL2 호스트에서는 위 Compose 명령을 씁니다.

### LAB 2. 기본 실행 (검색 목표 50 ops/s)

```bash
export NO_PROXY="127.0.0.1,localhost${NO_PROXY:+,$NO_PROXY}"
opensearch-benchmark run --pipeline=benchmark-only --target-hosts=127.0.0.1:19200 \
  --workload-path=$PWD/logs-lab --results-file=$HOME/osb-50.md --kill-running-processes
grep -E "Median Throughput|50th percentile latency|99th percentile latency|50th percentile service time" ~/osb-50.md
```

약 2분 걸립니다. 결과 요약(이 저장소 작성 환경):

| 작업 | 처리량 | latency p50 | latency p99 | service time p50 | service time p99 |
| --- | --- | --- | --- | --- | --- |
| index-append | 28,041 docs/s | 128ms(bulk 1회) | — | 128ms | — |
| match-all | 50.0 ops/s | 4.83ms | 9.24ms | 4.00ms | 6.76ms |
| term-status-500 | 50.0 ops/s | 4.36ms | 6.41ms | 3.50ms | 5.40ms |
| range-latency | 50.0 ops/s | 4.25ms | 5.77ms | 3.41ms | 4.47ms |
| hourly-histogram | 5.0 ops/s | 6.94ms | 11.71ms | 5.84ms | 10.94ms |
| match-request | 49.9 ops/s | 4.18ms | 11.48ms | 3.25ms | 6.90ms |

같은 결과의 끝부분에 `Store size`(약 18.7MB, force-merge 후 세그먼트 1개), `Cumulative merge time`, `refresh time`도 나옵니다. 28MB JSON이 18.7MB 인덱스가 됐습니다.

**목표 처리량이 여유 있을 때 latency ≈ service time + 1ms 안팎**입니다(클라이언트 측 스케줄링·직렬화).

### LAB 3. 목표 처리량을 능력보다 높이면

```bash
opensearch-benchmark run --pipeline=benchmark-only --target-hosts=127.0.0.1:19200 \
  --workload-path=$PWD/logs-lab --workload-params="search_tps:2000,agg_tps:200" \
  --results-file=$HOME/osb-2000.md --kill-running-processes
grep -E "Median Throughput|50th percentile latency|99th percentile latency|50th percentile service time|99th percentile service time" ~/osb-2000.md |
  grep -E "match-all|range-latency|hourly"
```

```text
|                                              Median Throughput |        match-all |      525.68 |  ops/s |
|                                        50th percentile latency |        match-all |     368.451 |     ms |
|                                        99th percentile latency |        match-all |     551.534 |     ms |
|                                   50th percentile service time |        match-all |     1.52865 |     ms |
|                                   99th percentile service time |        match-all |     2.04759 |     ms |
|                                              Median Throughput |    range-latency |      522.88 |  ops/s |
|                                        50th percentile latency |    range-latency |     344.458 |     ms |
|                                        99th percentile latency |    range-latency |     556.066 |     ms |
|                                   50th percentile service time |    range-latency |     1.65415 |     ms |
|                                   99th percentile service time |    range-latency |     2.12827 |     ms |
|                                              Median Throughput | hourly-histogram |      192.43 |  ops/s |
|                                        50th percentile latency | hourly-histogram |     3.58946 |     ms |
|                                        99th percentile latency | hourly-histogram |     7.36325 |     ms |
|                                   50th percentile service time | hourly-histogram |     2.82621 |     ms |
|                                   99th percentile service time | hourly-histogram |     4.52381 |     ms |
```

읽는 법:

- `match-all`은 2,000을 요청받았지만 **526 ops/s**밖에 못 했습니다. 1 클라이언트가 응답을 기다리며 순서대로 보내므로 1 ÷ 1.5ms ≈ 650이 상한이고, Python 클라이언트 오버헤드를 빼면 526입니다.
- service time은 1.5ms로 오히려 줄었는데(캐시가 뜨거워짐) **latency는 368ms**입니다. 예정 시각에 보내지 못한 요청이 줄을 서 기다린 시간이 latency에 들어갔습니다. service time만 보고하는 도구였다면 "1.5ms로 아주 빠르다"는 잘못된 결론이 나옵니다. 이것이 [coordinated omission](../../../databases/benchmarks/reading-results.md#4-closed-loop와-coordinated-omission)이고, OSB가 두 값을 따로 보고하는 이유입니다([공식 문서: target throughput](https://docs.opensearch.org/latest/benchmark/user-guide/optimizing-benchmarks/target-throughput/)).
- `hourly-histogram`은 목표 200에 192를 달성해 latency ≈ service time입니다. 능력 안의 목표였습니다.

이번 포화의 병목은 서버가 아니라 **클라이언트 1개**입니다. `workload.json`의 `"clients": 1`을 4로 바꿔 다시 재면 처리량이 오르는지, 이번에는 서버 CPU(`docker stats`)가 한도에 닿는지 확인해 보세요.

### LAB 4. 정리

```bash
curl -s --noproxy '*' -X DELETE http://127.0.0.1:19200/logs-lab; echo
rm -f logs-lab/documents.json*
deactivate
```

클러스터는 코스의 다른 LAB에서 쓰므로 그대로 둡니다. 완전히 지우려면 `docker compose -f search/opensearch/compose.yaml down -v`. OSB의 결과·로그는 `~/.benchmark/`에 쌓입니다.

## 4. 공식 경로: 공식 워크로드

이 저장소 작성 환경에서는 워크로드 데이터 다운로드가 막혀 **실행하지 않았습니다.**

```bash
opensearch-benchmark list workloads                         # 공식 워크로드 목록
opensearch-benchmark run --pipeline=benchmark-only --target-hosts=127.0.0.1:19200 \
  --workload=http_logs --test-mode                           # 코퍼스 앞 1,000건만 받는 빠른 확인
opensearch-benchmark run --pipeline=benchmark-only --target-hosts=127.0.0.1:19200 \
  --workload=nyc_taxis --workload-params="number_of_replicas:0"   # 전체 실행(수 GB 다운로드, 수십 분)
```

공식 워크로드 정의는 [opensearch-benchmark-workloads](https://github.com/opensearch-project/opensearch-benchmark-workloads) 저장소에 있고, 이 LAB의 `workload.json`과 같은 형식입니다. 두 결과를 비교하려면 `opensearch-benchmark compare --baseline=<id> --contender=<id>`(실행 ID는 `opensearch-benchmark list test-runs`)를 씁니다.

AWS OpenSearch Service 같은 관리형 도메인도 `--target-hosts`와 `--client-options`(인증)만 바꿔 같은 워크로드로 잴 수 있습니다. 운영 도메인에 실행하면 실제 부하가 걸리므로 별도 도메인에서 합니다.

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 합성 로그 20만 건 | 실제 로그보다 작고 단순(필드 6개). 결과 숫자를 공식 `http_logs` 결과와 비교 불가 |
| 복제본 0, 단일 노드 | 복제·샤드 분산 비용 없음 |
| 측정 클라이언트 1개, 같은 호스트 | LAB 3처럼 클라이언트가 먼저 포화될 수 있음 |
| force-merge로 세그먼트 1개 | 실제 운영(세그먼트 여러 개, 계속 인덱싱 중)보다 검색이 유리 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `No Internet connection detected` 경고 | 로컬 워크로드는 상관없음. 공식 워크로드는 다운로드 불가 |
| `Could not connect to 127.0.0.1:19200` | 클러스터가 떠 있는지, 프록시 환경이면 `NO_PROXY`에 127.0.0.1 |
| `Did you mean 'run'?` | OSB 2.x는 `execute-test` 대신 `run` |
| 문서 수 불일치 오류 | `gen_docs.py` 출력의 `document-count`·`uncompressed-bytes`를 `--workload-params`로 전달 |
| 결과 표가 화면에 안 보임 | `--results-file`로 파일에 저장해 읽기 |

## 7. 확인 문제

1. LAB 3에서 service time p50은 1.5ms, latency p50은 368ms입니다. 사용자가 체감하는 값은 어느 쪽이고 왜인가요?
2. `match-all`이 2,000 목표에서 526 ops/s에 멈춘 원인이 서버인지 클라이언트인지 어떻게 가리나요?
3. 공식 `nyc_taxis` 결과와 이 LAB 결과를 비교할 수 없는 이유 세 가지는?

<details>
<summary>답</summary>

1. latency. 요청이 도착해야 할 시점부터 응답까지가 사용자의 대기이며, 서버가 처리하기 전 줄 선 시간도 포함됩니다.
2. 클라이언트 수를 늘려 처리량이 오르면 클라이언트 병목, 그대로이면서 서버 CPU가 한도면 서버 병목입니다. service time이 낮게 유지된 것 자체가 서버에 여유가 있었다는 단서입니다.
3. 데이터(크기·필드·분포)가 다르고, 쿼리가 다르며, 클러스터 구성(노드·샤드·복제본·하드웨어)이 다릅니다.

</details>
