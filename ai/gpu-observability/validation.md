# 작성·검증 범위

[시작](README.md) · [출처](references.md)

작성일: **2026-12-05 (Asia/Seoul)**.

## 제공한 것

- 14모듈·28주·336시간 선택 커리큘럼과 12–18시간 기본 LAB 경로.
- 하드웨어·호스트·runtime·서버·사용자 관측 지도와 지표 계약.
- CLI·Prometheus 설정·PromQL·알림·PyTorch/Nsight 예시.
- 수동 LAB 8개, LLM/임베딩 별도 실험, 장애 대응·분산/공유 관측·평가·보고서.
- 기존 AI·관측·운영·루트 안내에서의 진입 링크.

## 문서 검토와 실제 실행의 구분

공식 문서로 metric 의미·도구 역할·대표 옵션·알려진 제약을 확인했습니다. 변경 문서 17개의 내부 링크 280개를 기존 저장소 tree와 새 문서 목록에 대조해 누락 대상이 없음을 확인했습니다. Markdown 코드 블록의 열림/닫힘, 14개 모듈·8개 LAB 번호, 14 × 2 × 12 = 336시간 계산도 정적으로 확인했습니다. 외부 URL은 공식 자료 조사에 사용했으며 링크 상태를 지속 보장하는 검사는 아닙니다.

**GPU·모델 서버·DCGM·Prometheus/Grafana·Kubernetes·profiler는 이번 작성에서 실행하지 않았습니다.** GPU 측정값이나 benchmark를 생성하지 않았습니다. 코드 블록은 실행 결과가 아닌 예시이며 PromQL/rule의 실제 버전 호환성·alert 전달·GPU/모델별 가용성은 실습 환경에서 검증해야 합니다.

설치기/Compose·모델 weight·입력 fixture·load generator·Grafana dashboard JSON·자동 테스트는 제공하지 않습니다. 필요한 도구/서버는 [환경](environment.md)과 공식 출처로 준비하고, 수동 실습마다 원장과 정답을 먼저 작성합니다.

## 학습자가 추가할 실측 기록

| 항목 | 현재 상태 | 실행 뒤 남길 증거 |
| --- | --- | --- |
| 정상 LLM/embedding 요청·품질 | 미실측 | 버전·입력·응답/차원·정답 비교 |
| CLI/DCGM·raw metrics | 미실측 | GPU UUID·field 단위/type·지원/누락 |
| Prometheus/Grafana·쿼리/rule | 미실측 | promtool 검사·target·질의·화면·알림 수신/복귀 |
| 제한된 부하·OOM/queue·복구 | 미실측 | 기준선/사건/복구의 같은 조건 비교 |
| PyTorch/Nsight·관측 overhead | 미실측 | profiler on/off 비교·trace·원인 구별 |
| Kubernetes/MIG/공유·다중 GPU | 추가 환경 필요 | entity 귀속·topology·rank/replica·한계 |

문서 완성과 실습 환경 구축, 제품 실행 검증, 운영 준비 완료를 각각 다른 상태로 기록합니다.
