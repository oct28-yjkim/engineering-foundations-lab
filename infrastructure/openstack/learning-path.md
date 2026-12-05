# OpenStack — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

OpenStack은 인증·이미지·compute·network·volume 서비스를 조합해 가상 인프라를 제공합니다. API가 요청을 받았다는 사실, scheduler가 배치했다는 사실, VM 안에서 앱이 응답한다는 사실을 나누어 확인합니다. 처음에는 학습용 cloud에서 VM 하나의 전체 경로를 따라갑니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/first-cloud.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 첫 VM→cloud-init→통신→volume 파일 checksum까지 확인하고 SG·quota 사건을 진단합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 구조·첫 cloud: API 상태와 사용자 성공을 연결한다 | [설명 1](lessons/01-architecture-first-cloud.md) |first-cloud의 VM/통신/volume 순서 수행 — [실습으로 이동](labs/first-cloud.md) | ACTIVE뿐 아니라 앱 응답·파일 checksum | 수동 절차 + 별도 환경 |
| 02 | Keystone·이미지: identity·scope·부팅 입력이 다르다 | [설명 2](lessons/02-identity-images.md) |프로젝트 권한과 image/cloud-init 대조 — [실습으로 이동](labs/first-cloud.md) | 권한 거부, 부팅 로그, 실행 identity | 수동 절차 |
| 03 | Nova·Neutron: 배치 실패와 네트워크 실패를 분리한다 | [설명 3](lessons/03-compute-networking.md) |incidents의 quota·SG 문제를 관측 후 원복 — [실습으로 이동](labs/incidents.md) | request ID·quota·port/route와 응답 회복 | 수동 절차 |
| 04 | OVN·Cinder: 논리 연결과 실제 패킷/bytes를 비교한다 | [설명 4](lessons/04-ovn-storage.md) |packet 경로 조사와 storage-recovery 실습 — [실습으로 이동](labs/storage-recovery.md) | port/flow·attach/mount·복구 checksum | 수동 절차 + 별도 환경 |
| 05 | Kolla·운영: 배포 입력과 서비스 상태를 결합한다 | [설명 5](lessons/05-deployment-operations.md) |전용 환경의 배포 지문·baseline·장애 조사 — [실습으로 이동](environment.md) | inventory/config와 서비스별 증거 | 별도 환경 |
| 06 | 다중 노드·자동화: 확장·이동·HA를 각각 검증한다 | [설명 6](lessons/06-multinode-automation.md) |multinode 다음 automation 실습 — [실습으로 이동](labs/multinode.md) | 배치/이동 조건과 재실행 멱등성 | 수동 절차 + 별도 환경 |
| 07 | 소스·캡스톤: 사용자 정답으로 회복을 판정한다 | [설명 7](lessons/07-source-capstone.md) |capstone에서 한 요청을 서비스 로그와 구현에 연결 — [실습으로 이동](labs/capstone.md) | 재현·원인·복구·반례 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

CLI·cloud-init 예제와 단계별 수동 LAB을 제공합니다. OpenStack cloud 및 Kolla/다중 노드 환경은 별도로 구축합니다. VM 한 대의 정상 동작으로 운영 HA·무중단 이동을 보장하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
