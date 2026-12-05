# OpenStack 28주 심화 커리큘럼

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

14모듈 × 2주 × 주 12시간 = **336시간**입니다. 모듈마다 원리·공식 자료 6시간, 실제 실험 10시간, 소스 탐색 4시간, 보고·구술 4시간을 배정합니다. OS01–02의 첫 4주는 전체 28주에 포함됩니다. 선수 지식 보충·장비 준비·추가 HA 연구 시간은 별도입니다.

## 모듈 지도

| 모듈 / 주 | 선수 조건 | 강의·핵심 질문 | 제출·최소 통과 |
| --- | --- | --- | --- |
| OS01 / 1–2 | Linux·IP·VM | [구조와 환경](lessons/01-architecture-first-cloud.md#os01): IaaS 요청은 어디로 가는가? | 서비스 역할·Controller/Compute 그림, 실제 버전·backend·환경 원장 |
| OS02 / 3–4 | OS01 | [첫 클라우드](lessons/01-architecture-first-cloud.md#os02): ACTIVE 다음에 무엇을 확인하는가? | VM·SSH·HTTP·볼륨 기준선, SG·quota 두 사건 진단/복구 |
| OS03 / 5–6 | OS02·HTTP | [Identity](lessons/02-identity-images.md#os03): 인증과 인가는 어떻게 다른가? | 프로젝트 A/B 접근 행렬, 401/403/404와 실제 객체 접근 결과 구분 |
| OS04 / 7–8 | OS02·Linux 부팅 | [Glance·cloud-init](lessons/02-identity-images.md#os04): 이미지·metadata·초기화의 책임은? | 이미지 checksum·최소 flavor, 초기화 성공/실패 로그와 웹 응답 비교 |
| OS05 / 9–10 | OS03–04 | [Nova·Placement](lessons/03-compute-networking.md#os05): quota와 배치 실패는 왜 다른가? | request/instance ID로 API→배치→compute 경로, 자원 가설 2개 분리 |
| OS06 / 11–12 | OS02·라우팅/NAT | [Neutron](lessons/03-compute-networking.md#os06): 주소·포트·경로·정책은 같은가? | provider/self-service 경로, FIP/고정 IP 구분, 통신 실패 구간 특정 |
| OS07 / 13–14 | OS06·패킷 캡처 | [OVN](lessons/04-ovn-storage.md#os07): 논리 네트워크가 어떻게 전달되는가? | 사용 backend 명시, 논리 port→chassis/OVS 연결, MTU 가설 검증 |
| OS08 / 15–16 | OS04–06·파일시스템 | [Cinder](lessons/04-ovn-storage.md#os08): VM 수명과 데이터 수명을 어떻게 분리하는가? | 보존 볼륨 재연결 checksum, snapshot과 독립 backup 범위 구분 |
| OS09 / 17–18 | OS01–08·Ansible·컨테이너 | [Kolla](lessons/05-deployment-operations.md#os09): 배포 성공과 사용자 기능 성공은? | 새 전용 환경의 precheck·배포 기록과 첫 LAB 재수행 |
| OS10 / 19–20 | OS05–09 | [관측·진단](lessons/05-deployment-operations.md#os10): 같은 증상을 어떻게 구별하는가? | 시간 창·단위·정상 기준선, API/DB/MQ/게스트 경쟁 가설과 회복 비교 |
| OS11 / 21–22 | OS08–10·추가 노드 | [확장·가용성](lessons/06-multinode-automation.md#os11): 이동·복구·HA의 차이는? | 2 Compute 배치/이동의 전제와 결과; Controller HA는 별도 환경 또는 설계 |
| OS12 / 23–24 | OS03·CLI·Python 또는 HCL | [자동화](lessons/06-multinode-automation.md#os12): 재실행이 중복 생성을 막는가? | UUID 원장·부분 성공·후속 no-op/정확성, 자격 증명과 state 보호 |
| OS13 / 25–26 | OS05–10·Python | [소스 연구](lessons/07-source-capstone.md#os13): 관측을 어느 분기로 설명하는가? | 고정 revision·5symbol·2자료구조·1실패 분기·재현/회귀 계획 |
| OS14 / 27–28 | OS02–13 | [미니 캡스톤](lessons/07-source-capstone.md#os14): 타인이 같은 결과를 얻을 수 있는가? | 프로젝트 격리·웹/DB·영속성·두 사건·복구·잔존 자원 검산 |

## 첫 4주와 실험 계약

1주차는 서비스 구조와 기초 진단, 2주차는 전용 환경 설치·접속, 3주차는 [첫 정상 LAB](labs/first-cloud.md), 4주차는 [사건 두 개](labs/incidents.md)입니다. 이미 환경이 있으면 설치를 생략하고 정상 기능부터 시작합니다. 준비가 늦어지면 후속 주차를 미루며 조사 기록을 실행 기록으로 승격하지 않습니다.

모든 모듈은 다음 원장을 사용합니다.

```text
run_id / timestamp_utc / release / deployment_revision / image_digest
cloud_alias / region / project_id / user_role / auth_type
hypervisor / network_backend / volume_backend / node_topology
resource_uuid / input / predicted_state / observed_state
request_id_if_available / measurement_window / source_path+symbol
competing_hypotheses / discriminating_observation / recovery
guest_http_marker / data_checksum / forbidden_access_result
residual_resources / not_tested
```

인증 token·password·private key·user-data의 비밀·전체 debug 로그는 원장에 넣지 않습니다. `request_id`가 모든 비동기 경로에 동일하게 전파된다고 가정하지 말고 instance/port/volume UUID와 시간도 함께 사용합니다.

## 단계별 gate

- **G1 / OS01–04:** 정상 기능·직접 관측·두 사건의 회복, 프로젝트와 자격 증명 범위, 이미지와 초기화 책임 구분.
- **G2 / OS05–08:** API 상태와 데이터 경로, quota/Placement, Neutron backend, attachment/파일시스템 수명을 구분하고 각각 반례 제출.
- **G3 / OS09–12:** 실제 배포 재현, 정상·실패·회복 비교, 노드별 영향과 자동화 부분 성공 원장. 다중 노드 미수행은 명시.
- **G4 / OS13–14:** 소스 기반 가설과 최소 재현, 사용자 기능·데이터·격리의 독립 정답, 타인 재실행 문서.

[평가](assessment.md)는 총 80점 이상·영역별 15점 이상과 선언한 실행 범위의 필수 gate를 요구합니다. 시간 이수나 Python 테스트 PASS는 CLOUD-LAB 통과를 대신하지 않습니다.
