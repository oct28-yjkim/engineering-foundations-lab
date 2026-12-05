# GPU 모니터링 커리큘럼

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[시작](README.md) · [실습](labs/README.md) · [평가](assessment.md) · [공식 자료](references.md)

**14모듈·28주·336시간**의 독립 선택 트랙입니다. 모듈당 개념/공식 문서 6h + 실습/관측 10h + 진단/원복 4h + 기록/리뷰 4h = 24h를 배정합니다. 기본 LAB은 별도로 먼저 시작할 수 있고, 그 결과물을 이후 모듈에서 깊게 분석합니다.

표의 `D`는 조사·설계, `G`는 직접 준비한 단일 GPU 실측, `E`는 다중 GPU·클러스터 등 추가 환경입니다. 실행 코드가 모두 제공된다는 표기가 아닙니다. 문서만 읽은 모듈은 조사 완료로, 실행하지 않은 항목은 미실측으로 남깁니다.

## 실행 LAB에서 심화로 연결

먼저 [00–08 순차 실습](labs/README.md)을 실행하고, 설명이 필요한 지점에서 다음 모듈로 확장합니다.

| 모듈 | 실행 시작점 |
| --- | --- |
| M01–02 | [00 환경](labs/00-prepare.md) · [01 기준선](labs/01-baseline.md) · [02 CUDA 부하](labs/02-cuda-load.md) |
| M03–04 | [05 수집·대시보드](labs/05-metrics.md) |
| M05 | [01 VRAM](labs/01-baseline.md) · [07 allocator/profiler](labs/07-profiling.md) |
| M06–07 | [03 임베딩](labs/03-embedding.md) · [04 서빙 부하](labs/04-serving.md) |
| M08 | [02 CPU 공급 지연](labs/02-cuda-load.md) |
| M09–10 | [07 profiler](labs/07-profiling.md) |
| M11–12 | [06 공유·분할](labs/06-sharing.md) · [분산 확장](distributed.md) |
| M13–14 | [08 사건·복구](labs/08-recovery.md) · [평가](assessment.md) |

## 전체 모듈

