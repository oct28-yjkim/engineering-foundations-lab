# Ceph 용어 사전

[과정 소개](README.md) · [학습 순서](learning-path.md) · [문제 풀기](assessment.md)

영수증을 다시 열려는데 `ceph -s`에 낯선 단어가 여럿 보인다면, 먼저 두 가지만 구별해 보세요. **MON이 몇 개 모였는지**는 운영 결정을 내릴 수 있는지 알려 줍니다. **데이터 사본이 몇 개 남았는지**는 영수증을 얼마나 안전하게 보관하고 있는지 판단할 단서입니다. 둘 다 숫자가 3일 수 있지만 세고 있는 대상이 다릅니다.

## 누가 사진을 보관할까요?

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 호스트 | Host | 여러 디스크를 연결할 수 있는 서버 한 대입니다. | [00](lessons/00-why-ceph.md) |
| 클러스터 | Cluster | 서로 통신하며 저장 공간을 함께 제공하는 서버들의 모임입니다. | [00](lessons/00-why-ceph.md) |
| 사본 | Replica | 같은 내용을 보관하는 한 벌입니다. 세 사본이면 원본을 포함해 총 세 벌입니다. | [00](lessons/00-why-ceph.md) |
| MON | Monitor | 어떤 서버와 저장 장치가 참여하는지 등 클러스터의 상태를 기록하고 다른 MON과 합의합니다. | [01](lessons/01-components.md) |
| 정족수 | Quorum | 합의에 필요한 수입니다. MON 세 개라면 두 개 이상이 서로 통신하며 합의할 수 있어야 합니다. | [01](lessons/01-components.md) |
| MGR | Manager | 사용량과 성능 등의 정보를 모으고 대시보드 같은 관리 기능을 제공합니다. | [01](lessons/01-components.md) |
| OSD | Object Storage Daemon | 저장 장치에 객체를 쓰고 읽으며 다른 OSD와 복제·복구를 맡는 프로그램입니다. | [01](lessons/01-components.md) |
| RADOS | Reliable Autonomic Distributed Object Store | Ceph에서 객체를 나눠 보관하는 기반입니다. 가상 디스크와 공유 폴더도 이 위에 데이터를 저장합니다. | [02](lessons/02-rados.md) |
| 객체 | Object | 이름을 붙여 읽고 쓰는 데이터 단위입니다. 사진 한 장이 내부 객체 여러 개로 나뉠 수도 있습니다. | [02](lessons/02-rados.md) |

## 어느 디스크를 골라 몇 벌을 둘까요?

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 풀 | Pool | 객체를 모아 두고 보호 방식과 배치 규칙을 정하는 구역입니다. | [02](lessons/02-rados.md) |
| CRUSH | Controlled Replication Under Scalable Hashing | 장치의 위치, 가중치, 배치 규칙 등을 바탕으로 데이터를 맡길 OSD를 계산하는 방법입니다. | [03](lessons/03-crush.md) |
| 장애 도메인 | Failure domain | 고장 하나에 함께 영향을 받는 범위입니다. 서버 전원 고장에 대비하려면 사본을 서로 다른 서버에 둡니다. | [03](lessons/03-crush.md) |
| PG | Placement group | 같은 풀의 객체들을 묶어 어느 OSD들이 맡을지 정하고 복구 상태를 추적하는 단위입니다. | [04](lessons/04-pools.md) |
| `size` | Replica count | 복제 풀에서 정상 상태를 목표로 유지할 사본 수입니다. | [04](lessons/04-pools.md) |
| `min_size` | Minimum size | 복제 풀에서 읽기·쓰기를 허용하기 위해 필요한 최소 사본 수입니다. 해당 PG의 상태도 함께 확인합니다. | [04](lessons/04-pools.md) |
| EC | Erasure coding | 데이터를 여러 조각으로 나누고 일부가 사라져도 복원할 수 있게 추가 조각을 만듭니다. | [04](lessons/04-pools.md) |
| `k+m` | Data and coding chunks | EC에서 데이터 조각 수와 복구용 조각 수를 적은 표기입니다. 4+2라면 총 여섯 조각입니다. | [04](lessons/04-pools.md) |

