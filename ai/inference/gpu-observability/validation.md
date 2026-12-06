# 제공 코드와 실제 검증 범위

[시작](README.md) · [00–08 실행 순서](labs/README.md) · [플랫폼 지원표](platforms.md) · [공식 출처](references.md)

검증일: **2026-12-05 (Asia/Seoul)**. 최초 문서 작성은 수동 절차 중심이었고, 이번 보강에서는 부하·관측 코드를 추가하고 **현재 Windows + WSL2 Ubuntu + RTX 3050에서 실제 실행**했습니다. [정제 검증 기록 JSON](validation/2026-12-05-wsl.json)에 환경·성공 수·실패·복구 결과를 보존했습니다. 개인 경로·GPU UUID·PID·모델 cache·원본 대량 로그는 저장소에 올리지 않습니다.

## 제공한 것

- README → 학습 안내 → LAB 00–08 → 평가로 이어지는 순차 링크, 각 LAB의 이전/다음 탐색.
- CUDA compute/hold/H2D copy/입력 지연, 실제 MiniLM 임베딩, vLLM/TEI HTTP 부하 생성기.
- UTC 기준 nvidia-smi + raw metrics collector, 시간·batch·동시성·요청 수 상한, 오류 중단.
- 고정 모델 revision·호환 버전·서버 실행 명령, DCGM collector CSV·Prometheus 설정·Grafana 8패널 JSON.
- 공유/분할·profiler 제약과 사건/복구·평가 양식. 기존 L0–L7는 [개념 카드](labs/concept-cards.md)에 보존.
- 14모듈·28주·336시간의 심화 커리큘럼과 기본 LAB 12–18시간 경로.

## 이번 실행 코드로 확인한 것

| 항목 | 실제 확인 | 한계 |
| --- | --- | --- |
| HTTP client 테스트 | 7개 PASS: 요청 상한·warmup 제외·429 중단·HTTP 200의 잘못된 vector 거부·SSE content/usage·미완료 stream 실패·통계/주소 계약 | 로컬 fake server 검증은 GPU 검증과 별개 |
| CUDA 부하 | compute·hold·copy·50ms delay 각각 2초 smoke, CPU↔GPU 및 결과 검산 PASS | 30초/300초 반복 성능 비교 전체를 수행한 것은 아님 |
| 실제 임베딩 | CPU b2, CUDA b2/b8, CUDA b8 긴 입력 각각 2초; 384차원·유한값·norm·단독 encode와 순서 검산 PASS | 검색 relevance·다른 dtype/모델·장시간 품질/성능 미검증 |
| vLLM V1 | Qwen 0.5B, 동시성 2; non-stream 8/8 및 SSE 8/8 성공, 별도 warmup 제외; 출력 “One color is blue.” | token/s·p95의 일반 성능 수치를 주장하지 않음. c4 포화·long prompt 전체 조건은 학습 과제 |
| TEI | 수정한 상한 16에서 b2/b8/긴 입력 b8 각각 6/6 성공; count/384차원/finite/norm 확인 | 이 image/SM86/모델 조합의 smoke |
| TEI validation·복구 | batch 9 → HTTP 413 / Validation, 정상 batch 2로 3/3 성공 | GPU OOM/포화 사건이 아님 |
| collector | GPU JSONL·raw server /metrics 저장, N/A 보존 | sampling 창에서 모든 kernel을 관측하는 도구가 아님 |
| DCGM | 제공 CSV의 GPU_UTIL·FB_USED·FB_FREE·GPU_TEMP·POWER_USAGE·SM_CLOCK 수집 | WSL은 공식 full-passthrough 지원 경로 밖. profiling/ECC/NVLink까지 지원하는 뜻 아님 |
| Prometheus/Grafana | promtool config PASS, GPU query series 존재, Grafana DB health·datasource·8패널 provisioning API 확인 | UI 화면의 수동 시각 점검·모든 server 패널의 장시간 값·Alertmanager 전달은 별도 |
| 수집 단절/회복 | exporter pause → up=0, nvidia-smi 지속 확인, unpause → up=1 | 모델 부하를 동시에 유지하는 전체 사건 시나리오는 학습자가 자신의 창에서 재실행 |
| PyTorch profiler | trace 생성, 실제 GPU kernel event=0을 감지 | GPU kernel profiling 성공으로 표시하지 않음 |

