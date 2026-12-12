# OpenStack — 컴포넌트별 딥다이브로 배우는 사설 클라우드

[전체 지도](../../STUDY_GUIDE.md) › [프로비저닝](../README.md) › OpenStack

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

OpenStack을 **서비스(컴포넌트) 하나씩** 열어 봅니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결" 순서로 되어 있고, 모든 LAB은 Windows PC 안의 DevStack VM에서 따라 할 수 있습니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [순서대로 읽고 실습하기](learning-path.md) | 기본·심화 트랙 구성과 강의 순서 |
| ② | [DevStack 설치](devstack-setup.md) | Windows Hyper-V Ubuntu VM에 학습용 OpenStack 설치 |
| ③ | [00 한눈에 보기와 첫 VM](lessons/00-overview-first-vm.md) | 전체 구조를 보고 첫 VM에 SSH 접속 |
| 참고 | [쉬운 용어 사전](glossary.md) | 강의를 읽다 막히는 용어 |
| 참고 | [환경과 버전](environment.md) | 기존 클라우드·Kolla 등 다른 실행 경로 |

## 기본 트랙: 컴포넌트별 딥다이브

| 강의 | 컴포넌트 | 한 줄 설명 |
| --- | --- | --- |
| [00](lessons/00-overview-first-vm.md) | 전체 구조 + 첫 VM | 서비스 7개의 역할과 VM 하나가 만들어지는 경로 |
| [01](lessons/01-keystone.md) | Keystone | 출입증(토큰) 발급소이자 서비스 주소록 |
| [02](lessons/02-glance.md) | Glance | VM 디스크 원본(이미지) 보관소 |
| [03](lessons/03-nova.md) | Nova | VM을 만들고 켜고 끄는 관리자 |
| [04](lessons/04-placement.md) | Placement | 클라우드 전체의 CPU·RAM·디스크 재고 장부 |
| [05](lessons/05-neutron.md) | Neutron·OVN | 소프트웨어로 만든 스위치·공유기·방화벽 |
| [06](lessons/06-cinder.md) | Cinder | VM에 꽂았다 뺐다 하는 외장 디스크 |
| [07](lessons/07-operations.md) | 운영·장애 대응 | 서비스를 하나씩 멈춰 보며 원인 구분하기 |

**한 번에 실행:** DevStack 호스트에 저장소를 받아 `python3 scripts/lab_run.py provisioning/openstack`을 실행하면 `lab_up`(관리자 openrc·토큰 확인) → 00~07 LAB 블록 → `lab_check`(Nova·Neutron·Cinder 서비스 up) → `lab_down`(강의가 만든 이름의 VM·볼륨·네트워크만 삭제)까지 차례로 돕니다. 강의 하나만 돌리려면 `python3 scripts/lab_run.py provisioning/openstack 03`처럼 번호를 붙입니다. 직접 따라 할 때는 `source provisioning/openstack/labs/env.sh && lab_up`으로 시작하고, 끝나면 `lab_down`으로 정리합니다. 규격은 [LAB 표준](../../foundations/lab-standard.md)입니다.

## 심화 트랙

| 강의 | 주제 |
| --- | --- |
| [심화 01](advanced/01-kolla-deployment-observability.md) | Kolla-Ansible 배포와 운영 관측 |
| [심화 02](advanced/02-multinode-automation.md) | 여러 노드, 이동, 자동화 |
| [심화 03](advanced/03-source-capstone.md) | 소스 연구와 미니 캡스톤 |

## 자료 모음

| 문서 | 역할 |
| --- | --- |
| [일정과 모듈](curriculum.md) | 주차별 계획과 완료 확인 기준 |
| [실습 자료](labs/README.md) | 통합 LAB, 사건 LAB, 읽기 전용 수집기 |
| [운영 참고표](operations.md) | 증상에서 서비스·네트워크·저장소로 좁히는 진단 표 |
| [소스 지도](source-reading.md) | Nova·Neutron·Cinder 소스 읽기 출발점 |
| [평가표](assessment.md) | 단계별 점검 기준 |
| [검증 기록](labs/validation.md) | 저장소에서 확인한 범위와 직접 실행할 항목 |

## 버전과 범위

- 기준 버전: **OpenStack 2026.1** (DevStack `stable/2026.1`). 실제 환경의 버전은 LAB 기록에 따로 적습니다.
- 기본 트랙은 Keystone·Glance·Nova·Placement·Neutron(OVN)·Cinder를 다룹니다. 볼륨이 어느 디스크에 저장되는지 궁금하다면 [Ceph 블록 장치](../../distributed-storage/ceph/lessons/05-rbd.md)와 [Cinder에서 RBD까지 따라가기](../../distributed-storage/ceph/lessons/09-integration.md)를 이어 보세요. Swift·Manila·Octavia·Heat·Ironic도 선택 학습입니다.
- 이 저장소는 강의·명령·설정 예시를 제공합니다. OpenStack 서버나 계정은 [DevStack 설치](devstack-setup.md)로 직접 준비합니다.