| 모듈·주차 | 핵심 질문과 개념 | 실습·산출물·통과 기준 |
| --- | --- | --- |
| GPU-M01 · 1–2 | 모니터링과 프로파일링은 어떤 질문에 답하는가? 서비스→runtime→GPU→호스트, metrics/logs/traces, RED·USE, online/batch | `D/G` 요청 흐름과 5계층 관측 지도를 작성하고 정상 모델 출력 확인. 서비스가 느려도 GPU가 한가할 수 있는 경로 3개 설명 |
| GPU-M02 · 3–4 | GPU는 무엇을 병렬 실행하는가? SM·warp·kernel·stream, host/device 메모리, 비동기 실행·H2D/D2H | `G` nvidia-smi snapshot·1초 CSV·프로세스 목록 수집. GPU busy·VRAM 점유·메모리 활동의 차이를 실제 화면으로 설명 |
| GPU-M03 · 5–6 | 지표는 어떻게 수집·보관되는가? NVML/DCGM→exporter→Prometheus→Grafana, gauge/counter/histogram, scrape와 장치 수집 주기 | `G` exporter와 모델 서버를 별도 target으로 등록. raw /metrics와 Prometheus 값을 대조하고 수집 누락을 0과 구별 |
| GPU-M04 · 7–8 | 지표로 답할 수 있는 범위는? 단위·label·UUID·reset·histogram bucket·cardinality | `D/G` 지표 계약 15개와 6개 PromQL 작성. 여러 replica p95를 평균하지 않고 버킷으로 집계. 이름 변경/미지원 지표 하나를 추적 |
| GPU-M05 · 9–10 | VRAM은 누가 쓰는가? weights·activation·workspace·KV·allocator cache·CUDA context, allocated/reserved, OOM 층 | `G` 모델 로드 전후·warmup·반복 요청의 메모리 비교. 캐시 유지와 증가 추세를 구분하고 host OOM/CUDA OOM 증거를 분리 |
| GPU-M06 · 11–12 | LLM 지연의 어느 구간이 늘었는가? admission·queue·prefill·decode, TTFT·ITL·TPOT·E2E, continuous batching·prefix cache | `G` 입력 길이/출력 길이/동시성 각각 한 변수만 변경. client와 vLLM 지연·KV·waiting·token/s를 연결한 보고서 |
| GPU-M07 · 13–14 | 임베딩의 작업 단위는 무엇인가? request/text/chunk/token·batch, padding·length bucketing, pooling·normalize·전송·색인 | `G` TEI에서 batch 크기와 길이 분포 비교. requests/s와 texts/s를 따로 계산하고 차원·순서·유한값·검색 품질 검산 |
| GPU-M08 · 15–16 | 낮은 GPU 활동은 GPU 부족인가? tokenizer·CPU throttling·worker·I/O·네트워크·load generator·H2D | `G` CPU/입력 공급 지연과 GPU 포화를 구분. host 지표와 trace에서 GPU 이전의 공백을 찾고 변경 하나로 재검증 |
| GPU-M09 · 17–18 | 어느 연산이 시간을 쓰는가? PyTorch Profiler·NVTX·Nsight Systems, 동기화·kernel launch·overlap | `G` 한 요청 경로를 짧게 프로파일링하고 CPU·copy·compute 3구간 표시. profiler 없는 baseline과 관측 비용 비교 |
| GPU-M10 · 19–20 | 커널의 한계는 연산인가 대역폭인가? Nsight Compute·roofline·occupancy·tensor activity·fusion·dtype | `G/E` 병목 후보 kernel 한 개 분석. 최적화 전후 같은 작업량·정확성·비프로파일 성능 비교; 높은 occupancy만으로 우수성 판단 금지 |
| GPU-M11 · 21–22 | GPU 지표는 어느 workload의 것인가? Docker device 노출·Kubernetes device plugin·PodResources·MIG·time-slicing·MPS | `D/E` GPU UUID→node→Pod/컨테이너 매핑과 공유 경계 작성. 장치 지표 중복 합산 및 잘못된 사용자 귀속 반례 제시 |
| GPU-M12 · 23–24 | GPU를 늘렸는데 왜 느린가? replica·TP/PP·NCCL·PCIe/NVLink·NIC/RDMA·NUMA·straggler | `D/E` 장치별 타임라인·topology·통신/연산 비율 비교. 총 throughput과 GPU당 throughput, 한 replica의 GPU 수를 함께 보고 |
| GPU-M13 · 25–26 | 무엇을 언제 알릴 것인가? SLI/SLO·goodput·오류 예산·no-data·capacity·cold start·비용/에너지 | `D/G` 서비스/하드웨어/수집 알림과 runbook 설계. finite 부하 sweep으로 SLO 내 capacity 선정, 확장·축소·복귀 기준 작성 |
| GPU-M14 · 27–28 | 다른 사람이 같은 결론을 얻을 수 있는가? 소스 추적·버전 변경·최소 재현·회복 검증 | `G 또는 D` LLM/임베딩 중 하나의 미니 캡스톤. 기준선·사건 두 개·원인 구별·개선·회귀·한계 제출. 조사형과 실측형 평가를 분리 |

## 1단계: 관측을 설계하고 정상 상태부터 읽기 — M01–04

먼저 “모델 서버가 느리다”를 **누가·어떤 입력에서·어느 구간이·얼마나 느린가**로 바꿉니다. API 200, 출력의 정확성, GPU 활동은 서로 다른 검증입니다.

1. 합성 입력의 길이·batch·모델 revision과 응답 기대 조건을 정합니다.
2. 클라이언트 시작/첫 출력/완료, 서버 접수/queue/실행을 구분해 그립니다.
3. GPU UUID, runtime instance, model revision을 기록하고 연결 가능한 label을 확인합니다.
4. 유휴·모델 로드·warmup·정상 부하의 네 구간을 수집합니다.
5. exporter를 잠시 중지하는 격리 실습으로 no-data와 idle 차이를 확인합니다.

