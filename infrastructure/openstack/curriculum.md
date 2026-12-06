# OpenStack 일정과 모듈

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

주 12시간 기준입니다. **기본 트랙 약 6주(설치 포함 약 72시간)**, **심화 트랙 약 12주(약 144시간)** 입니다. 선수 지식 보충과 장비 준비 시간은 별도입니다.

## 선수 지식

| 영역 | 최소 수준 | 부족하면 |
| --- | --- | --- |
| Linux | `systemctl`, `journalctl`, `ip addr`, `sudo`, 파일 권한 | [시스템 기초](../../foundations/systems-foundations.md) |
| 네트워크 | IP·CIDR·게이트웨이·NAT·DNS 개념 | [네트워킹](../../service-network/README.md) |
| 가상화 | VM과 hypervisor의 관계, 디스크 이미지 | 00 강의의 1부 |
| HTTP | 요청·응답·상태 코드·헤더 | 01 강의 LAB 1-1에서 함께 익힘 |

## 기본 트랙 (컴포넌트별 딥다이브)

| 모듈 / 주 | 강의 | 마치면 할 수 있는 것 | 완료 확인 |
| --- | --- | --- | --- |
| B00 / 1 | [DevStack 설치](devstack-setup.md) + [00 한눈에 보기](lessons/00-overview-first-vm.md) | 서비스 7개의 역할을 그리고, VM 생성 경로를 설명 | 첫 VM에 SSH 접속, 실패 실험 3개의 원인 설명 |
| B01 / 2 | [01 Keystone](lessons/01-keystone.md) | 토큰·역할·scope를 구분하고 401/403/404를 진단 | curl 토큰 발급, alice/bob 권한 비교표 |
| B02 / 2 | [02 Glance](lessons/02-glance.md) | 이미지 저장 위치와 Compute 캐시 경로를 추적 | checksum 일치, `_base`와 backing file 확인 |
| B03 / 3 | [03 Nova](lessons/03-nova.md) | VM 상태 변화와 프로세스 역할, cell 구조를 설명 | 수명 주기 표 채우기, resize·anti-affinity 결과 |
| B04 / 4 | [04 Placement](lessons/04-placement.md) | 재고 계산으로 배치 한계를 예측하고 trait로 배치 제어 | 계산한 VM 수 = 실제 결과, trait 실패→성공 |
| B05 / 4–5 | [05 Neutron·OVN](lessons/05-neutron.md) | 네트워크를 직접 구성하고 OVN에서 같은 객체를 찾음 | FIP SSH, 보안 그룹 실험 결과, `ovn-trace` 출력 해석 |
| B06 / 5 | [06 Cinder](lessons/06-cinder.md) | 볼륨이 VM에 연결되는 층을 하나씩 확인 | VM을 바꿔도 남은 데이터, 스냅샷 복제 |
| B07 / 6 | [07 운영·장애 대응](lessons/07-operations.md) | 요청 ID로 로그를 잇고, 서비스 정지의 영향을 예측 | 훈련 결과 정리표 4줄 완성 |

## 심화 트랙

| 모듈 / 주 | 강의 | 핵심 질문 | 제출 |
| --- | --- | --- | --- |
| OS09–10 / 7–10 | [심화 01 Kolla 배포·관측](advanced/01-kolla-deployment-observability.md) | 배포 성공과 사용자 기능 성공은 같은가? 같은 증상을 어떻게 구별하나? | 새 환경 배포 기록, 기본 트랙 LAB 재수행, 사건 보고서 2편 |
| OS11–12 / 11–14 | [심화 02 다중 노드·자동화](advanced/02-multinode-automation.md) | 이동·복구·HA는 어떻게 다른가? 재실행해도 중복 생성이 없나? | 2 Compute 배치·이동 결과, 자동화 재실행 결과 |
| OS13–14 / 15–18 | [심화 03 소스·캡스톤](advanced/03-source-capstone.md) | 관측한 동작을 소스의 어느 분기로 설명하나? 타인이 같은 결과를 얻나? | 호출 경로 분석, 미니 캡스톤 |

## 기록 방법

각 LAB에서 아래 항목만 짧게 남깁니다. 토큰·비밀번호·개인 키는 기록하지 않습니다.

```text
날짜 / 강의-LAB 번호 / 실행한 명령 / 예측 / 실제 결과 / 왜 그렇게 됐나 / 정리 완료 여부
```

[평가표](assessment.md)로 단계별 결과를 점검합니다.
