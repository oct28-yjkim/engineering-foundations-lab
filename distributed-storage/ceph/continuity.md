# 영수증을 계속 발급하면서 고장 난 서버를 바꿀 수 있을까?

[← 11 복구와 재배치](lessons/11-recovery.md) · [학습 순서](learning-path.md) · [계획 정비](maintenance.md) · [장애별 대응](incidents.md) · [주문 기록 판정](rehearsal.md)

[앞 글](lessons/11-recovery.md)에서 저장 서버 b가 멈춘 뒤에도 a와 c에 남은 영수증은 읽을 수 있었습니다. 예비 서버 d에 세 번째 사본을 만드는 동안 가게 문도 계속 열어 두고 싶습니다. 그런데 바로 그때 계산대에 **“영수증 발급 시간이 초과됐습니다”**라는 메시지가 떴습니다. 점원이 발급 버튼을 한 번 더 눌러도 될까요? [Ceph의 배치 그룹 상태](https://docs.ceph.com/en/tentacle/rados/operations/pg-states/)

파일은 이미 저장됐는데 응답만 늦었을 수도 있습니다. 반대로 사진을 올리기 전에 계산대 프로그램이 꺼졌을 수도 있습니다. 손님에게는 똑같은 오류로 보입니다. 가게가 원한 무중단을 좀 더 구체적으로 적어 봅시다. **손님이 약속한 시간 안에 영수증을 한 번 발급받고, 나중에 다시 열었을 때 바로 그 내용을 볼 수 있어야 합니다.** 이 약속을 지키려면 요청이 지나간 길을 양쪽 끝에서 확인해야 합니다. [재시도할 때 같은 요청을 알아보는 방법](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

이 글은 Ceph Tentacle 20.2.x를 기준으로 장애 상황을 가정해 판단을 연습합니다. 실제 운영 환경에서 중단 시간을 측정한 결과는 없습니다. 먼저 가게의 판정 기준을 정하고, 아래 표에서 자기 환경에 해당하는 길을 골라 읽으세요. OpenStack, 쿠버네티스, Rook의 인계 절차는 설치한 버전과 대조하세요. [Ceph 클라이언트와 저장 구조](https://docs.ceph.com/en/tentacle/architecture/)

| 영수증을 다루는 방식 | 요청이 지나가는 길 | 서버를 바꿀 때 가장 먼저 할 질문 |
| --- | --- | --- |
| 가상 머신(VM) 안에서 가상 디스크에 저장 | 앱 → 게스트 파일 시스템 → QEMU → RBD → OSD | [원래 VM이 아직 쓸 수 있나?](#vm) |
| 쿠버네티스 파드에서 전용 디스크 사용 | 앱 → 파드에 마운트된 파일 시스템 → 노드의 RBD 장치 → OSD | [이전 노드가 정말 꺼졌나?](#csi) |
| 여러 계산대가 공유 폴더를 사용 | 앱 → CephFS 클라이언트 → 이름·권한은 MDS, 파일 데이터는 OSD | [다른 계산대에서도 바뀐 이름이 보이나?](#cephfs) |
| 영수증을 S3 API로 업로드 | 앱 → 서비스 주소 → 로드 밸런서 → RGW → RADOS | [장애 뒤 새 연결로도 업로드하고 받을 수 있나?](#rgw) |

## 1. 무중단을 손님 입장에서 세어 보기

가게가 **5분 동안 들어온 발급 요청의 99.9% 이상을 2초 안에 정확하게 완료**한다는 내부 목표를 정했다고 합시다. 여기서 5분과 2초는 계산을 보여 주기 위한 예입니다. 실제로 측정한 성공 비율을 SLI, 정한 목표를 SLO라고 합니다. 계약에서 어떤 기간과 제외 조건으로 측정하고 미달 시 어떻게 보상할지 정한 약정이 SLA입니다. 읽기와 발급은 따로 셉니다. [Google SRE의 서비스 수준 목표](https://sre.google/sre-book/service-level-objectives/)

같은 주문의 재시도 세 번은 발급 요청 한 건입니다. 처음 버튼을 누른 시점부터 최종 응답까지 셉니다. 10,000건 중 11건이 기한을 넘겼다면 전부 나중에 저장됐어도 성공률은 99.89%입니다. 목표에 못 미칩니다. 그러면서도 빠른 순서로 99% 지점인 p99는 멀쩡할 수 있습니다. 첫 시도 실패율, 재시도 횟수, 시간 초과까지 함께 남겨야 복구가 밀리는 조짐을 일찍 알아챌 수 있습니다. [지연 시간·트래픽·오류·포화도](https://sre.google/sre-book/monitoring-distributed-systems/) · [10강에서 다룬 백분위수](lessons/10-monitoring.md)

**중복 발급과 확인된 쓰기의 유실은 한 건이라도 별도로 조사합니다.** 나머지 주문이 빨랐다는 이유로 넘어갈 수 없습니다. 한편 손님이 한 명도 없는 5분은 성공률을 판단할 표본도 없습니다. 이때는 결제나 고객 알림이 발생하지 않는 전용 시험 주문을 준비해 다음 세 가지를 정비 전·중·후에 같은 방법으로 비교합니다. 실제 손님 통계와 시험 요청 수는 분리합니다. [사용자 입장에서 직접 확인하는 감시](https://sre.google/sre-book/monitoring-distributed-systems/)

| 확인할 것 | 시험 주문에서 남길 증거 | 실패하면 의심할 곳 |
| --- | --- | --- |
| 어제 발급한 영수증을 다시 열 수 있나 | 다른 클라이언트로 기존 번호를 열어 원래 기록한 바이트 수와 SHA-256 지문을 대조 | 캐시가 가린 저장소 오류, 경로·권한·버전 불일치 |
| 지금 발급하고 바로 다시 볼 수 있나 | 새 번호와 내용으로 발급한 뒤 독립된 연결에서 번호로 찾아 본문까지 비교 | 쓰기 지연, 데이터베이스와 파일의 불일치, 새 연결 실패 |
| 응답을 놓치고 다시 요청하면 어떻게 되나 | 격리된 연습 환경에서 같은 요청 번호로 다시 조회·요청했을 때 최종 발급 번호와 발급 내역이 하나인지 확인 | 중복 처리, 미완료 주문, 재시도 시 새 번호 생성 |

두 번째 확인에서 새로 받은 파일을 그 자리에서 해시한 값끼리만 비교하면 원본이 틀려도 통과합니다. 발급 전에 원본에서 만든 지문과 버전을 따로 보관하세요. 새 연결로 다시 읽는 시험은 그때의 서비스 경로를 검증합니다. 디스크가 전원을 잃었을 때도 보존되는지, 사본이 세 벌 모두 생겼는지는 각각 쓰기 보장과 PG 상태에서 따로 확인합니다. [PostgreSQL의 영속성 설명](https://www.postgresql.org/docs/current/wal-reliability.html) · [Ceph의 PG 상태](https://docs.ceph.com/en/tentacle/rados/operations/pg-states/)

## 2. 응답을 놓친 계산대에서는 어떻게 할까?

주문 1042의 첫 발급에 `shop-1042-v1`이라는 요청 번호를 붙여 보겠습니다. 점원이 한 번 더 눌러도 이 번호는 유지합니다. 서버는 가게와 요청 번호의 조합에 유일성 제약을 두고 처음 받은 내용의 지문도 저장합니다. 이미 완료한 같은 요청이면 기존 발급 번호를 돌려주고, 처리 중이면 그 상태를 알려 줍니다. 같은 번호에 금액이나 내용이 다르면 충돌로 처리합니다. 정정 발급은 별도의 업무 요청입니다. [AWS의 멱등 API 설계](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

파일과 주문 데이터베이스를 따로 쓰면 사진 저장 직후 앱이 꺼지는 경우도 고려해야 합니다. 예를 들어 주문과 발급할 작업을 한 데이터베이스 트랜잭션에 기록하고, 작업자가 주문별 고유 위치에 사진을 저장한 뒤 내용과 주문이 일치할 때 완료를 기록할 수 있습니다. 다시 시작한 작업자는 남아 있는 사진과 지문을 먼저 대조합니다. 두 저장소 사이의 빈틈을 이렇게 메워야 합니다. 대기열에만 들어간 주문은 화면에도 ‘처리 중’으로 표시합니다. [트랜잭셔널 아웃박스와 중복 작업 처리](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

그렇다면 2초 안에 몇 번 다시 보내야 할까요? 연결, 첫 요청, 대기, 재시도에 쓸 시간을 모두 합쳐 2초 안에 들어가는지부터 봅니다. SDK와 앱이 각자 세 번씩 시도하면 저장소에는 최대 아홉 번이 도착합니다. 한 계층에서 일시적인 오류에 한해 횟수를 제한하고, 기다리는 간격을 점차 늘리되 조금씩 무작위로 흩어 줍니다. 시간이 다 되면 같은 번호로 결과를 조회할 길을 남깁니다. **결과를 모르는 주문을 새 주문으로 다시 발급하지 않습니다.** [시간 제한과 재시도를 정하는 방법](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

## 3. 저장 서버 b만 고장 났는지 확인하기

복제 풀에서 `size=3`, `min_size=2`로 설정했다고 가정합니다. PG는 함께 배치되고 복구되는 객체 묶음입니다. b가 빠지면 담당 OSD들이 이력을 맞추는 동안 해당 PG의 요청이 기다릴 수 있습니다. a와 c가 필요한 이력을 확인해 PG가 `active+undersized+degraded`라면 세 벌을 다 채우기 전에도 입출력이 가능할 수 있습니다. **사본 두 벌이 보인다는 숫자만으로 지금 쓸 수 있다고 판정할 수는 없습니다.** [풀의 복제 설정](https://docs.ceph.com/en/tentacle/rados/configuration/pool-pg-config-ref/) · [피어링과 PG 관찰](https://docs.ceph.com/en/tentacle/rados/operations/monitoring-osd-pg/)

여기서 더 까다로운 경우가 있습니다. b에 저장 장치와 계산대 VM이 함께 있었다면 a와 c가 아무리 빨리 응답해도 주문을 받을 앱이 사라졌습니다. 정비 전에 서버 이름 옆에 함께 멈출 역할도 적어 보세요. 가령 b에 MON 한 개와 유일한 출입구인 게이트웨이까지 있었다면 아래 세 줄을 모두 점검해야 합니다. [Ceph 구성 요소의 역할](https://docs.ceph.com/en/tentacle/architecture/)

| 함께 잃을 수 있는 것 | 미리 준비할 것 | 장애 중 볼 것과 다음 작업을 멈출 조건 |
| --- | --- | --- |
| [MON의 과반 합의](https://docs.ceph.com/en/tentacle/rados/operations/add-or-rm-mons/) | 클러스터 지도와 상태에 합의할 MON을 독립된 장애 영역에 분산. 3개라면 서로 통신하는 2개, 5개라면 3개가 필요 | 셋 중 둘만 남으면 과반은 유지되지만 한 대를 더 잃을 여유가 없다. 과반이 불안정하면 지도 변경과 새 클라이언트 연결을 신뢰하기 어려우므로 정비 보류 |
| [MGR의 관리·통계 기능](https://docs.ceph.com/en/tentacle/mgr/administrator/) | 관리 역할을 맡은 active와 인계할 standby를 서로 다른 호스트에 배치 | 활성 MGR 교체 뒤 통계 시각이 갱신되는지 확인. 그래프가 멎었을 때 외부 요청을 따로 확인하고 관측이 돌아오기 전 다음 변경 보류 |
| [네트워크와 게이트웨이](https://docs.ceph.com/en/tentacle/rados/configuration/network-config-ref/) | 앱에서 저장소까지 실제 포트·스위치·전원 경로를 따라가 공통 고장 지점을 찾고 대체 경로의 용량도 검증 | 한 경로를 잃은 상태에서 복구 트래픽까지 몰릴 때 손실·재전송과 발급 지연이 함께 늘면 다음 장비 정비 보류 |

클라이언트가 OSD와 직접 통신하는 길과 OSD끼리 복제·복구하는 길은 같은 네트워크를 쓸 수도 있습니다. 네트워크를 논리적으로 둘로 나눠도 두 회선이 같은 스위치에 꽂혀 있으면 함께 끊깁니다. 특히 d로 사본을 채우는 동안에는 **남은 경로 하나로 손님 요청과 복구를 동시에 감당할 수 있는지** 봅니다. DNS, 인증, 암호화 키 서비스, 주문 데이터베이스까지 새 연결에 필요한 공통 의존성도 확인합니다. [Ceph 네트워크 설계](https://docs.ceph.com/en/tentacle/rados/configuration/network-config-ref/) · [상태 경고가 뜻하는 것](https://docs.ceph.com/en/tentacle/rados/operations/health-checks/)

<a id="vm"></a>

## 4. VM의 디스크는 살아 있는데 계산대가 꺼졌다면

### QEMU가 RBD를 직접 열 때

[5강의 가상 디스크](lessons/05-rbd.md)를 쓰는 VM이 살아 있고 저장 서버 b만 빠졌다면 우선 그 VM 안에서 발급 지연과 쓰기 결과를 봅니다. QEMU는 `librbd`를 통해 OSD에 접근합니다. 앱의 쓰기 호출이 돌아온 뒤에도 데이터가 캐시에 남아 있을 수 있으므로, 저장 완료를 약속하는 시점에 데이터베이스의 커밋이나 파일의 `fsync`가 게스트와 QEMU를 거쳐 RBD까지 전달되는 설정인지 확인합니다. [QEMU와 RBD 캐시](https://docs.ceph.com/en/tentacle/rbd/qemu-rbd/) · [RBD 쓰기 정책](https://docs.ceph.com/en/tentacle/rbd/rbd-config-ref/)

VM을 실행하던 호스트 자체가 사라지면 이야기가 달라집니다. 관리망만 끊기고 원래 VM은 저장망에서 계속 쓰고 있을 수 있습니다. **이전 작성자가 더는 쓸 수 없도록 확실히 격리하는 일**을 펜싱(fencing)이라고 합니다. 장애 조치 담당자가 전원 차단 등으로 기존 인스턴스의 중단을 확인한 뒤 대체 호스트에서 디스크를 인계합니다. 확인할 수 없다면 같은 일반 파일 시스템을 두 VM에서 동시에 쓰도록 열지 않습니다. [RBD 잠금과 이전 클라이언트 차단](https://docs.ceph.com/en/tentacle/rbd/rbd-exclusive-locks/)

`exclusive-lock`이라는 이름도 주의해서 보세요. 기본 동작에서는 여러 클라이언트가 잠금을 협조적으로 주고받으며 번갈아 쓸 수 있습니다. 응답 없는 보유자의 잠금을 넘겨받을 때는 권한 있는 클라이언트가 MON에 이전 클라이언트의 차단을 요청하고 OSD에 변경된 지도가 반영되는 절차가 중요합니다. 이 잠금만으로 기존 VM의 종료나 주문 처리 주체가 하나임을 증명할 수 없습니다. [Ceph의 배타적 잠금 동작 원리](https://docs.ceph.com/en/tentacle/rbd/rbd-exclusive-locks/)

### OpenStack에서 Cinder와 Nova를 쓸 때

[9강의 예](lessons/09-integration.md)에서 Cinder 볼륨 `vol-17`이 어느 RBD 이미지에 해당하는지 찾았습니다. 여기에 그 볼륨을 붙인 Nova 인스턴스와 실행 호스트까지 적습니다. Cinder가 볼륨을 관리하고 Nova가 인스턴스를 관리합니다. 이미 연결된 디스크의 입출력은 QEMU가 직접 수행하므로 기존 주문은 처리되는데 새 호스트에서 볼륨 연결만 실패할 수도 있습니다. 대상 호스트의 Ceph 접근 경로와 libvirt 인증 정보까지 사전에 검증해야 합니다. [Ceph와 OpenStack 연결 구조](https://docs.ceph.com/en/tentacle/rbd/rbd-openstack/) · [Cinder RBD 드라이버](https://docs.openstack.org/cinder/latest/configuration/block-storage/drivers/ceph-rbd-volume-driver.html)

| 상황 | 선택과 확인 지점 |
| --- | --- |
| 원래 호스트가 정상인 계획 정비 | [라이브 마이그레이션](https://docs.openstack.org/nova/latest/admin/live-migration-usage.html) 가능 여부를 먼저 확인합니다. 전환 순간의 짧은 정지도 요청 기한에 포함합니다. 이동 후 실제 주문과 새 디스크 쓰기를 확인합니다. |
| 실행 호스트가 이미 고장 | [Nova의 장애 호스트 대피](https://docs.openstack.org/nova/latest/admin/evacuate.html)는 다른 호스트에서 인스턴스를 다시 구성합니다. 부팅 볼륨, 공유 디스크, 호스트에만 있던 로컬 데이터의 보존 범위가 다릅니다. 메모리에만 있던 작업은 주문 기록에서 대조합니다. |
| Nova에는 호스트가 내려갔다고 표시되지만 전원을 확인할 수 없음 | 대피를 보류합니다. `forced_down`은 관리자가 격리했음을 Nova에 알리는 표시입니다. 그 표시가 호스트 전원을 끄지는 않습니다. [Nova Compute API의 선행 조건](https://docs.openstack.org/api-ref/compute/#evacuate-server-evacuate-action) |
| 대피 요청은 성공했지만 앱이 안 뜸 | [Compute API 2.95 이상](https://docs.openstack.org/api-ref/compute/#evacuate-server-evacuate-action)에서 대피한 서버는 대상에서 정지 상태로 남습니다. 사용 중인 API 버전, 기동 담당자, 볼륨 연결, 앱 준비 상태를 순서대로 확인합니다. |

한 대뿐인 VM을 다시 부팅하는 시간은 손님이 기다리는 시간입니다. 부팅보다 짧은 응답 기한을 지키려면 다른 호스트에 이미 주문을 받을 앱이 있고, 그 앱이 사용할 주문 원장도 가용해야 합니다. 예컨대 앱 여러 대가 하나의 논리적 데이터베이스에 접속하고, 데이터베이스는 자체 복제와 안전한 주 서버 전환을 갖추는 식입니다. 동기 복제에서 대기 서버의 응답까지 기다리면 쓰기 지연이나 가용성에도 영향이 있습니다. [PostgreSQL의 대기 서버와 동기 복제](https://www.postgresql.org/docs/current/warm-standby.html)

<a id="csi"></a>

## 5. 쿠버네티스에서 파드가 새 노드로 가지 못한다면

`claim-shop`을 쓰던 파드의 노드가 `NotReady`로 바뀌었습니다. 대체 파드에는 기존 연결 때문에 볼륨을 붙일 수 없다는 `Multi-Attach` 이벤트가 보입니다. 이때 먼저 확인할 것은 **이전 노드의 전원과 저장망 연결**입니다. 제어 영역에서 노드가 안 보이더라도 그 노드의 프로그램이 RBD에 쓰고 있을 수 있습니다. [쿠버네티스의 비정상 노드 종료](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/) · [Ceph CSI의 RBD 연결](https://docs.ceph.com/en/tentacle/rbd/rbd-kubernetes/)

`ReadWriteOnce`는 한 노드에서 쓰도록 마운트하는 방식입니다. 같은 노드의 여러 파드가 함께 쓸 수 있습니다. 클러스터에서 한 파드만 쓰게 하려면 지원하는 CSI 환경의 `ReadWriteOncePod`를 검토합니다. 어느 경우든 관리 화면에서 이전 파드를 강제 삭제하면 실제 프로세스의 종료를 확인할 기회가 사라질 수 있습니다. 특히 StatefulSet은 같은 이름과 신원을 가진 두 인스턴스가 생기면 위험합니다. [볼륨 접근 모드](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) · [StatefulSet 파드 강제 삭제의 위험](https://kubernetes.io/docs/tasks/run-application/force-delete-stateful-set-pod/)

| 순서 | 확인할 증거 | 여기서 멈춰야 하는 경우 |
| --- | --- | --- |
| 1. 이전 주체 찾기 | [PVC → PV → CSI의 volumeHandle](lessons/09-integration.md)을 따라가 이전 파드·노드와 실제 RBD 이미지를 대조 | 이름이 비슷한 다른 볼륨이거나 이전 노드의 실제 상태를 모름 |
| 2. 격리 확인 | 전원 관리 기록 등으로 노드가 완전히 꺼졌고 재시작 중도 아님을 확인. [비정상 종료 절차](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/)에서 `node.kubernetes.io/out-of-service` 표시는 파드 강제 삭제와 볼륨 분리를 촉발할 수 있음 | 단지 통신만 끊겼거나 재부팅 중. 표시를 붙여서 전원을 차단할 수 있다고 가정하면 안 됨 |
| 3. 새 노드 인계 | 기존 연결 해제, 새 노드 연결·마운트, 앱의 복구 로그, [준비 상태 검사](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)와 실제 발급을 차례로 대조 | 기존 연결이 여전히 살아 있거나 파일 시스템 오류가 발생. 연결 기록 삭제나 잠금 해제로 건너뛰지 않음 |
| 4. 이전 노드 복귀 | 해당 배포판의 절차에 따라 이전 마운트와 세션이 남지 않았는지 확인. [Rook의 노드 손실 지침](https://rook.github.io/docs/rook/latest-release/Storage-Configuration/Block-Storage-RBD/block-storage/)에서는 표시를 해제하기 전에 완전한 전원 종료와 재기동이 필요 | 오래된 세션이나 매핑이 살아 있는지 불명확함 |

해당 기능을 켠 Rook·Ceph CSI 조합에서는 이전 클라이언트의 저장망 접근을 차단할 수 있습니다. 설치한 버전과 설정, 실제로 차단되는 주소 범위를 확인하세요. 특히 주소 대역을 공유하는 정상 노드까지 막히면 새 계산대도 영수증을 저장할 수 없습니다. 정비 시 동시에 내려갈 파드 수를 제한하는 PDB도 예고 없는 물리 장애를 막아 주지는 못합니다. [Rook의 네트워크 펜싱 설정](https://rook.io/docs/rook/v1.20/Storage-Configuration/Ceph-CSI/ceph-csi-drivers/) · [Ceph CSI의 차단 범위](https://ceph.github.io/ceph-csi/csi-addons/networkfence/) · [PDB의 적용 범위](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)

<a id="cephfs"></a>

## 6. CephFS에서 열어 둔 파일은 읽히는데 이름 변경이 멈췄다면

한 계산대는 이미 열어 둔 `receipt.jpg`를 보여 줍니다. 옆 계산대에서 [6강처럼](lessons/06-cephfs.md) 이름을 `paid.jpg`로 바꾸려니 기다리기만 합니다. 클라이언트가 캐시나 기존 권한으로 처리할 수 있는 일과, 이름·디렉터리를 담당하는 MDS와 새로 협의해야 하는 일이 다르기 때문입니다. 이때는 파일 내용과 이름 변경을 각각 시험합니다. [CephFS 문제 진단](https://docs.ceph.com/en/tentacle/cephfs/troubleshooting/)

MDS가 맡는 메타데이터 담당 구간을 랭크(rank)라고 합니다. 활성 MDS를 두 개로 늘려 각자 다른 구간을 담당하게 해도 한쪽이 사라졌을 때 대신할 여유가 생기지는 않습니다. 다른 호스트에 그 구간을 인계할 수 있는 대기 MDS를 준비합니다. `standby-replay`는 특정 랭크의 변경 기록을 미리 따라가 인계를 앞당길 수 있지만 다른 랭크의 빈자리까지 자유롭게 메울 수는 없습니다. [MDS 대기 방식과 배정 조건](https://docs.ceph.com/en/tentacle/cephfs/standby/)

인계 중에는 변경 기록을 재생하는 `up:replay`, 기존 클라이언트가 다시 연결되길 기다리는 `up:reconnect` 등을 거쳐 `up:active`로 돌아옵니다. 시험 폴더에서 고유한 파일을 만들고 닫은 뒤 이름을 바꿔 다른 클라이언트에서 새 이름으로 열어 봅니다. 응답을 놓쳤다면 두 이름 중 어느 쪽에 예상한 내용이 있는지부터 확인합니다. 재연결이 멎거나 인계할 MDS가 없으면 다음 작업을 멈춥니다. 클라이언트를 강제 퇴출하면 아직 반영하지 못한 쓰기가 유실될 수 있습니다. [MDS 전환 단계](https://docs.ceph.com/en/tentacle/cephfs/mds-states/) · [클라이언트 퇴출의 영향](https://docs.ceph.com/en/tentacle/cephfs/eviction/)

<a id="rgw"></a>

## 7. RGW 두 대가 있는데 업로드 주소가 하나라면

[7강의 가게](lessons/07-rgw.md)는 `shop` 버킷에서 `2026/receipt.jpg`를 읽습니다. RGW 두 대가 멀쩡해도 앱이 첫 번째 서버 주소만 바라보면 그 서버가 멈춘 순간 주문도 막힙니다. 반대로 손님에게 주소를 하나만 알려 줘도 그 주소를 여러 서버가 인계할 수 있습니다. **주소 개수보다 그 주소를 누가 계속 받아 주는지가 중요합니다.** [Cephadm의 RGW 고가용성 구성](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/)

| 끊긴 곳 | 정비 전에 준비할 것 | 장애 때 손님 경로에서 확인할 것 |
| --- | --- | --- |
| RGW 한 대 | 서로 다른 호스트의 RGW를 로드 밸런서 뒤에 두고 남은 서버가 피크 부하를 받을 수 있게 준비 | 응답하지 않는 서버가 대상에서 빠진 뒤에도 새 업로드와 다운로드가 기한 안에 되는가 |
| 로드 밸런서 한 대 | [Cephadm ingress](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/) 예에서는 여러 호스트의 HAProxy가 요청을 분배하고 Keepalived가 가상 IP(VIP)를 인계 | VIP 이동 후 기존 연결이 끊겼을 때 새 연결과 인증이 되는가 |
| 서비스 주소 자체 | 독립된 두 번째 접속 주소를 쓴다면 DNS, 인증서, 서명 설정, 같은 버킷에 대한 권한과 앱의 전환 기준까지 준비 | 실제 [SDK의 엔드포인트 설정](https://docs.aws.amazon.com/sdkref/latest/guide/feature-ss-endpoints.html)이 어디를 선택했는가. 두 주소가 결국 같은 장비를 지나지는 않는가 |

상태 확인 주소에서 HTTP 200을 받아도 손님의 서명된 업로드가 성공하리라는 보장은 없습니다. 시험용 고유 키로 올리고 새 연결에서 `GET`으로 본문을 받아 원본 지문과 비교합니다. `HEAD`는 본문을 주지 않습니다. 여러 조각으로 올린 객체의 `ETag`는 전체 파일의 MD5와 다를 수 있으므로 앱이 보관한 지문을 씁니다. 응답이 끊겼다면 같은 키와 버전의 결과를 조회한 뒤 재시도할지 정합니다. [RGW의 객체 API](https://docs.ceph.com/en/tentacle/radosgw/s3/objectops/) · [S3 멀티파트 ETag의 의미](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html) · [RGW의 S3 호환 범위](https://docs.ceph.com/en/tentacle/radosgw/s3/)

## 8. 가게가 있는 건물 전체가 멈췄다면

지금까지는 a, c, d와 주문 시스템이 남아 있었습니다. 이들이 모두 같은 건물에 있고 전원이 끊겼다면 다른 장소에서 영업을 재개할 계획이 필요합니다. 재해 복구(DR)에서는 **얼마 만에 다시 발급해야 하는가(RTO)**와 **어느 시점까지의 기록을 복구해야 하는가(RPO)**를 따로 정합니다. 손님에게 이미 발급했다고 답한 주문은 한 건도 잃으면 안 된다면, 비동기 복제 중에도 그 약속을 지킬 별도의 기록과 복구 수단이 있는지 따져야 합니다. [AWS의 재해 복구 목표](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/plan-for-disaster-recovery-dr.html)

| 방식 | 원격지에 남는 것 | 전환 전 확인할 것 |
| --- | --- | --- |
| [RBD 미러링](https://docs.ceph.com/en/tentacle/rbd/rbd-mirroring/) | 저널 또는 스냅샷을 따라 비동기로 복제한 이미지 | 마지막 반영 위치와 기존 주 이미지의 쓰기 중단. 양쪽을 독립적으로 쓰면 이력이 갈라질 수 있음 |
| [CephFS 스냅샷 미러링](https://docs.ceph.com/en/tentacle/cephfs/cephfs-mirroring/) | 선택한 디렉터리에서 원격으로 동기화가 끝난 스냅샷 | 마지막 완료 시점과 실제 복원할 경로. 이후 생성·변경된 파일은 별도로 대조 |
| [RGW 멀티사이트](https://docs.ceph.com/en/tentacle/radosgw/multisite/) | 다른 영역으로 동기화된 객체와 메타데이터 | 데이터와 메타데이터의 지연을 각각 확인. 여러 영역에서 쓰도록 구성할 수 있으므로 같은 주문의 충돌을 막을 정책도 필요 |
| [Ceph 스트레치 모드](https://docs.ceph.com/en/tentacle/rados/operations/stretch-mode/) | 두 데이터 사이트에 사본을 분산한 하나의 클러스터 | 제3 위치 중재 MON, 사이트 간 지연 시간, 지원하는 풀과 배치 제약을 사전에 검토. 중재 MON은 영수증 사본을 저장하지 않음 |

예를 들어 원격 주문 원장에는 1042번이 완료로 남았는데 사진은 1041번까지만 도착했다고 합시다. 원격 서버를 켠 순간을 복구 완료로 기록하면 1042번 손님의 문제를 놓칩니다. 원래 사이트에서 누가 계속 쓸 수 있는지 확인하고, 주문별로 마지막 일치 지점을 대조합니다. 누락분의 복원 방법과 허용 범위가 불분명하면 해당 주문의 재발급을 보류합니다. 원래 사이트로 돌아갈 때도 반대 방향 동기화와 쓰기 주체를 확인합니다. [미러링 장애 조치와 재동기화](https://docs.ceph.com/en/tentacle/rbd/rbd-mirroring/) · [RGW 동기화 상태](https://docs.ceph.com/en/tentacle/radosgw/multisite/)

## 9. 이제 다음 서버를 정비해도 될까?

처음 질문으로 돌아가 봅시다. 시간 초과가 난 1042번을 같은 요청 번호로 조회했더니 이미 발급한 사진이 한 장 있었습니다. 이때 점원은 그 사진을 다시 보여 주면 됩니다. 다만 처음 정한 2초를 넘겼다면 그 요청은 지연 목표를 놓친 한 건으로 남깁니다. **중복을 피한 것, 응답 기한을 지킨 것, 다음 고장을 견딜 수 있는 것은 각각 따로 기록합니다.** [멱등 요청 처리](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) · [서비스 수준 측정](https://sre.google/sre-book/service-level-objectives/)

| 지금 보이는 모습 | 가게의 판단 |
| --- | --- |
| 이전 사진은 읽히지만 새 발급이 멎거나 본문이 다름 | 정비를 멈추고 영향받은 주문을 식별합니다. 잘못된 쓰기가 우려되면 해당 쓰기를 보류하고 [장애별 대응](incidents.md)으로 넘어갑니다. |
| 발급은 되지만 지연과 재시도가 늘거나 관측 자료가 오래됨 | 다음 장비를 빼지 않습니다. 손님 요청과 [복구 트래픽](incidents.md#load), [남은 용량](incidents.md#capacity)을 함께 봅니다. [지연 시간과 포화도](https://sre.google/sre-book/monitoring-distributed-systems/) |
| 손님 요청이 안정됐지만 PG가 여전히 복구 중이거나 대기 MDS·대체 경로가 없음 | 영업은 이어 갈 수 있어도 추가 고장에 취약합니다. 사본과 대기 자원이 돌아오는지 [11강의 기준](lessons/11-recovery.md)으로 확인합니다. |
| 합의한 관찰 구간 동안 읽기·발급·내용 검증 통과, 미결 주문 대조 완료, 필요한 사본·과반·대기 자원과 여유 용량 확보 | 그때 다음 대상 하나의 영향을 다시 계산하고 [계획 정비](maintenance.md)로 넘어갑니다. |

여기서 ‘멈춘다’는 말은 우선 **다음 계획 변경을 보류한다**는 뜻입니다. 이미 진행 중인 사본 복구까지 일괄 중지하면 취약한 시간이 더 길어질 수 있습니다. 계산대의 기록과 저장소의 상태를 같은 시간대에 놓고, 어떤 위험이 커지는지부터 판단하세요. [OSD와 PG의 복구 과정](https://docs.ceph.com/en/tentacle/rados/operations/monitoring-osd-pg/) · [학습 순서로 돌아가기](learning-path.md)