완료 증거는 대시보드 사진만이 아니라 **수집 명령·raw metric·단위·시각·작업량·실제 결과**입니다. [환경](environment.md), [지표 사전](metrics.md), [대시보드](dashboards.md)를 함께 사용합니다.

## 2단계: 모델별 작업과 자원의 관계 — M05–08

LLM은 생성 토큰 수, 임베딩은 입력 text/token 수가 핵심 작업량입니다. 같은 RPS라도 계산량이 다릅니다. 다음 비교는 각각 별도 실험으로 합니다.

| 비교 축 | 고정할 조건 | 관찰할 변화 |
| --- | --- | --- |
| LLM prompt 길이 | 모델·출력 상한·동시성·cache 정책 | TTFT·prefill·KV·입력 token/s |
| LLM 출력 길이 | prompt·동시성·sampling 조건 | E2E·ITL/TPOT·완료율·출력 token/s |
| 임베딩 client batch | 전체 입력 집합·길이 분포·동시성 | requests/s·texts/s·queue·VRAM·p95 |
| 임베딩 길이 분포 | 총 text 수·모델·batch 정책 | token/s·padding 비효율·긴 입력의 tail |
| CPU 전처리 | 입력·GPU·server 설정·요청률 | tokenization·CPU throttling·GPU 공백 |
| 메모리 | 모델·dtype·입력 분포·관측 창 | peak·allocated/reserved·KV·오류 층 |

품질도 비교합니다. 임베딩 모델/dtype/차원 변경은 작은 고정 retrieval 평가집으로 Recall@k 등의 변화를 확인합니다. 생성 설정 변경은 출력 형식·완료 사유·고정 평가 문제를 검산합니다. 성능 향상만으로 품질 보존을 주장하지 않습니다.

## 3단계: 병목 구간에서 내부 구현으로 — M09–10

대시보드는 **언제/어느 서비스**가 달라졌는지 찾고, trace는 **어느 단계**, profiler는 **어느 연산·복사·동기화**인지 찾습니다. 상세 profiler를 계속 켜 두는 것을 운영 모니터링으로 삼지 않습니다.

[프로파일링 문서](profiling.md)의 순서로 타임라인을 확보하고 CPU 공급 부족·GPU 연산·메모리 대역폭·전송·동기화의 경쟁 가설을 좁힙니다. roofline과 occupancy는 원인 후보를 설명하는 도구이며 전체 서비스 성능을 대신하지 않습니다.

## 4단계: 여러 장치와 운영 의사결정 — M11–14

[분산 문서](distributed.md)에서 exclusive GPU, MIG, 공유 GPU의 귀속 단위를 먼저 정합니다. Pod가 두 개라고 GPU가 두 개인 것으로 합산하지 않습니다. LLM replica 하나가 TP로 GPU 여러 장을 쓰는 경우도 별도로 기록합니다.

운영 의사결정은 사용자 SLO·queue·goodput·비용을 같이 봅니다. 낮은 사용률은 낮은 수요일 수도 있고, 높은 사용률은 정상 batch 작업일 수도 있습니다. 알림의 조치와 종료 조건이 없는 고정 임계값 목록을 최종 결과물로 삼지 않습니다.

## 빠른 시작과 심화 분기

- **모델을 운영 중:** 기본 LAB → M03–07 → M08–09 → M13 → 필요한 분산 모듈.
- **처음 학습:** M01–04 → 임베딩 M07로 작은 workload 이해 → M05–06 → 나머지.
- **성능 분석 중심:** M01–05의 관문 통과 후 M08–10 집중.
- **GPU 플랫폼 운영:** M01–04 → M11–13, 서비스 소유자와 M06–07의 SLI 계약 합의.

우회 경로도 [평가 관문](assessment.md)은 생략하지 않습니다. 장비가 없어 수행하지 못한 다중 GPU 실험은 단일 GPU 결과로 대신 인증하지 않습니다.
