# 08. Ceph 서버 세 대를 등록했는데 저장할 곳은 왜 없을까?

[← 07 객체 게이트웨이](07-rgw.md) · [학습 순서](../learning-path.md) · [09 OpenStack과 Kubernetes →](09-integration.md)

지금까지 살펴본 영수증 보관 서비스를 작은 실습 환경에 올려 본다고 해 봅시다. 가상 머신 세 대를 준비하고 Ceph에 등록했습니다. 호스트 목록에는 세 대가 모두 보입니다. 그런데 데이터를 담을 디스크를 관리하는 프로그램은 아직 하나도 없습니다. 설치에 실패한 걸까요?

서버 한 대에는 운영체제가 들어 있는 디스크도 있고, 다른 용도로 쓰는 디스크도 있습니다. 서버를 관리할 수 있게 됐다는 사실만으로 어느 디스크에 데이터를 써도 되는지는 알 수 없습니다. 이 차이를 확인하려고 먼저 **서버 세 대 중 한 대에서만 데이터 디스크가 이미 사용 중인 상황**을 만들어 봅니다.

[기본 실습](#lab-8-1-디스크-하나가-이미-사용-중이라면)은 내 컴퓨터에서 파이썬으로 끝납니다. 실제 설치는 뒤의 선택 과정입니다. [용어 사전](../glossary.md) · [Ceph Tentacle 설치](https://docs.ceph.com/en/tentacle/cephadm/install/) · [호스트 등록](https://docs.ceph.com/en/tentacle/cephadm/host-management/) · [디스크 조건](https://docs.ceph.com/en/tentacle/cephadm/services/osd/)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 호스트 | 작업실 | Ceph 프로세스가 실행될 서버. 여기서는 가상 머신 한 대 |
| cephadm | 설치 담당자 | Ceph 구성 요소를 서버마다 컨테이너로 설치하고 관리하는 도구 |
| 모니터(MON) | 공동 장부 | 클러스터 구성과 상태 정보를 합의해 관리하는 프로세스 |
| 관리자(MGR) | 업무 조정실 | 상태 정보를 모으고 호스트·서비스 배치 같은 관리 작업을 처리 |
| OSD | 창고 담당자 | 디스크에 데이터를 저장하고 복제·복구를 수행하는 프로세스 |
| 정족수(quorum) | 의결에 필요한 인원 | 모니터들이 합의에 필요한 과반수를 확보한 상태. 3개라면 최소 2개 |

## 2. 구조

**그림 8-1. 물리 구조: 실습용 가상 머신 세 대와 각각의 새 전용 디스크**

```mermaid
flowchart TB
    NET["격리된 실습망"]
    NET --- A["a · 192.168.56.11"]
    NET --- B["b · 192.168.56.12"]
    NET --- C["c · 192.168.56.13"]
    A --- DA["새 디스크 · lab-ceph-a"]
    B --- DB["새 디스크 · lab-ceph-b"]
    C --- DC["새 디스크 · lab-ceph-c"]
```

운영체제 디스크는 그림에서 생략했습니다. 세 가상 머신이 같은 물리 컴퓨터에 있으면 그 컴퓨터가 꺼질 때 모두 멈춥니다.

**그림 8-2. 논리 구조: 서버 등록과 데이터 저장 준비를 따로 확인하는 이유**

```mermaid
flowchart TB
    MGR["MGR의 cephadm 모듈"] --> LIST["관리 대상 호스트 a, b, c"]
    LIST --> INV["호스트마다 장치 목록 확인"]
    INV --> CHOICE["운영자가 새 전용 디스크를 개별 지정"]
    CHOICE --> OSD["OSD 3개 · 호스트마다 1개"]
    MON["MON 정족수"] --> MAP["클러스터 상태 지도"]
    OSD --> MAP
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 첫 호스트에서 시작해 저장 장치를 등록하기까지**

```mermaid
sequenceDiagram
    participant U as 실습자
    participant A as 호스트 a
    participant M as MGR
    participant H as 각 호스트
    U->>A: 첫 MON과 MGR 시작
    U->>M: b와 c 등록
    M->>H: 장치 목록 수집
    H-->>U: 호스트별 경로와 사용 가능 여부
    U->>U: 새 디스크의 일련번호와 용도 대조
    U->>M: 확인한 디스크 한 개 지정
    M->>H: 해당 장치에 OSD 배포
```

1. 첫 호스트에서 클러스터를 만들면 클러스터 식별자와 관리 설정이 생깁니다.
2. 다른 호스트를 등록하면 장치 목록을 조회할 수 있습니다. 사용 가능하다는 표시는 Ceph의 기술적 판단입니다. 그 장치를 써도 된다는 확인은 실습자가 따로 합니다.
3. 새 디스크마다 OSD를 배포한 뒤 모니터의 합의 상태와 OSD 상태를 별개로 확인합니다.

## 4. 기능 한눈에

| 확인할 것 | 명령 | 읽을 항목 |
| --- | --- | --- |
| 서버가 등록됐나 | `ceph orch host ls` | 호스트 이름, 주소, 오프라인 표시 |
| 디스크를 쓸 수 있나 | `ceph orch device ls --wide` | 호스트, 장치 경로, 사용 가능 여부, 거절 이유 |
| 모니터가 합의에 참여하나 | `ceph quorum_status` | `quorum_names` |
| OSD가 어디에 있나 | `ceph osd tree` | 호스트별 OSD, 상태와 가중치 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　노드별 데몬 역할 → 제어와 데이터 처리의 담당 위치

1. **Skydive에 요청** “이 실습에서 ‘노드별 데몬 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 8-1. 디스크 하나가 이미 사용 중이라면’입니다.
3. **결과 확인** **제어와 데이터 처리의 담당 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 호스트가 세 대라면 OSD도 세 개일까요?

실행기 계획 · 출력 대조 1 / 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 8-1. 디스크 하나가 이미 사용 중이라면

[실습 안내](../labs/README.md)에 따라 저장소 최상위 폴더에서 실행합니다. 이 모형은 준비된 예시 목록만 읽습니다. 실제 디스크를 조사하거나 변경하지 않습니다. 서버 수는 그대로 두고 c의 디스크 상태만 바꿉니다.

```bash
python3 distributed-storage/ceph/labs/demo.py 08
```

예상 출력

<!-- lab: expect -->
```text
후보 호스트 a, b, c | 준비 3/3
c의 디스크 사용 중 | 준비 2/3 | 중단
```

두 번째 줄에서도 서버는 세 대입니다. 하지만 이 실습은 **서로 다른 호스트 세 곳에 한 개씩** 저장할 계획이므로 준비된 곳이 두 곳뿐이면 멈춥니다. a에 새 디스크를 하나 더 달아도 이 조건은 충족되지 않습니다. 여기서 기본 실습을 마쳐도 됩니다.

### LAB 8-2. 선택 실습용 가상 머신 준비

**아래는 실제 시스템에 변경을 가하는 별도 절차입니다.** [Tentacle 20.2 계열](https://docs.ceph.com/en/tentacle/releases/tentacle/) 기준이며 이 교재에서 실행을 검증한 범위는 위 파이썬 모형까지입니다. 다음 조건을 모두 만족할 때만 진행하세요.

- 기존 환경과 분리한 **폐기 가능한 새 Linux 가상 머신 세 대**만 씁니다. 호스트 이름은 `a`, `b`, `c`로 하고 그림 8-1의 주소를 각각 할당합니다. 같은 실습망에서 이름과 IP가 서로 맞아야 합니다. 외부에 관리 포트를 공개하지 않습니다.
- 예시 자원은 호스트마다 4 vCPU, 메모리 8GiB, 새 OS 디스크 1개와 **방금 추가한 빈 데이터 전용 가상 디스크 1개**(32GiB)입니다. 기존 디스크·실물 장치·공유 볼륨을 연결하지 않습니다. 새 전용 디스크에 그림의 고유 일련번호를 설정하고, 하이퍼바이저의 장치 목록을 보관합니다.
- 각 호스트에 Python 3, systemd, Docker 또는 호환되는 Podman, LVM2, 시간 동기화와 SSH가 필요합니다. a에서 b와 c로 실습 전용 관리자 키 접속이 이미 허용된 환경을 사용합니다. 접속 정책을 완화하지 마세요.
- a에는 [공식 설치 절차](https://docs.ceph.com/en/tentacle/cephadm/install/)에 따라 Tentacle용 `cephadm`과 `ceph-common`을 같은 20.2 패치 버전으로 준비합니다. 아래 예시는 20.2.5입니다. 각 호스트가 지정된 컨테이너 이미지를 받을 수 있어야 합니다.

각 가상 머신에서 다음을 실행합니다. 가상 머신 관리자 화면의 일련번호·용량과 대조해 OS 디스크와 새 데이터 디스크를 구별합니다. 새 디스크에 자식 파티션·파일 시스템·마운트 위치가 있거나 출처가 불명확하면 중단합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
hostname
ip -br addr
timedatectl status
lsblk -o NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,SERIAL
```

### LAB 8-3. 첫 호스트에서 클러스터 만들기

이제부터 명령은 가상 머신 **a의 실습용 관리자 셸**에서 한 묶음씩 실행합니다. 예시 주소와 환경이 일치하는지 먼저 확인하세요. 대시보드와 추가 모니터링 서비스는 생략합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
cephadm --image quay.io/ceph/ceph:v20.2.5 bootstrap --mon-ip 192.168.56.11 --skip-dashboard --skip-monitoring-stack
ceph -s
```

첫 MON과 MGR가 보이고 OSD는 아직 0개일 수 있습니다. 이후 접속할 두 VM의 SSH 호스트 지문을 가상 머신 콘솔과 대조한 뒤 클러스터의 **공개 키**를 각각 등록합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ssh-copy-id -f -i /etc/ceph/ceph.pub root@192.168.56.12
ssh-copy-id -f -i /etc/ceph/ceph.pub root@192.168.56.13
ceph orch host add b 192.168.56.12
ceph orch host add c 192.168.56.13
ceph orch host ls
ceph orch device ls --wide --refresh
```

호스트마다 장치가 나타날 때까지 기다립니다. 결과가 비어 있으면 잠시 뒤 다시 조회합니다. [모니터 배치](https://docs.ceph.com/en/tentacle/cephadm/services/mon/)는 같은 서브넷에서 자동으로 진행될 수 있습니다.

### LAB 8-4. 새 전용 디스크를 한 대씩 확인해 등록하기

**OSD를 만들면 선택한 디스크에 Ceph가 데이터를 기록합니다.** 앞에서 새로 만든 전용 디스크만 사용합니다. 세 VM에서 각각 새 디스크의 경로가 `/dev/vdb`이고, 일련번호가 호스트별로 정확히 `lab-ceph-a`, `lab-ceph-b`, `lab-ceph-c`이며, 장치 목록의 해당 행에 `Available`이 `Yes`인 경우만 아래 예시와 일치합니다. 하나라도 다르면 여기서 멈추세요. 기존 디스크를 비워 조건에 맞추지 않습니다.

먼저 a만 등록하고 결과를 확인합니다. 아래 예시에서는 장치가 바뀌었을 가능성에 대비해 직전에 일련번호도 대조합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
test "$(hostname)" = a && test "$(lsblk -dn -o SERIAL /dev/vdb)" = lab-ceph-a && ceph orch daemon add osd a:/dev/vdb
ceph osd tree
```

a 아래에 OSD 하나가 보이면 b, c도 각각 자신의 가상 머신 화면과 장치 목록을 다시 대조합니다. **각 줄을 따로** 실행하고 매번 해당 호스트에 OSD가 하나 생겼는지 확인한 뒤 넘어갑니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
test "$(ssh root@192.168.56.12 lsblk -dn -o SERIAL /dev/vdb)" = lab-ceph-b && ceph orch daemon add osd b:/dev/vdb
ceph osd tree
```

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
test "$(ssh root@192.168.56.13 lsblk -dn -o SERIAL /dev/vdb)" = lab-ceph-c && ceph orch daemon add osd c:/dev/vdb
ceph osd tree
ceph quorum_status --format json-pretty
ceph -s
ceph health detail
```

목표는 모니터 세 대가 정족수에 참여하고, 호스트마다 OSD 하나씩 모두 `up`과 `in`으로 보이는 상태입니다. 경고가 남아 있다면 내용을 기록하고 원인을 확인하세요. 실습을 마치면 실습망 관리자와 정한 가상 머신 보관·종료 절차를 따릅니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 장치가 비어 보임 | 기존 데이터의 존재 여부를 표 한 장으로 단정할 수 없음 | 하이퍼바이저에서 새로 만든 전용 장치만 사용 |
| 같은 물리 호스트의 VM 세 대 | 호스트 장애를 함께 겪음 | 여기서는 배치만 연습 |
| `--skip-monitoring-stack` 사용 | Prometheus·Grafana 자동 배포 생략 | [10강](10-monitoring.md)의 기본 실습과 CLI 사용 |

## 7. 문제 해결

| 증상 | 먼저 의심할 것 | 확인 |
| --- | --- | --- |
| 호스트 등록 실패 | 이름 불일치, 키 권한, 시간 동기화 | 각 VM의 `hostname`, `timedatectl status` |
| 디스크가 사용 불가 | 이미 사용 중이거나 크기·장치 조건 미충족 | `ceph orch device ls --wide`의 거절 사유를 읽고 중단 |
| 모니터가 하나만 보임 | 배치 진행 중이거나 관리망이 다름 | `ceph orch ps`와 `ceph mon stat` |

## 8. 확인 문제

1. 호스트가 세 대라면 OSD도 세 개일까요?
2. c 대신 a에 OSD를 두 개 만들면 어떤 조건이 달라질까요?
3. 모니터 세 대 중 두 대가 합의하면 데이터도 세 벌일까요?

<details markdown="1">
<summary>답과 이유</summary>

1. 등록된 호스트 수와 배포된 OSD 수는 따로 확인합니다.
2. OSD는 세 개여도 저장할 수 있는 호스트는 두 대입니다. 한 호스트가 멈추면 디스크 두 개를 함께 잃을 수 있습니다.
3. 정족수는 클러스터 상태를 합의할 수 있는지 알려 줍니다. 데이터 복제 상태는 배치 그룹별로 따로 봅니다.

</details>

[← 07 객체 게이트웨이](07-rgw.md) · [학습 순서](../learning-path.md) · [09 OpenStack과 Kubernetes →](09-integration.md)
