# 8회 스터디 계획

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[시작](README.md) · [실행 절차](labs/README.md) · [완료 기준](assessment.md)

회당 설명 20~30분 → 결과 예측 10분 → 실습 60~100분 → 증거 정리·회고 20분을 배정합니다. 기간은 권장 예산이며 실습 성공 시간의 보장치가 아닙니다. 정상 기능이 안 되면 다음 장애 실습을 시작하지 않습니다.

| 회차 | 주제 / 시간 | 핵심 질문 | 제출할 증거 |
| --- | --- | --- | --- |
| 01 | Linux 환경·Kubernetes·설치 / 3h | WSL2/Vagrant, kind, Kubeflow는 각각 무엇을 관리하나? | 버전 기록, 노드 3개, Pod/PVC 상태, UI 로그인 |
| 02 | Workspaces·Profiles·PVC / 2h | Pod가 없어져도 무엇이 남나? 관리자 권한과 사용자 권한은 같은가? | 파일 hash 전후, pause/resume, SA 권한 조회 |
| 03 | Pipelines v2 / 3h | DAG의 parameter와 artifact는 어떻게 다른가? | 성공 Run ID, DAG, train/test 행 수, model artifact, accuracy |
| 04 | 캐시·품질 게이트 / 2h | 캐시 hit가 재학습인가? 실행 성공과 모델 승격은 같은가? | 같은 입력/다른 seed/높은 기준의 3회 비교 |
| 05 | Katib / 2h | 실험 조율과 학습 코드의 역할은 어떻게 다른가? | 3개 Trial의 lr·loss·상태, best parameter |
| 06 | KServe / 3h | 모델 파일과 추론 서버를 어떻게 연결하나? | model_version, `[0,1]` 예측, 잘못된 입력 400, 정상 재요청 |
| 07 | 관측·장애 복구 / 2h | Pending, 이미지 실패, 애플리케이션 오류를 어떻게 구분하나? | 사건 2개, 경쟁 가설 2개씩, 동일 입력 복구 결과 |
| 08 | 재현·정리·미니 캡스톤 / 3h | 다른 사람이 같은 모델과 결과를 재현할 수 있나? | 데이터 seed→Run→model_version→endpoint 계보, 선택 환경의 재개 확인, 정리 기록 |

선택 심화는 Trainer의 1노드 TrainJob → 2노드 학습과 rank/log 비교, Hub 모델 등록, KServe Knative 방식과 autoscaling, 외부 IdP·HTTPS·NetworkPolicy, 원격 S3와 백업/복원입니다. 기본 VM에서 GPU 분산 학습·HA·서비스 SLO를 검증했다고 표시하지 않습니다. 선택 Trainer 출발점은 [소스 읽기](source-reading.md)에 있습니다.

## 회고 질문

매회 `예상 → 실제 → 차이를 설명하는 로그/상태 → 남은 불확실성 → 다음 실험`을 다섯 문장으로 씁니다. 예를 들어 “Run이 성공했다” 대신 “test 40행에서 accuracy 기준을 통과했지만 synthetic 분포 밖의 일반화 성능은 검증하지 않았다”라고 범위를 붙입니다.
