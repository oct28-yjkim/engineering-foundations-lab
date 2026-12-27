# GPU 관측 LAB — 모델 서빙·임베딩의 성능과 장애를 증거로 설명하기

<!-- reading:start -->

<a id="read"></a>

## GPU 사용률만으로 응답 지연을 설명할 수 있을까?

**Can GPU utilization explain a slow response?**

**해설 / Reading**　기초 / Basic

한 분간 GPU 사용률이 90%였습니다. 그동안 요청이 몰려 줄이 길어진 경우와 긴 요청 하나가 장치를 쓴 경우는 같은 평균을 만들 수 있습니다.

A one-minute sample shows 90% GPU utilization. A burst of waiting requests and one long-running job can produce the same average.

도착량과 대기열이 지연보다 먼저 증가했는지 같은 시간축에서 확인합니다. 장비에서 측정한 기록과 공통 자동 검사의 범위도 구분하세요.

Align arrivals, queue depth and latency on one timeline. Distinguish a hardware measurement from what the automated runner tested.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

요청 도착량·대기열·지연이 함께 커진 시각을 표시하고 반대 사례를 찾는다.

Find when the queue and latency rose together, then find a counterexample.

[과제 자료 / Exercise material](labs/04-serving.md) · [원리 더 읽기 / Further reading](learning-path.md)

<!-- reading:end -->

[RTX 3050 개별 실행 기록](validation.md)은 해당 장비와 입력에서 확인한 결과입니다. 공통 실행기의 검증 상태와 구분하고 다른 GPU의 처리량은 별도로 측정하세요.

[The RTX 3050 run](validation.md) covers that device and workload. Check the shared runner separately and measure throughput again on other hardware.

---

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › GPU 관측

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[AI 경로](../../ai-models/ai-overview.md) · [관측 경로](../../observability/README.md) · [공통 LAB 규격](../../foundations/lab-contract.md)

GPU가 바쁜지 보는 데서 시작해 **사용자가 느끼는 지연 → 서버 대기열 → CPU·GPU·메모리 → 커널·통신**으로 원인을 좁히는 과정입니다. 모델 서빙, LLM 생성, 온라인 임베딩, 대량 문서 임베딩을 함께 다룹니다. GPU 사용률을 높이는 것 자체보다 **정확성·품질·지연 목표를 만족하는 처리량과 비용**을 개선하는 것이 목표입니다.

## 학습 경로와 준비 수준

- **기본 LAB: 약 12–18시간.** 정상 요청·관측 기준선을 만든 뒤 수집 누락과 부하/입력 문제 중 서로 다른 사건 두 개를 진단·복구합니다. 심화 과정 전체가 선수 조건은 아닙니다.
- **심화: 14모듈 × 2주 × 주 12시간 = 28주·336시간.** 마지막 2주에 미니 캡스톤을 포함합니다. 기존 ML→DL→LLM 64주에 자동 합산하지 않는 선택 트랙입니다.
- **선수 지식:** Linux 프로세스·HTTP·Python 기초, 모델의 입력/출력·batch 개념. CUDA 커널 작성, Kubernetes, LLM 학습 경험은 시작 조건이 아닙니다.
- **기본 대상:** WSL2 Ubuntu 또는 native Linux의 단일 NVIDIA GPU, LLM은 vLLM, 임베딩은 Text Embeddings Inference(TEI). 일반 모델은 Triton Inference Server 또는 직접 작성한 PyTorch API로 확장합니다.
- **GPU가 없을 때:** 구조 설계·지표 계약·PromQL 읽기·공식 기록 분석은 가능하지만 GPU 실측 이수로 표시하지 않습니다. 다중 GPU·MIG·Kubernetes·AMD는 별도 환경의 확장 과제입니다.

## 처음부터 따라가는 실행 순서

**[00 환경 준비](labs/00-prepare.md)부터 시작합니다.** 각 단계에 관측 터미널·부하 실행 명령·결과 검산·중단/복구·이전/다음 링크가 있습니다. [전체 LAB 안내](labs/README.md)와 [Windows·WSL·Ubuntu·Amazon Linux 기능표](platforms.md)를 함께 봅니다.

