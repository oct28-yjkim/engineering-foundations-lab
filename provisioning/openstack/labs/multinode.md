# 추가 환경 LAB — Compute 확장·이동·가용성

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 연산 노드의 추가와 인스턴스 이동 → 서버 위치와 서비스 가용성

1. **Skydive에 요청** “이 문서에서 ‘연산 노드의 추가와 인스턴스 이동’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **서버 위치와 서비스 가용성**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[OS11](../advanced/02-multinode-automation.md#os11) · [환경](../environment.md)

단일 노드 기본 LAB의 필수 준비물이 아닙니다. 최소 학습 topology는 Controller 1 + Compute 2이며 각 노드의 관리·overlay·external 연결, CPU virtualization, 시간 동기화, 이미지/볼륨 backend, 여유 자원을 별도 설계합니다. 실제 필요한 RAM/디스크는 서비스와 게스트 예산으로 계산합니다.

## 실험 카드

1. **기준선:** 고정 버전의 Kolla multinode inventory를 사용해 배포합니다. hypervisor 목록·compute service 상태·Placement inventory와 실제 노드 자원을 대조합니다. 컨테이너 healthy와 VM 생성·통신은 따로 검증합니다.
2. **배치:** 작은 VM 두 대의 실제 host를 운영자 권한으로 확인합니다. aggregate/AZ/flavor 조건을 문서화하여 의도한 배치를 만들고, 무작위 생성 횟수를 늘려 다른 host에 배치되길 기다리지 않습니다.
3. **Compute scheduling 제외:** 운영자가 한 compute 서비스를 disable한 뒤 새로운 VM의 배치를 관찰합니다. 기존 VM은 계속 실행될 수 있습니다. 이는 host power failure 실험이 아닙니다. 원래 enable 상태로 되돌리고 재배치 가능성을 확인합니다.
4. **계획된 이동:** source/destination CPU 호환, hypervisor, libvirt 연결, network/MTU, local/shared disk, Cinder 접근 조건과 여유 자원을 점검합니다. 선택 release의 cold/live migration 문서를 따라 VM 한 대만 이동하고 host 변경·지속 HTTP·데이터 checksum·downtime을 측정합니다. 옵션을 추측해 실행하지 않습니다.
5. **회복:** 실패한 migration의 task/state·source/destination 실물·allocation·attachment를 비교합니다. DB 직접 수정이나 allocation 일괄 삭제는 이 LAB의 복구 방법이 아닙니다.

| 구분 | 전제와 검증 |
| --- | --- |
| cold migration | 중지·복사·confirm/revert 과정과 실제 disk/host 결과를 확인 |
| live migration | 실행 중 이동의 전제·측정된 중단 시간·dirty workload 영향을 확인 |
| evacuation | 장애 host의 fencing과 중복 실행 방지, storage/boot source에 따른 데이터 보존을 먼저 설계 |
| Controller HA | 여러 Controller, API VIP, DB·MQ quorum, OVN DB 등 실제 의존 계층까지 별도 검증 |

evacuation은 정상 source의 계획된 이동과 같지 않습니다. 장애 host를 격리하지 않은 채 동일 디스크를 두 VM이 쓰게 하는 실험은 하지 않습니다. Controller 하나에 Compute만 늘린 구성의 결과는 Controller HA 증거가 아닙니다.

## 선택 HA 연구

별도 3 Controller 등의 topology·장애 범위·quorum·복구 권한·중단 조건을 설계합니다. 정상 synthetic workload에서 node 하나를 격리할 때 API·DB/MQ·network control·기존 VM data plane에 미치는 영향을 각각 관찰합니다. 실습 환경이 없으면 failure matrix와 예상 경로를 제출하고 MULTINODE/HA 실행 완료로 표시하지 않습니다.

자료: [Kolla multinode](https://docs.openstack.org/kolla-ansible/2026.1/user/multinode.html), [Nova live migration](https://docs.openstack.org/nova/2026.1/admin/live-migration-usage.html), [Nova evacuation](https://docs.openstack.org/nova/2026.1/admin/evacuate.html). 실제 옵션·storage 지원 조건은 설치 버전 문서를 우선합니다.
