# 실행형 GPU LAB — 부하 생성부터 관측·복구까지

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 응답이 느려진 구간과 GPU 활동을 같은 시간축에서 연결합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 첫 토큰 지연, 메모리, 사용률, 표본 간격을 함께 봅니다. 작동하는 서버와 측정 도구가 필요합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[트랙 시작](../README.md) · [플랫폼별 가능/제약](../platforms.md) · [검증 이력](../validation.md)

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

**처음이면 00 → 01 → 02 → 03 → 04 → 05 → 06 → 07 → 08 순서로 진행합니다.** 각 문서의 맨 위에 이전/다음 링크가 있습니다. 07의 GPU profiler가 현재 환경에서 안 되면 실패 증거를 남기고 08로 갑니다. 지원하지 않는 MIG를 성공 단계로 요구하지 않습니다.

| 순서 | 따라갈 문서 | 완료할 증거 |
| --- | --- | --- |
| 00 | [환경·버전·GPU 접근](00-prepare.md) | 실측 환경 원장·CUDA 정상 확인 |
| 01 | [유휴·VRAM 할당·종료](01-baseline.md) | 메모리 점유와 연산 활동 구분 |
| 02 | [CUDA 연산·복사·CPU 공급 지연](02-cuda-load.md) | 직접 만든 부하의 GPU 패턴과 원복 |
| 03 | [임베딩 CPU/GPU·batch·길이](03-embedding.md) | 실제 벡터 검산·texts/token 처리량 |
| 04 | [vLLM·TEI HTTP 부하](04-serving.md) | 동시성·stream·queue·TTFT·batch 비교 |
| 05 | [DCGM·Prometheus·Grafana](05-metrics.md) | 같은 부하를 CLI→시계열→화면으로 추적 |
| 06 | [GPU 공유·분할 경계](06-sharing.md) | 두 CUDA process 비교·MIG/MPS 지원 구별 |
| 07 | [짧은 profiler와 지원 검증](07-profiling.md) | 실제 kernel trace 또는 미수집 증거 |
| 08 | [사건·복구·보고서](08-recovery.md) | 수집 단절·입력 거부와 같은 입력 재검산 |

## 공통 실행 방법과 준비물

`source ai-inference/gpu-observability/labs/env.sh`가 00의 공통 환경 변수를 같은 값으로 설정하고 `lab_up`(GPU·venv 확인)·`lab_check`(3초 CUDA 부하)·`lab_down`(gpu-lab-* 컨테이너 정리)을 줍니다. GPU 호스트에서 `python3 scripts/lab_run.py ai-inference/gpu-observability --include-paid`는 한 터미널로 되는 블록만 차례로 실행하고, 다른 터미널이 필요한 관측·서버 블록은 건너뜁니다([LAB 표준](../../../foundations/lab-standard.md)).

명령은 **WSL Ubuntu 또는 native Linux Bash**, 작업 디렉터리는 저장소의 `ai-inference/gpu-observability`입니다. [00](00-prepare.md)에서 `PY`, `HF_HOME`, `LAB_RESULTS`, 모델 revision을 설정합니다. Windows native 명령과 배포판 차이는 [플랫폼 표](../platforms.md)를 봅니다.

기본은 단일 NVIDIA GPU·Python 3.12, Docker GPU runtime은 TEI/DCGM 단계에 사용합니다. RTX 3050 6GB에서는 LLM과 TEI를 순서대로 실행합니다. 다운로드·설치 시간은 기본 LAB 12–18시간에 포함하지 않습니다. [14모듈 심화](../curriculum.md)를 먼저 모두 끝낼 필요는 없습니다.

각 실습은 **정상 출력 → 원리 예측 → 관측 시작 → 제한된 부하 → 제약/사건 → 같은 입력 복구**를 따릅니다. 예측한 GPU 그래프는 실측 증거로 쓰지 않습니다. 30초 smoke 뒤의 성능 결론은 반복·충분한 표본을 확보한 후 작성합니다.

## 제공 실행 파일

| 파일 | 만드는 작업 / 읽는 신호 |
| --- | --- |
| [gpu_load.py](../scripts/gpu_load.py) | CUDA 행렬곱·VRAM hold·H2D copy·주입 지연·선택 짧은 trace |
| [embed_load.py](../scripts/embed_load.py) | 실제 MiniLM 임베딩, CPU/GPU·batch·입력 길이, 출력 순서/차원/norm 검산 |
| [http_load.py](../scripts/http_load.py) | vLLM SSE/non-stream·TEI, bounded closed-loop 동시성·요청 상한·오류 중단 |
| [observe.py](../scripts/observe.py) | UTC 기준 nvidia-smi + optional raw /metrics, N/A·오류 보존 |
| [Prometheus 설정](../monitoring/prometheus.yml) · [Grafana dashboard](../monitoring/dashboards/gpu-lab.json) | GPU 기본 field와 모델 서버 지표의 동시 시각화 |
| [client tests](../tests/test_http_load.py) | fake local server로 오류/stream/성공 집계/상한 검증; GPU 성능 시험 아님 |

실행 예제 전체를 복사하기 전에 각 문서의 prerequisites·중단·정리를 읽습니다. 시스템 driver 변경·cloud 생성·MIG 재구성은 자동화하지 않습니다.

## 기존 L0–L7 자료와 심화 연결

이전의 [L0–L7 개념·사건 카드](concept-cards.md)는 보존했습니다. 실행 순서는 위 00–08이 기준이고, 기존 카드는 가설·변수·평가를 심화할 때 읽습니다.

| 기존 카드 | 실행 문서 |
| --- | --- |
| L0 장치 지도 / L1 기준선 | 00–04 |
| L2 수집 누락 | 05·08 |
| L3 LLM / L4 임베딩 | 03–04 |
| L5 앞단 병목 | 02 |
| L6 메모리·profiler | 01·07 |
| L7 캡스톤/분산 | 06·08 + [분산 과제](../distributed.md) |

완료 후 [보고서](../templates/experiment-report.md) → [평가표](../assessment.md) → [커리큘럼](../curriculum.md)으로 이어갑니다.
