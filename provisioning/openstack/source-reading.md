# OpenStack 소스 탐색 지도

[과정](curriculum.md) · [OS13](advanced/03-source-capstone.md#os13)

2026-12-05에 공식 OpenStack GitHub mirror의 stable/2026.1에서 확인한 snapshot입니다. mirror는 소스 읽기용이며 기여·개발 workflow는 해당 프로젝트의 OpenDev 안내를 따릅니다. 아래 commit이 실제 배포된 이미지/패키지와 같다는 뜻은 아닙니다.

| 프로젝트 | 고정 commit | 주제 |
| --- | --- | --- |
| Nova | `aa6aa6b5df337838de068b77e2495094f42b0077` | VM 요청·scheduler·compute 실행 |
| Neutron | `7bcd0681e201a0a1f1d3bf6bfd5c1860a6a03682` | ML2 port와 OVN 후처리 |
| Cinder | `dbd8f7a367430b8ac32d1bf89ea99b9dda468ec5` | volume 생성과 backend 작업 |

## 확인한 진입점

| 고정 소스 | 시작 symbol | 추적 질문 |
| --- | --- | --- |
| [nova/compute/api.py](https://github.com/openstack/nova/blob/aa6aa6b5df337838de068b77e2495094f42b0077/nova/compute/api.py) | `API.create` | 입력·권한·quota·요청 객체는 어디서 검증/생성되는가? |
| [nova/scheduler/manager.py](https://github.com/openstack/nova/blob/aa6aa6b5df337838de068b77e2495094f42b0077/nova/scheduler/manager.py) | `SchedulerManager.select_destinations` | 후보·선택·allocation과 실패 응답의 관계는? |
| [nova/compute/manager.py](https://github.com/openstack/nova/blob/aa6aa6b5df337838de068b77e2495094f42b0077/nova/compute/manager.py) | `ComputeManager.build_and_run_instance` | driver 실행 전후 상태와 실패 정리는? |
| [neutron/plugins/ml2/plugin.py](https://github.com/openstack/neutron/blob/7bcd0681e201a0a1f1d3bf6bfd5c1860a6a03682/neutron/plugins/ml2/plugin.py) | `Ml2Plugin.create_port` | DB 객체와 mechanism driver 호출 경계는? |
| [OVN mechanism driver](https://github.com/openstack/neutron/blob/7bcd0681e201a0a1f1d3bf6bfd5c1860a6a03682/neutron/plugins/ml2/drivers/ovn/mech_driver/mech_driver.py) | `OVNMechanismDriver.create_port_postcommit` | Neutron DB commit 이후 OVN 반영이 실패하면 무엇이 남는가? |
| [cinder/volume/manager.py](https://github.com/openstack/cinder/blob/dbd8f7a367430b8ac32d1bf89ea99b9dda468ec5/cinder/volume/manager.py) | `VolumeManager.create_volume` | taskflow/driver 작업과 최종 volume 상태의 관계는? |

위 경로와 symbol 존재를 확인했습니다. 전체 호출 경로·회귀 테스트·서비스 실행까지 검증한 것은 아닙니다. 코드가 직접 호출하지 않는 다른 서비스를 다이어그램에서 동기 함수 호출처럼 연결하지 않습니다.

## 읽기 순서

1. [기본 LAB](labs/first-cloud.md)의 현상 하나를 고릅니다. 예: 요청은 접수됐지만 VM이 ERROR, port는 생성됐지만 연결 실패, volume이 creating에 머묾.
2. 고정 checkout에서 `rg`로 위 symbol과 호출자를 찾습니다. 함수 인자·context·UUID·request spec·상태 객체가 어느 경계에서 직렬화되는지 적습니다.
3. 관련 자료구조 두 개를 선택합니다. Nova의 요청/instance, Neutron port context, Cinder volume/flow 등의 실제 정의와 변경 지점을 고정 소스에서 확인합니다.
4. 정상 return·예외·retry·부분 정리 경로를 비교합니다. 로그에 보이는 message 하나를 만든 분기를 실제 입력과 연결합니다.
5. 해당 checkout의 tests와 tox 설정을 읽고 좁은 테스트를 선택합니다. 테스트 환경을 준비하지 않았다면 예상 결과와 실행 명령 계획만 제출합니다.

Nova의 [compute 단위 테스트](https://github.com/openstack/nova/blob/aa6aa6b5df337838de068b77e2495094f42b0077/nova/tests/unit/compute/test_compute.py)는 mock과 실제 데이터 경로의 차이를 읽는 출발점입니다. 단위 테스트를 통과해도 libvirt·OVN·storage backend 전체의 성공을 증명하지 않습니다. functional/Tempest는 별도 환경과 실제 실행 시간이 필요합니다.

## 공식 문서 지도

| 모듈 | 자료 |
| --- | --- |
| OS01–02 | [설치 구조](https://docs.openstack.org/install-guide/overview.html), [OpenStackClient 2026.1](https://docs.openstack.org/python-openstackclient/2026.1/) |
| OS03–04 | [Keystone](https://docs.openstack.org/keystone/2026.1/admin/index.html), [Glance](https://docs.openstack.org/glance/2026.1/) |
| OS05–06 | [Nova quotas](https://docs.openstack.org/nova/2026.1/admin/quotas.html), [Placement](https://docs.openstack.org/placement/2026.1/), [Neutron](https://docs.openstack.org/neutron/2026.1/admin/) |
| OS07–08 | [OVN](https://docs.openstack.org/neutron/2026.1/admin/ovn/index.html), [Cinder](https://docs.openstack.org/cinder/2026.1/admin/index.html) |
| OS09–11 | [Kolla 2026.1](https://docs.openstack.org/kolla-ansible/2026.1/user/quickstart.html), [Nova live migration](https://docs.openstack.org/nova/2026.1/admin/live-migration-usage.html) |
| OS12–13 | [SDK 연결](https://docs.openstack.org/openstacksdk/latest/user/guides/connect.html), [Nova contributor guide](https://docs.openstack.org/nova/2026.1/#for-contributors) |

SDK의 latest 문서는 이동하는 참고 자료입니다. 실제 사용 SDK 버전·호환 API·제한은 별도로 기록합니다. 오래된 수동 설치 문서의 기본 backend나 service 이름을 현재 배포의 사실로 단정하지 않습니다.

## 연구 기록

`question / observed_input / expected_result / actual_result / source_commit / path+symbol / data_structure / failure_branch / competing_hypothesis / test_scope / not_tested`를 남깁니다. 소스 존재 확인, 테스트 실행, 실제 cloud 재현은 세 가지 별도 증거입니다.
