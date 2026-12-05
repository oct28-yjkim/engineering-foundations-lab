# OpenStack — 첫 VM에서 사설 클라우드 운영·소스 연구까지

[전체 지도](../../STUDY_GUIDE.md) › [인프라](../README.md) › OpenStack

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

VM·네트워크·볼륨을 직접 만들고, **요청이 어떤 서비스를 거쳐 처리되며 실패 후 무엇을 관측하고 복구해야 하는지** 설명하는 28주·14모듈·7강·약 336시간 과정입니다. 주 12시간 기준이며 첫 4주의 기본 LAB은 전체 심화 과정을 기다리지 않고 시작합니다.

## 권장 읽기 순서

처음에는 아래 **①~④를 읽은 뒤 1강부터 실습을 병행**합니다. 모든 문서를 먼저 정독할 필요는 없습니다. 이후에는 각 강의의 설명을 읽고 연결된 실습을 수행한 뒤 다음 강의로 이동합니다.

| 순서 | 읽을 문서 | 먼저 확인할 것 |
| --- | --- | --- |
| ① | 이 README | 과정의 목표, 제공물, 기본 LAB의 진행 방식 |
| ② | [전체 커리큘럼](curriculum.md) | 선수 조건과 28주·14모듈 흐름을 훑어보기 |
| ③ | [DevStack 설치](devstack-setup.md) | Windows PC 안의 Ubuntu VM에 OpenStack을 단계별로 설치 (클라우드가 없을 때) |
| ③-1 | [환경과 버전](environment.md) | 기존 클라우드·Kolla 등 다른 실행 경로와 버전 기록 |
| ④ | [실습 시작 안내](labs/README.md) | CLI 실행 준비, 결과 기록, 실습별 진입점 |

Windows에서 시작할 때도 ③을 먼저 읽고 Linux 실습 환경을 준비합니다. 준비가 끝나면 아래 표를 위에서 아래로 따라갑니다. 표의 실습 링크가 여러 개면 왼쪽에서 오른쪽 순서로 진행합니다.

