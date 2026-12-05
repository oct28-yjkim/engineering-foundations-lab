# GPU 관측 LAB — 모델 서빙·임베딩의 성능과 장애를 증거로 설명하기

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[AI 경로](../README.md) · [관측 경로](../../observability/README.md) · [공통 LAB 규격](../../operations/lab-contract.md)

GPU가 바쁜지 보는 데서 시작해 **사용자가 느끼는 지연 → 서버 대기열 → CPU·GPU·메모리 → 커널·통신**으로 원인을 좁히는 과정입니다. 모델 서빙, LLM 생성, 온라인 임베딩, 대량 문서 임베딩을 함께 다룹니다. GPU 사용률을 높이는 것 자체보다 **정확성·품질·지연 목표를 만족하는 처리량과 비용**을 개선하는 것이 목표입니다.

## 학습 경로와 준비 수준

- **기본 LAB: 약 12–18시간.** 정상 요청·관측 기준선을 만든 뒤 수집 누락과 부하/입력 문제 중 서로 다른 사건 두 개를 진단·복구합니다. 심화 과정 전체가 선수 조건은 아닙니다.
- **심화: 14모듈 × 2주 × 주 12시간 = 28주·336시간.** 마지막 2주에 미니 캡스톤을 포함합니다. 기존 ML→DL→LLM 64주에 자동 합산하지 않는 선택 트랙입니다.
- **선수 지식:** Linux 프로세스·HTTP·Python 기초, 모델의 입력/출력·batch 개념. CUDA 커널 작성, Kubernetes, LLM 학습 경험은 시작 조건이 아닙니다.
- **기본 대상:** Linux의 단일 NVIDIA GPU, LLM은 vLLM, 임베딩은 Text Embeddings Inference(TEI). 일반 모델은 Triton Inference Server 또는 직접 작성한 PyTorch API로 확장합니다.
- **GPU가 없을 때:** 구조 설계·지표 계약·PromQL 읽기·공식 기록 분석은 가능하지만 GPU 실측 이수로 표시하지 않습니다. 다중 GPU·MIG·Kubernetes·AMD는 별도 환경의 확장 과제입니다.

## 문서 지도

| 순서 | 문서 | 결과물 |
| --- | --- | --- |
| 1 | [커리큘럼](curriculum.md) | 14모듈의 개념·실습·통과 기준 |
| 2 | [환경과 최초 수집](environment.md) | 버전/장치 원장, CLI 기록, 수집 경로 |
| 3 | [지표 사전](metrics.md) | 단위·범위·분모·오해·실제 노출 여부 |
| 4 | [대시보드·PromQL·알림](dashboards.md) | 서비스/GPU 화면, 쿼리, SLO 설계 |
| 5 | [기본·확장 LAB](labs/README.md) | 정상 관측부터 부하·임베딩·복구까지 8개 실습 |
| 6 | [메모리·프로파일링 심화](profiling.md) | CPU/GPU 타임라인, allocator와 kernel 분석 |
| 7 | [클러스터·다중 GPU](distributed.md) | GPU/Pod 귀속, MIG·공유·통신·확장 해석 |
| 8 | [운영 진단](operations.md) | 증상→경쟁 가설→구별 증거→복구 표 |
| 9 | [평가·캡스톤](assessment.md) | 단계별 이수 관문, 재현 가능한 비교 보고서 |
| 10 | [공식 출처·소스 탐색](references.md) | 조사 범위, 버전 변경 시 재검증할 지점 |
| 11 | [실험 보고서](templates/experiment-report.md) · [검증 범위](validation.md) | 예상·실측·미확정의 분리 |

## 무엇을 어디에서 관측하나?

```mermaid
flowchart LR
    C[클라이언트: 요청·TTFT·완료·오류] --> A[API·대기열·tokenizer]
    A --> R[모델 runtime: batch·KV cache·allocator]
    R --> G[GPU: 연산·VRAM·대역폭·전력]
    A --> T[애플리케이션 metrics·trace·log]
    R --> T
    G --> D[DCGM Exporter]
    H[호스트 CPU·RAM·디스크·네트워크] --> N[Node Exporter]
    T --> P[Prometheus / trace·log 저장소]
    D --> P
    N --> P
    P --> F[Grafana: 동일 시간대·대상 비교]
    P --> Q[알림 규칙·Alertmanager]
```

위 그림은 학습용 구성도입니다. Prometheus는 지표를 수집하며, trace/log는 별도 수집·저장 구성이 필요합니다. GPU 장치 지표만으로 요청별 지연이나 임베딩 의미 품질을 알 수 없으므로 서버·클라이언트 계측을 함께 둡니다. NVIDIA의 [GPU telemetry 안내](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/about-telemetry.html)와 모델별 [공식 출처](references.md)를 연결합니다.

## 이 트랙에서 제공하는 범위

커리큘럼, 수동 실습 절차, CLI/PromQL 예제, 대시보드 설계, 장애 대응표와 평가 양식을 제공합니다. 자동 설치기·Compose·Grafana JSON·부하 생성 프로그램·GPU 실행 결과는 포함하지 않습니다. 문서의 코드 블록은 준비된 실습 환경에서 검토해 실행하는 예시입니다.

먼저 [환경](environment.md)을 준비하고 [LAB 0–2](labs/README.md)로 기준선을 수집합니다. GPU가 한 장이면 LLM과 TEI를 각각 실행하고 같은 시간에 두 서버를 올리는 실험은 나중에 별도로 합니다. 실제 실행 상태와 조사 상태는 [검증 범위](validation.md)에 구분합니다.