## 앱에서 어떤 이름을 쓰나요?

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| RBD | RADOS Block Device | 가상 머신 등에 디스크처럼 연결해 정해진 위치부터 원하는 길이만큼 읽고 쓸 수 있습니다. | [05](lessons/05-rbd.md) |
| 오프셋 | Offset | 시작점에서 얼마나 떨어졌는지 나타냅니다. 첫 바이트의 위치는 0입니다. | [05](lessons/05-rbd.md) |
| CephFS | Ceph File System | 여러 컴퓨터에서 디렉터리와 파일을 경로로 찾아 함께 쓰는 파일 시스템입니다. | [06](lessons/06-cephfs.md) |
| MDS | Metadata Server | CephFS에서 이름, 권한, 디렉터리 구조 등 파일을 찾고 다루는 데 필요한 정보를 관리합니다. | [06](lessons/06-cephfs.md) |
| RGW | RADOS Gateway | 앱에서 보낸 S3 호환 요청 등을 받아 Ceph에 객체를 저장하고 꺼내 줍니다. | [07](lessons/07-rgw.md) |
| 버킷과 키 | Bucket and key | S3에서 객체를 모아 두는 곳과 그 안에서 객체를 찾는 이름입니다. 예시에서는 `shop`과 `2026/receipt.jpg`입니다. | [07](lessons/07-rgw.md) |
| 접두어 | Prefix | 키의 앞부분입니다. `2026/`을 지정하면 이 문자열로 시작하는 키만 고릅니다. | [07](lessons/07-rgw.md) |
| cephadm | cephadm | Ceph를 처음 구성하고 각 서버에서 실행할 서비스를 컨테이너로 배치하고 관리하는 도구입니다. | [08](lessons/08-cluster.md) |
| Cinder | OpenStack Block Storage | OpenStack에서 가상 머신에 연결할 볼륨을 관리하는 서비스입니다. 실제 저장 공간으로 RBD를 쓸 수 있습니다. | [09](lessons/09-integration.md) |
| PVC | PersistentVolumeClaim | Kubernetes에서 앱에 필요한 저장 공간을 요청하는 문서입니다. | [09](lessons/09-integration.md) |
| PV | PersistentVolume | Kubernetes에서 실제로 할당한 저장 공간을 가리키는 자원입니다. PVC에 연결됩니다. | [09](lessons/09-integration.md) |
| CSI | Container Storage Interface | Kubernetes 같은 시스템에서 저장 장치 드라이버에 볼륨 생성과 연결 등을 요청할 때 쓰는 공통 규격입니다. | [09](lessons/09-integration.md) |

## 응답이 느리거나 복구 중이면 무엇을 볼까요?

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지연 시간 | Latency | 요청을 보내고 응답을 받기까지 걸린 시간입니다. 어느 지점에서 재는지도 확인하세요. | [10](lessons/10-monitoring.md) |
| p95 | 95th percentile | 짧은 시간부터 정렬해 95% 지점에서 읽은 값입니다. 이 실습의 계산법으로는 20건 중 19번째입니다. | [10](lessons/10-monitoring.md) |
| `up`과 `in` | Up and in | `up`은 OSD가 동작 중인지, `in`은 배치 대상에 포함되는지 알려 줍니다. 한쪽 상태만으로 다른 쪽을 단정할 수 없습니다. | [11](lessons/11-recovery.md) |
| `active+clean` | Active and clean | PG가 요청을 처리할 수 있고 필요한 사본들이 올바른 위치에서 최신 상태를 갖춘 경우입니다. | [11](lessons/11-recovery.md) |
| `degraded` | Degraded | 필요한 사본이나 조각의 일부가 없거나 최신 상태를 따라잡지 못했습니다. 요청이 성공해도 나타날 수 있습니다. | [11](lessons/11-recovery.md) |
| 복구 | Recovery | 유효한 데이터에서 빠지거나 뒤처진 내용을 채워 필요한 사본을 되찾는 과정입니다. | [11](lessons/11-recovery.md) |
| 백필 | Backfill | 새 OSD가 한 PG를 맡을 때처럼, 많은 객체를 훑어 대조하며 필요한 내용을 채워 넣는 작업입니다. | [11](lessons/11-recovery.md) |

[서버 스위치 실험으로 돌아가기](lessons/00-why-ceph.md) · [Ceph 공식 용어 사전](https://docs.ceph.com/en/tentacle/glossary/)
