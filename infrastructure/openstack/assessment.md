# OpenStack 평가 기준

[과정](curriculum.md) · [실습](labs/README.md) · [운영](operations.md) · [소스](source-reading.md)

총 **80/100 이상, 각 영역 15/25 이상, 해당 범위 필수 gate 전부 통과**를 기준으로 합니다. DESIGN·LOCAL-CHECK·CLOUD-LAB·MULTINODE·SOURCE를 별도로 기록합니다. 환경이 없어도 설계 평가를 받을 수 있으나 클라우드 실측 완료로 표기하지 않습니다.

| 영역 | 배점 | 기본 증거 | 높은 수준의 증거 |
| --- | --- | --- | --- |
| 정확성 | 25 | UUID·프로젝트·SSH·HTTP marker·파일 checksum 대조 | 복구 후 데이터와 금지 접근까지 독립 검산 |
| 원리/소스 | 25 | 인증→Compute→Network/Storage의 역할 설명 | 고정 소스의 함수·상태·실패 분기와 실제 로그 연결 |
| 실험/반증 | 25 | 정상 기준선·한 변인·경쟁 가설 2개 | 같은 증상의 다른 원인을 구별하는 음성 대조군 |
| 운영/재현성 | 25 | 버전·backend·자원 원장·원복·미검증 범위 | 부분 성공·잔존 자원·재실행·다른 수행자의 재현 |

## 필수 gate

1. **대상:** cloud alias만 믿지 않고 region·endpoint·project UUID·역할·실습 소유권을 확인한다. 기존 서비스가 있는 프로젝트의 quota를 변경하지 않는다.
2. **정상 기능:** 서버 ACTIVE, 포트 ACTIVE, 볼륨 in-use, 컨테이너 healthy를 사용자 기능 성공으로 대체하지 않는다. SSH·HTTP·파일 정답이 있어야 한다.
3. **격리:** A 계정으로 B 객체를 읽거나 수정할 수 없어야 한다. 관리자 조회를 A/B 사용자 검증과 혼동하지 않는다. 보안 그룹은 API RBAC를 대신하지 않는다.
4. **관측:** 실제 backend와 권한에 맞는 관측을 사용한다. 수집 실패·미지원·권한 거부를 자원 0 또는 정상으로 기록하지 않는다.
5. **복구:** 서로 다른 두 사건에 대해 원인을 가르는 증거, 제한된 조치, 동일 workload 재검산을 제출한다. 볼륨 상태 강제 변경이나 DB 직접 수정으로만 녹색 상태를 만들지 않는다.
6. **정직성:** 단일 노드로 HA를 주장하지 않는다. migration·evacuation·backup 복원의 전제와 미실행 영역을 적는다. source snapshot은 실제 설치 버전과 구별한다.

## 제출과 구술

모듈마다 [공통 실험 보고서](../../databases/shared/templates/experiment-report.md)를 사용하고, 사건은 [운영 양식](../../operations/incident-report-template.md)에 작성합니다. 기본 LAB은 정상 기능 묶음·동작 설명·기준선·제약·두 사건·회복·정리 원장을 모두 요구합니다.

구술 예시: “ACTIVE인데 SSH가 안 될 때 첫 세 관측은?”, “quota를 늘리면 NoValidHost가 해결되는가?”, “Cinder in-use이면 게스트에 데이터가 보이는가?”, “Compute 두 대가 Controller 장애를 견디게 하는가?”, “재시도 시 API timeout 전에 객체가 생성됐을 가능성은?” 정답 문구 암기보다 증거를 고르는 이유를 평가합니다.

OS14는 [2주 미니 캡스톤](labs/capstone.md)입니다. 전체 HA 구축·Ceph 운영·모든 OpenStack 서비스 설치를 한 번에 요구하지 않습니다.
