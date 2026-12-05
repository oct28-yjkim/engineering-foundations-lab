# llm-d 기본 8회

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[실행 LAB](labs/README.md) · [공통 기록](../serving-common/report-template.md)

| 회차·시간 | 개념 | 실습·통과 기준 |
| --- | --- | --- |
| D01·3h | Kubernetes·CRD·Helm·standalone | 전용 cluster 설치, 2 simulator·router Ready, API 성공 |
| D02·2h | backend 직접 호출과 router 경유 | 같은 입력·SSE/usage 비교, 각 hop 설명 |
| D03·2h | InferencePool selector·endpoint | label·targetPort·EPP Service 대조, metrics에서 실제 선택 관측 |
| D04·3h | replica·request scheduling | 2→1→2 replica, 분포/오류·새 요청 회복, Pod 배치와 요청 선택 구분 |
| D05·3h | random vs prefix/load aware | plugin values 변경·render·rollout, 동일 입력과 모델별 한계 기록 |
| D06·2h | 관측·오류 층 | router/backend metrics·events·log, HTTP와 model 오류 분리 |
| D07·3h | 장애·복구 | 잘못된 selector와 backend 0개 사건, 동일 workload로 원복 검증 |
| D08·2h | artifact·upgrade·cleanup | Helm values/version 보존, rollback·자원 정리, 보고서 |

**기본 완료:** 실제 router를 경유한 정상 요청·streaming, backend 분포 관측, plugin 변경 1건, 사건 2건의 증거/원복, InferencePool과 EPP 내부 함수 추적. simulator 결과에는 반드시 합성이라고 표시합니다.

다음 단계는 [GPT-2 실모델 배포](gpt2.md)입니다. 기본 simulator 이수와 GPU inference 이수는 별도입니다. P/D 분리·정확한 KV events·tiered cache·autoscaling·외부 Gateway는 [심화](advanced.md)에서 자원·backend 조건을 확인한 뒤 수행합니다.