코드/문서 정적 점검은 Python 구문, client 단위 테스트, Bash 예제 구문, 내부 링크 대상, 00–08의 이전/다음 탐색, 14모듈 구조를 포함합니다. 외부 사이트의 지속 가용성을 보장하는 검사는 아닙니다.

## 실제 발견한 TEI 설정 문제와 수정

처음에는 `max-concurrent-requests=4`, `max-client-batch-size=8`로 실행했습니다. batch 2는 성공했으나 batch 8은 서버의 queue `Full(..)` panic과 client `RemoteDisconnected`를 일으켰습니다. 같은 조합에서 두 번 재현했습니다.

`max-concurrent-requests=16`으로 입력 수용 설정을 맞춘 후 **같은 b2/b8/긴 입력 b8**이 모두 성공했습니다. [04의 기본 명령](labs/04-serving.md)은 수정한 설정입니다. 이를 모든 TEI 버전의 일반 제약이나 GPU 메모리 부족으로 단정하지 않습니다. 오류 상태·server log·복구 후 정상 결과를 연결한 사례입니다.

## 앞선 동일 장비의 환경 검증

새 load generator 이전에 같은 장비에서 다음을 별도 확인했습니다. 이번 코드의 결과와 구분해 환경 지원 근거로 사용합니다.

- CUDA Driver API kernel, nvcc 12.6.85로 빌드한 CUDA kernel, Docker CUDA container 내부 실행 성공.
- vLLM 0.8.5 V0/V1 정상 API 응답과 metrics, TEI SM86 1.7.4 임베딩/metrics 성공.
- 일반 CUDA 두 프로세스 동시 실행·각 계산 검산 성공. WSL process GPU memory는 N/A.
- PyTorch allocator fraction 한도 적용 확인. 강한 GPU 분할·SM quota가 아님.
- RTX 3050의 MIG profile 없음. MPS control daemon과 실제 GPU server를 구분했으며 현재 조합의 GPU server 실행은 실패.
- Nsight Systems 2024.5.1 report는 생성되나 GPU kernel activity가 없었고, Nsight Compute 2024.3.2는 장치 오류.
- CUPTI library 경로 수정 후 초기화/device-supported 확인은 성공했지만 실제 GPU kernel profiling은 여전히 실패. 원인은 미확정.

전체 버전·Windows/WSL/Linux/AL2023의 차이는 [플랫폼별 표](platforms.md)를 봅니다. host driver를 바꾸거나 운영 GPU를 reset하지 않았습니다. 검증용 모델 서버와 컨테이너는 종료했습니다. 설치된 toolkit·venv·모델/cache·image는 재사용을 위해 남깁니다.

## 학습자가 별도로 검증할 것

Native Windows의 전체 LAB, native Ubuntu/AL2023, MIG/vGPU/MPS 성공 경로, Kubernetes·다중 GPU·NCCL·AMD, 장시간 포화·OOM·장애 격리·비용·전력 비교는 이 단일 장비 결과로 인증하지 않습니다. 모든 실습의 30초/300초 반복 결과·관측 overhead·SLO·품질은 자신의 조건에서 남깁니다.

`requirements-lab.txt`는 확인한 상위 패키지의 과거 호환 baseline이며 모든 transitive 의존성의 lock이나 최신 production 권장 조합이 아닙니다. `pip freeze`, 모델 SHA, image digest를 자신의 원장에 저장합니다. 설치 변경·드라이버 업데이트 후에는 정상 검산부터 다시 실행합니다.

테스트를 직접 재실행하려면 [00](labs/00-prepare.md) 환경에서:

```bash
"$PY" -m unittest discover -s tests -v
```

문서 완성, 정상 실행, 제한된 smoke, 전체 실습 이수, 운영 준비 완료는 서로 다른 상태입니다.
