# 실행 검증 범위

[코스 홈](../README.md)

2026-12-06에 클라우드 컨테이너(Ubuntu 24.04, Docker 29.9, cgroup v1)에서 확인한 범위입니다.

| LAB | 상태 | 확인한 내용 |
| --- | --- | --- |
| 00 비용 계산 | 실행함 | 출력이 강의 본문과 같음 |
| 01 EKS GPU 노드 | 실행 못 함 | AWS 계정 없음. `run.sh`는 `bash -n` 통과. 매니페스트는 튜토리얼의 Auto Mode 클러스터·NodePool 형식을 따르고 인스턴스만 g6.xlarge로 바꿈 |
| 01 GPU Operator (읽기) | 해당 없음 | 튜토리얼 절차 요약 |
| 02 가짜 vLLM | 실행함 | `/v1/models`, `/v1/completions`, `/metrics`의 `vllm:*` 지표 |
| 02 k6 포화점 | 실행함 | `grafana/k6` 컨테이너, 2→12 RPS. 10~12 RPS에서 waiting 0 → 11, 평균 지연 0.72 → 0.82초 (본문 표) |
| 02 KEDA용 PromQL | 실행함 | `prom/prometheus:v3.5.0`로 가짜 vLLM을 수집해 두 쿼리를 실행. 14 RPS에서 대기열 합 47, p95 4.67초 |
| 02 KEDA on kind | 실행 못 함 | 이 환경은 kind가 cgroup v1에서 동작하지 않고, KEDA 이미지(ghcr.io)의 레이어 다운로드가 차단됨. k3s로 대체 시도도 레지스트리 인증서 문제로 중단. ScaledObject 필드는 KEDA 문서와 튜토리얼 예시 기준 |
| 02 EKS + 실제 vLLM | 실행 못 함 | AWS 계정 없음 |
| 03 Dynamo KV 라우팅 | 실행 못 함 | AWS 계정 없음. `run.sh`는 `bash -n` 통과, `tune`의 sed는 원본 매니페스트 사본에서 값이 바뀌는 것 확인. 수치는 튜토리얼 실측 인용 |
| aws-lab.sh | 일부 실행 | `tut_get`, `lab_start`, `lab_cost` 동작 확인. AWS 호출 함수는 미실행 |

같은 날 공통 러너(`python3 scripts/lab_run.py ai-inference/cloud-gpu-serving`)로 00 계산과 02의 5-1 포화점(가짜 vLLM + `grafana/k6:2.4.0`)을 다시 실행해 통과했습니다. EKS·Dynamo 블록은 `paid tier=gpu`, kind 블록은 `skip` 마커로 러너에서 제외합니다.

직접 실행할 때 기록해 둘 것: kind·KEDA·Prometheus 차트 버전, 포화점 RPS와 그때의 waiting, (AWS) 실제 걸린 시간과 `lab_cost` 값, A/B 결과 파일.