| 순서 | 강의 | 함께 읽고 수행할 실습 |
| --- | --- | --- |
| 1강 · OS01–02 | [IaaS 구조와 첫 사용자 기능](lessons/01-architecture-first-cloud.md) | [첫 클라우드](labs/first-cloud.md) → [운영·관측](operations.md) → [사건 두 개와 회복](labs/incidents.md). 정상 기준선을 확인한 뒤 사건을 재현합니다. |
| 2강 · OS03–04 | [신원·권한·이미지와 부팅 초기화](lessons/02-identity-images.md) | 강의 안의 A/B 프로젝트 권한 비교와 이미지·cloud-init 실험 |
| 3강 · OS05–06 | [Compute 배치와 네트워크 객체](lessons/03-compute-networking.md) | 강의 안의 배치 조건 비교와 패킷 경로 실험 |
| 4강 · OS07–08 | [OVN의 전달 경로와 Cinder의 데이터 수명](lessons/04-ovn-storage.md) | 강의 안의 OVN 관측 → [볼륨 데이터 보존·복구](labs/storage-recovery.md) |
| 5강 · OS09–10 | [배포의 재현성과 운영 관측](lessons/05-deployment-operations.md) | [Kolla 준비](environment.md#kolla-준비)를 별도 Linux 환경에서 진행 → [첫 클라우드](labs/first-cloud.md) 정상 기능 재확인 → [운영·관측](operations.md) |
| 6강 · OS11–12 | [여러 노드와 재실행 가능한 자동화](lessons/06-multinode-automation.md) | [다중 노드](labs/multinode.md) → [자동화](labs/automation.md). 추가 노드와 자원을 준비하는 확장 실습입니다. |
| 7강 · OS13–14 | [고정 소스 연구와 재현 가능한 클라우드](lessons/07-source-capstone.md) | [소스 지도](source-reading.md) → [미니 캡스톤](labs/capstone.md) |

각 단계가 끝나면 [평가표](assessment.md)로 결과를 점검하고, 마지막에는 캡스톤 제출물과 함께 최종 관문을 확인합니다. [검증 기록](labs/validation.md)에서 저장소가 확인한 범위와 직접 실행해야 할 항목도 구분합니다.

**지금 시작한다면 ①~④와 1강부터 진행하세요.** 첫 목표는 **VM 생성 → SSH 접속 → 웹 응답 확인**이며, 성공한 뒤 볼륨과 장애·회복 실습으로 이어갑니다.

## 기본 LAB 입구

**정상 기능 → 동작 원리 → 관측 → 제약 → 문제 재현 → 진단·회복 검증** 순서입니다. [환경](environment.md)을 준비한 뒤 [첫 클라우드](labs/first-cloud.md)에서 VM·웹 응답·볼륨을 확인합니다. [사건 두 개](labs/incidents.md)는 정상 기준선이 있을 때만 진행합니다. [기본 LAB 카드](operations.md#basic-lab)와 [공통 규격](../../foundations/lab-contract.md)을 함께 읽습니다.

| 시작점 | 역할 |
| --- | --- |
| [28주 과정](curriculum.md) | 선수 조건·14모듈·제출물·단계별 관문 |
| [환경과 버전](environment.md) | DevStack/Kolla 구분, Linux·중첩 가상화·네트워크 준비 |
| [실습 자료](labs/README.md) | CLI 절차, cloud-init, 읽기 전용 수집기, 수동 확장 |
| [운영·관측](operations.md) | 사용자 증상에서 서비스·네트워크·저장소로 좁히는 진단 |
| [소스 지도](source-reading.md) | 고정 Nova·Neutron·Cinder revision과 추적 질문 |
| [평가표](assessment.md) | 정확성·원리·반증·재현성 및 실행 범위별 gate |
| [미니 캡스톤](labs/capstone.md) | 두 프로젝트의 격리·배포·영속성·복구 검증 |
| [검증 기록](labs/validation.md) | 작성 환경에서 확인한 항목과 실제 클라우드 미검증 범위 |

## 준비와 진행

1. Linux 서비스·로그·마운트, CIDR·라우팅·DNS·NAT, VM/KVM, Git·YAML·HTTP를 진단합니다. 처음이면 2~4주 이상 별도 보충합니다.
2. 처음 4주에 VM 생성·SSH·HTTP·볼륨과 두 사건의 회복 기록을 완성합니다. 시간을 채우는 대신 실제 결과로 통과합니다.
3. 인증, Compute, 네트워크, 스토리지의 설명이 막힌 부분부터 해당 강의·소스를 읽습니다.
4. Kolla 배포·다중 노드·자동화는 추가 환경을 준비해 진행합니다. [Terraform](../terraform/README.md)은 OS12에 연결하며 28주 전체 이수를 선수 조건으로 요구하지 않습니다.

## 범위와 제공물

교재의 서비스·CLI 문서 기준은 **OpenStack 2026.1**입니다. 최신 버전이라는 주장이 아니며 실행 환경의 서비스 patch, 이미지 digest, CLI 버전은 따로 기록합니다. 소스 snapshot은 [소스 지도](source-reading.md)에 고정합니다.

| 상태 | 제출 가능한 증거 | 이 상태로 주장하지 않는 것 |
| --- | --- | --- |
| DESIGN | 공식 문서·예측·구성도·실행 계획 | 실제 배포·패킷 전달·복구 성공 |
| LOCAL-CHECK | 수집기 단위 테스트·설정 문법 검사 | OpenStack API나 데이터 경로의 정상 동작 |
| CLOUD-LAB | 실제 허가된 프로젝트의 ID·상태·SSH/HTTP·데이터 검산 | 다른 backend·규모·HA까지 검증 |
| MULTINODE | 별도 노드·자원 배치·이동·장애 영향 관측 | 단순 Compute 추가만으로 Controller HA 달성 |
| SOURCE | 고정 소스의 호출 경로·실패 분기·테스트 | 읽은 소스와 다른 배포의 동일 동작 |

제공되는 것은 7개 강의, 실제 CLI 수동 LAB, 설정 예시, 읽기 전용 관측 Python 도구와 그 테스트입니다. **OpenStack 서버·이미지·계정·exporter·Grafana·Terraform provider는 미제공**입니다. 루트 Compose나 기존 DB Compose를 OpenStack 설치기로 사용하지 않습니다. Swift·Manila·Octavia·Heat·Ironic·Ceph·Kubernetes 연계는 핵심 경로 완료 후 선택 연구이며 기본 LAB의 필수 설치가 아닙니다.

`ACTIVE`는 게스트의 SSH·HTTP 성공을 뜻하지 않고, `in-use`는 게스트 파일시스템의 마운트나 데이터 정합성을 뜻하지 않습니다. 학습의 최종 정답은 사용자 요청과 데이터·권한 검증입니다.