| 순서 | 따라갈 문서 | 완료할 증거 |
| --- | --- | --- |
| 00 | [환경·버전·GPU 접근](labs/00-prepare.md) | 실측 환경 원장·CUDA 정상 확인 |
| 01 | [유휴·VRAM 할당·종료](labs/01-baseline.md) | 메모리 점유와 연산 활동 구분 |
| 02 | [CUDA 연산·복사·CPU 공급 지연](labs/02-cuda-load.md) | 직접 만든 부하의 GPU 패턴과 원복 |
| 03 | [임베딩 CPU/GPU·batch·길이](labs/03-embedding.md) | 실제 벡터 검산·texts/token 처리량 |
| 04 | [vLLM·TEI HTTP 부하](labs/04-serving.md) | 동시성·stream·queue·TTFT·batch 비교 |
| 05 | [DCGM·Prometheus·Grafana](labs/05-metrics.md) | 같은 부하를 CLI→시계열→화면으로 추적 |
| 06 | [GPU 공유·분할 경계](labs/06-sharing.md) | 두 CUDA process 비교·MIG/MPS 지원 구별 |
| 07 | [짧은 profiler와 지원 검증](labs/07-profiling.md) | 실제 kernel trace 또는 미수집 증거 |
| 08 | [사건·복구·보고서](labs/08-recovery.md) | 수집 단절·입력 거부와 같은 입력 재검산 |

## 개념·심화 문서 지도

| 순서 | 문서 | 결과물 |
| --- | --- | --- |
| 1 | [커리큘럼](curriculum.md) | 14모듈의 개념·실습·통과 기준 |
| 2 | [환경과 최초 수집](environment.md) | 버전/장치 원장, CLI 기록, 수집 경로 |
| 3 | [지표 사전](metrics.md) | 단위·범위·분모·오해·실제 노출 여부 |
| 4 | [대시보드·PromQL·알림](dashboards.md) | 서비스/GPU 화면, 쿼리, SLO 설계 |
| 5 | [기본·확장 LAB](labs/README.md) | 00–08 실행 문서 + 기존 L0–L7 개념 카드 |
| 6 | [메모리·프로파일링 심화](profiling.md) | CPU/GPU 타임라인, allocator와 kernel 분석 |
| 7 | [클러스터·다중 GPU](distributed.md) | GPU/파드 귀속, MIG·공유·통신·확장 해석 |
| 8 | [운영 진단](operations.md) | 증상→경쟁 가설→구별 증거→복구 표 |
| 9 | [평가·캡스톤](assessment.md) | 단계별 이수 관문, 재현 가능한 비교 보고서 |
| 10 | [공식 출처·소스 탐색](references.md) | 조사 범위, 버전 변경 시 재검증할 지점 |
| 11 | [실험 보고서](templates/experiment-report.md) · [검증 범위](validation.md) | 예상·실측·미확정의 분리 |

## 무엇을 어디에서 관측하나?

**그림 0-1. 논리 구조: 요청 경로의 관측 지점과 신호**

```mermaid
flowchart LR
    C["클라이언트: 요청·TTFT·완료·오류"] --> A["API·대기열·tokenizer"]
    A --> R["모델 runtime: batch·KV cache·allocator"]
    R --> G["GPU: 연산·VRAM·대역폭·전력"]
    A --> T["애플리케이션 metrics·trace·log"]
    R --> T
    G --> D["DCGM Exporter"]
    H["호스트 CPU·RAM·디스크·네트워크"] --> N["Node Exporter"]
    T --> P["Prometheus / trace·log 저장소"]
    D --> P
    N --> P
    P --> F["Grafana: 동일 시간대·대상 비교"]
    P --> Q["알림 규칙·Alertmanager"]
```

위 그림은 학습용 구성도입니다. Prometheus는 지표를 수집하며, trace/log는 별도 수집·저장 구성이 필요합니다. GPU 장치 지표만으로 요청별 지연이나 임베딩 의미 품질을 알 수 없으므로 서버·클라이언트 계측을 함께 둡니다. NVIDIA의 [GPU telemetry 안내](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/about-telemetry.html)와 모델별 [공식 출처](references.md)를 연결합니다.

## 이 트랙에서 제공하는 범위

실제 CUDA·임베딩·HTTP 부하 생성기, UTC 관측 스크립트, 고정 모델/서버 실행 명령, Prometheus 설정·Grafana JSON, 진단·복구 절차와 평가 양식을 제공합니다. 시스템 driver 자동 설치기·클러스터 배포·운영용 부하 시험기는 아닙니다. 코드·문서·실제 실행 결과와 제한은 [검증 이력](validation.md)에서 구분합니다.

먼저 [00 환경 준비](labs/00-prepare.md) → [01 기준선](labs/01-baseline.md) → [02 직접 부하](labs/02-cuda-load.md)로 진행합니다. GPU가 한 장이면 LLM과 TEI를 각각 실행하고 같은 시간에 두 서버를 올리는 실험은 나중에 별도로 합니다. 실제 실행 상태와 조사 상태는 [검증 범위](validation.md)에 구분합니다.
