# 완료 기준과 제출물

파일이 있다는 것과 실습을 완료했다는 것을 구분합니다. [공통 LAB 규격](../../../foundations/lab-contract.md)을 따릅니다.

| 관문 | 필수 증거 |
| --- | --- |
| 환경 | host/VM 자원, box·commit·image 버전, 노드·Pod·PVC, UI 로그인 |
| 개발 환경 | Workspace SA, PVC 파일 hash의 pause/resume 전후 비교 |
| Pipeline | Run ID, parameter/artifact 구분, train 160/test 40, accuracy·model_version |
| 캐시와 실패 | 동일 입력 cache 관측, seed 변경, quality gate 거부 후 정상 복구 |
| Katib | 3개 lr/loss, Trial 상태, best parameter; centroid와 별도 모델임을 명시 |
| Serving | 학습 모델의 hash/버전과 endpoint 응답 일치, `[0,1]`, 400 후 정상 회복 |
| 운영 | 서로 다른 사건 2개, 경쟁 가설·구분 증거·제한된 수정·동일 입력 검산 |
| 재현·정리 | commit→Run→model→endpoint 계보, 선택 환경 재개, 삭제/보존 자원 목록 |

각 항목은 `미수행 / 조사 / 실제 관측 / 회복 확인` 중 하나로 기록합니다. 모든 관문의 실제 증거가 있어야 기본 LAB 완료입니다. 정적 YAML 검사, HTTP 단위 검사, `kubectl apply`만으로 전체 실습을 완료 처리하지 않습니다.

미니 캡스톤은 seed를 바꾼 새 모델을 평가한 뒤 버전을 전환하고 이전 모델로 되돌리는 것입니다. 두 버전 각각의 model JSON·hash·품질 결과를 보관하고, predictor process 재시작 뒤 버전이 바뀌었는지 확인합니다. synthetic 데이터에서 동일한 `[0,1]`이 나온다는 사실만으로 버전 전환을 판단하지 않습니다. 큰 데이터·GPU·분산 학습·외부 인증·백업 복원·부하 시험은 별도 평가입니다.
