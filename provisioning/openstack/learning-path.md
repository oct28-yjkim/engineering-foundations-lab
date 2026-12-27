# OpenStack — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## VM이 켜졌는데 왜 접속이 안 될까?

**Why can a running VM still be unreachable?**

**해설 / Reading**　기초 / Basic

가상 머신의 전원 상태가 정상이어도 네트워크 주소와 경로가 준비됐다는 뜻은 아닙니다. 생성 완료와 접속 성공은 따로 기록합니다.

A running VM may still lack a working network path. Record creation and connectivity as separate milestones.

같은 요청 번호로 컴퓨트 기록과 네트워크 포트 기록을 나란히 놓으면 어느 경계부터 증거가 빠지는지 보입니다.

Line up compute and network-port records by request ID. Look for the first missing handoff.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

요청 한 건을 서비스 로그 사이에서 추적해 끊긴 경계를 찾는다.

Follow one request across service logs and identify the break.

[과제 자료 / Exercise material](lessons/07-operations.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-vm.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

OpenStack은 서비스 여러 개가 API로 협력하는 시스템입니다. 그래서 이 코스는 **서비스(컴포넌트) 하나씩 깊게 파고드는 기본 트랙**과, 그 위에서 배포·확장·소스를 다루는 **심화 트랙**으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀로 되어 있습니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 서비스 안의 프로세스, 저장소, 다른 서비스와의 연결 (다이어그램) |
| 3 | 동작 흐름 | 명령 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 명령 |
| 5 | LAB | 복사해서 실행하는 명령, 예상 결과, 정리 명령 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [DevStack 설치](devstack-setup.md) | Windows PC의 Hyper-V Ubuntu VM에 학습용 OpenStack 설치 (약 1~2시간) |
| 2 | [환경과 버전](environment.md) | 이미 클라우드가 있거나 Kolla를 쓸 때의 다른 경로 |

모든 LAB은 DevStack VM 안에서 `stack` 사용자로 실행합니다.

## 3. 기본 트랙: 컴포넌트별 딥다이브

| 강의 | 컴포넌트 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-vm.md) | 전체 구조 + 첫 VM | `openstack server create` 한 줄이 어떤 서비스들을 거치나? | VM 생성 → SSH, 일부러 실패시켜 보기 | 6시간 |
| [01](lessons/01-keystone.md) | Keystone (인증) | 토큰은 무엇이고, 401·403·404는 어떻게 다른가? | curl로 토큰 받기, 역할별 권한 비교, application credential | 6시간 |
| [02](lessons/02-glance.md) | Glance (이미지) | 이미지는 어디에 저장되고 어떻게 Compute 노드까지 가나? | 업로드·checksum, `_base` 캐시, 스냅샷, 이미지 공유 | 6시간 |
| [03](lessons/03-nova.md) | Nova (VM) | VM 상태는 어떻게 바뀌고, 각 프로세스는 무엇을 하나? | cell 구조, 수명 주기와 `virsh`, resize, anti-affinity | 10시간 |
| [04](lessons/04-placement.md) | Placement (자원 재고) | 노드에 VM을 몇 대 놓을 수 있고, 배치는 어떻게 정해지나? | 재고 계산, 할당 장부, trait로 특정 노드 배치 | 6시간 |
| [05](lessons/05-neutron.md) | Neutron·OVN (네트워크) | 스위치·공유기·방화벽이 소프트웨어로 어떻게 구현되나? | 네트워크 직접 구성, 보안 그룹 실험, `ovn-trace` | 10시간 |
| [06](lessons/06-cinder.md) | Cinder (볼륨) | 볼륨이 VM에 `/dev/vdb`로 보이기까지 무엇을 거치나? | LV → iSCSI → VM 추적, 데이터 이동, 스냅샷, 볼륨 부팅 | 8시간 |
| [07](lessons/07-operations.md) | 운영·장애 대응 | 서비스 하나가 멈추면 무엇이 깨지고 무엇이 살아남나? | 요청 ID 추적, RabbitMQ·nova-compute·OVN·cinder-volume 멈추기 | 8시간 |

강의 순서는 요청이 흐르는 순서(인증 → 이미지 → VM → 배치 → 네트워크 → 디스크)를 따릅니다. 00을 먼저 하고, 01~06은 관심 있는 컴포넌트부터 해도 되지만 07은 마지막에 합니다.

### 기본 트랙의 추가 실습 (선택)

| 실습 | 언제 |
| --- | --- |
| [첫 클라우드 통합 LAB](labs/first-cloud.md) | 06까지 마친 뒤, VM·cloud-init·웹 응답·볼륨을 한 번에 구성해 보고 싶을 때 |
| [사건 두 개와 회복](labs/incidents.md) | 07과 함께, 보안 그룹·quota 사건을 보고서 형식으로 정리하고 싶을 때 |
| [스토리지 복구](labs/storage-recovery.md) | 06 다음, 파일 시스템 단위 checksum으로 데이터 보존을 검증하고 싶을 때 |

## 4. 심화 트랙

기본 트랙을 마치고, 추가 VM이나 서버를 준비할 수 있을 때 진행합니다.

| 강의 | 주제 | 함께 할 실습 |
| --- | --- | --- |
| [심화 01](advanced/01-kolla-deployment-observability.md) | Kolla-Ansible로 재현 가능한 배포, 운영 관측 | [환경: Kolla 준비](environment.md#kolla-준비) → [운영 참고표](operations.md) |
| [심화 02](advanced/02-multinode-automation.md) | 여러 Compute 노드, 이동, 자동화 | [다중 노드](labs/multinode.md) → [자동화](labs/automation.md) |
| [심화 03](advanced/03-source-capstone.md) | 소스 코드로 동작 설명, 미니 캡스톤 | [소스 지도](source-reading.md) → [미니 캡스톤](labs/capstone.md) |

## 5. 마치고 다음으로

각 LAB은 `예측 → 실행 → 실제 결과 → 이유`를 짧게 적으며 진행합니다. 특히 일부러 실패시키는 실험은 실행 전에 예측을 먼저 적어야 배우는 것이 많습니다.

[전체 일정](curriculum.md) · [평가·완료 기준](assessment.md) · [실습 자료 모음](labs/README.md)
