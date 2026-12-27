# Ceph 학습 순서 — 저장한 사진을 다시 꺼낼 때까지

<!-- reading:start -->

<a id="read"></a>

## 복제본 세 개가 모두 동시에 사라질 수 있을까?

**Can three replicas fail together?**

**해설 / Reading**　입문 / Intro

서로 다른 디스크 세 개에 쓴 영수증도 모두 같은 서버에 있다면 전원을 내리는 순간 함께 읽을 수 없게 됩니다.

Three copies on separate disks can all become unavailable when their shared host loses power.

서버 단위 장애를 견디려면 사본이 어느 서버에 놓였는지 봐야 합니다. 디스크 개수와 독립적으로 실패할 수 있는 단위인 장애 영역의 수를 나눠 세세요.

To survive a host failure, inspect where the replicas landed. Count independent failure domains as well as disks.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

장애 전후 배치와 복구 기록에서 같은 장애 영역에 놓인 사본을 찾는다.

Compare placement before and after recovery and identify shared failure domains.

[과제 자료 / Exercise material](lessons/11-recovery.md) · [원리 더 읽기 / Further reading](lessons/00-why-ceph.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [Ceph 소개](README.md) · [실습 준비](labs/README.md) · [용어 사전](glossary.md)

**[00강의 서버 a를 먼저 꺼 보세요.](lessons/00-why-ceph.md)** 똑같이 사본을 세 개 두었는데 한쪽에서는 한 개도 읽지 못하고 다른 쪽에서는 여전히 두 개를 읽을 수 있습니다. 왜 이런 차이가 생길까요? 컴퓨터가 한 대뿐이어도 아래 모든 강의의 기본 예제를 따라갈 수 있습니다.

## 사본을 어디에 둘까요?

| 글 | 직접 해 볼 일 |
| --- | --- |
| [00 영수증을 세 번 저장해도 못 읽는 이유](lessons/00-why-ceph.md) | 서버를 껐다 켜며 어느 디스크에 접근할 수 있는지 셉니다. |
| [01 누가 지도를 관리하고 누가 데이터를 저장할까](lessons/01-components.md) | MON 세 개 중 몇 개가 응답해야 과반수인지 구합니다. |
| [02 RADOS에서 이름이 같은 사진 찾기](lessons/02-rados.md) | 서로 다른 풀에서 같은 이름을 읽고 내용의 길이를 비교합니다. |
| [03 CRUSH와 사본 배치](lessons/03-crush.md) | 디스크가 두 개인 서버에서 한 곳만 고른 이유를 설명합니다. |
| [04 풀과 배치 그룹, 복제와 이레이저 코딩](lessons/04-pools.md) | 원본 12 GiB를 지키는 두 가지 방식의 공간을 계산합니다. |

## 저장 공간을 어떤 모습으로 꺼내 쓸까요?

업무에 맞는 글부터 읽어도 됩니다. 같은 저장 기반 위에 서로 다른 사용 방법을 제공하므로, 가상 디스크에서 출발해 꼭 파일 시스템과 객체 저장소를 차례로 설치할 필요는 없습니다.

| 글 | 직접 해 볼 일 |
| --- | --- |
| [05 RBD 가상 디스크에서 데이터 읽기](lessons/05-rbd.md) | 여섯 바이트를 읽을 때 객체 두 개에 걸치는 구간을 구합니다. |
| [06 CephFS에서 이름과 내용 구분하기](lessons/06-cephfs.md) | 파일 이름을 바꾸고 이전 경로와 내용을 비교합니다. |
| [07 RGW로 사진 목록 찾기](lessons/07-rgw.md) | 객체 세 개 중 이름이 `2026/`으로 시작하는 두 개를 찾습니다. |

## 준비하고 연결하고 복구하기

| 글 | 직접 해 볼 일 |
| --- | --- |
| [08 cephadm으로 클러스터 구축하기](lessons/08-cluster.md) | 예시 장비 목록에서 사용 중인 디스크를 발견하면 멈춥니다. 실제 구축은 선택입니다. |
| [09 OpenStack과 Kubernetes에서 RBD 추적하기](lessons/09-integration.md) | 앱이 요청한 이름과 실제 저장 위치를 차례로 연결합니다. |
| [10 평균만으로 보이지 않는 느린 요청](lessons/10-monitoring.md) | 응답 시간 20개로 평균과 95번째 백분위수를 구합니다. |
| [11 주문을 계속 받으면서 Ceph 디스크를 바꿀 수 있을까?](lessons/11-recovery.md) | 사본을 복구하는 동안 들어온 주문이 제시간에 한 번씩만 처리됐는지 대조합니다. |

## 서버가 일하는 동안 프로세스를 바꾸기

**[12 영수증을 발급하는 중에 Ceph 프로세스 하나를 바꿔도 될까?](lessons/12-daemons.md)**

1. [역할별 요건](lessons/12-daemons.md)에서 누구에게 일을 넘기고 무엇을 확인할지 정합니다.
2. [Docker 프로세스 실험](labs/process.md)에서 한 번에 하나를 바꿉니다. [결과표](labs/validation.md#live)에서는 응답 기한과 내용 일치를 따로 읽습니다.
3. 별도 실습망에서는 [MON·MGR·OSD 변경](labs/control.md) 또는 [MDS·RGW·HAProxy·Keepalived 전환](labs/access.md)을 진행합니다.

## 11강에서 이어 읽는 무중단 정비와 복구

처음에는 [가상 주문 다섯 건](labs/handoff.html)을 비교해 보세요. 실제 상황에서는 아래에서 지금 겪고 있는 문제를 골라 읽어도 좋습니다.

- [정비를 계획 중이라면](maintenance.md) 재부팅, 디스크 교체, 호스트 퇴역의 차이를 확인합니다.
- [이미 고장이 났다면](incidents.md) 추가 변경을 멈출 조건을 확인하고 재배치가 느려진 지점을 찾습니다.
- [서버는 정상인데 앱이 멈춘다면](continuity.md) RBD, OpenStack, Kubernetes, CephFS, RGW에서 요청이 지나가는 길을 확인합니다.
- [작업 결과를 판정하려면](rehearsal.md) 관측 기록에서 지연, 중복, 시간 초과, 관측 공백을 구별합니다.

[마지막 문제 풀기](assessment.md) · [기본 실습 검증 기록](labs/validation.md)
