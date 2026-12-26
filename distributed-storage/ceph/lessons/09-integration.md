# 09. 가상 머신과 파드가 쓰는 디스크를 Ceph에서 찾는 법

[← 08 클러스터](08-cluster.md) · [학습 순서](../learning-path.md) · [10 성능 관찰 →](10-monitoring.md)

쇼핑몰 운영팀에서 “주문 데이터가 든 디스크가 느려요”라고 연락했다고 가정해 봅시다. 한 사람은 OpenStack에서 본 볼륨 이름을, 다른 사람은 Kubernetes에서 본 저장 공간 요청 이름을 알려 줍니다. Ceph의 디스크 목록에 가 보니 어느 이름도 없습니다. 두 사람이 엉뚱한 디스크를 보고 있었을까요?

가상 머신을 관리하는 쪽과 저장 공간을 관리하는 쪽은 같은 디스크에 서로 다른 이름을 붙일 수 있습니다. 이름 사이를 연결해 주는 기록을 찾으면 됩니다. 이번에는 저장 공간을 새로 만들지 않고 **이미 연결된 디스크 한 개가 어디에 있는지** 거꾸로 따라갑니다.

[용어 사전](../glossary.md) · [OpenStack의 Cinder 강의](../../../provisioning/openstack/lessons/06-cinder.md) · [Ceph와 OpenStack](https://docs.ceph.com/en/tentacle/rbd/rbd-openstack/) · [Ceph와 Kubernetes](https://docs.ceph.com/en/tentacle/rbd/rbd-kubernetes/)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| RBD 이미지 | 가상 하드디스크 | Ceph가 블록 단위로 읽고 쓸 수 있게 제공하는 저장 공간 |
| 풀(pool) | 보관 구역 | RBD 이미지가 들어 있는 논리적 저장 영역 |
| Cinder | 디스크 대여 창구 | 가상 서버에 연결할 디스크를 만들고 관리하는 OpenStack 서비스 |
| Nova | 가상 머신 담당자 | OpenStack에서 가상 머신을 실행하고 볼륨 연결을 조정하는 서비스 |
| PVC | 사용 신청서 | Kubernetes에서 앱이 요청한 저장 공간 |
| PV | 배정 기록 | 요청에 연결된 실제 저장 공간을 가리키는 Kubernetes 객체 |
| CSI | 공통 접수 양식 | Kubernetes와 저장 장치 드라이버가 작업을 주고받는 규약 |
| StorageClass | 신청서의 유형 | 어떤 드라이버와 설정으로 새 볼륨을 만들지 지정하는 리소스 |

## 2. 구조

**그림 9-1. 물리 구조: 가상 머신과 파드가 각자의 RBD 이미지를 사용하는 예**

```mermaid
flowchart TB
    A["OpenStack 컴퓨트 서버"] --> Q["가상 머신의 디스크 연결 · QEMU와 librbd"]
    B["Kubernetes 워커"] --> K["파드의 볼륨 연결 · 노드의 RBD 장치"]
    Q --> C["Ceph OSD들"]
    K --> C
```

이 구성에서 Cinder와 CSI는 디스크를 만들고 연결하는 과정을 조정합니다. 앱이 파일을 저장할 때마다 Cinder API로 그 파일을 보내는 구조라면 저장 요청 한 번에 관리 서버가 얼마나 바빠질지 상상해 보세요. 실제 데이터는 위 그림의 컴퓨트 서버나 워커에서 Ceph로 오갑니다.

**그림 9-2. 논리 구조: 관리 기록으로 이미지 이름을 찾는 두 경로**

```mermaid
flowchart TB
    V["Cinder 볼륨 ID"] --> R["RBD 백엔드와 볼륨 연결 기록"]
    R --> I["volumes 풀의 이미지"]
    Q["네임스페이스와 PVC"] --> P["연결된 PV"]
    P --> D["CSI 드라이버와 볼륨 식별자"]
    D --> K["kube 풀의 이미지"]
```

## 3. 동작 흐름

**그림 9-3. 동작 흐름: Kubernetes가 저장 공간 요청을 연결하는 과정**

```mermaid
sequenceDiagram
    participant A as 앱 담당자
    participant K as Kubernetes
    participant C as Ceph CSI
    participant R as Ceph
    A->>K: PVC 생성
    K->>C: StorageClass에 따라 볼륨 요청
    C->>R: 풀에 RBD 이미지 생성
    R-->>C: 이미지 생성 결과
    C-->>K: 볼륨 식별자 반환
    K->>K: PV와 PVC 연결
    K->>C: 워커에서 볼륨 사용 준비
    C-->>K: 연결 결과
```

1. 이 그림은 동적 할당 예시입니다. 스토리지 클래스 설정에 따라 파드가 배치될 때까지 볼륨 준비를 미룰 수 있습니다.
2. PV의 `volumeHandle`은 CSI 드라이버가 알아보는 [볼륨 식별자](https://kubernetes.io/docs/concepts/storage/volumes/#csi)입니다. 설치 환경에 따라 이미지 이름을 알아내려면 드라이버의 생성 기록까지 확인해야 합니다.
3. OpenStack에서는 Cinder가 선택한 저장소와 볼륨의 연결 기록이 비슷한 단서입니다. 두 시스템이 한 클러스터에 있어도 같은 볼륨을 공유한다는 뜻은 아닙니다.

## 4. 기능 한눈에

| 질문 | 확인할 위치 | 필요한 값 |
| --- | --- | --- |
| 어떤 볼륨을 연결했나 | [OpenStack 볼륨 조회](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/volume/v3/index.html#volume-show) | ID, 상태, 연결된 서버 |
| 어떤 저장소를 골랐나 | Cinder의 해당 백엔드 설정 | 드라이버, `rbd_pool` |
| PVC에 무엇이 연결됐나 | PVC와 PV | `spec.volumeName`, `spec.csi` |
| 해당 이미지가 있나 | [RBD 조회](https://docs.ceph.com/en/tentacle/man/8/rbd/) | 이미지 ID·크기와 현재 연결한 클라이언트 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　VM과 파드가 요청한 스토리지 → 요청과 연결된 실제 볼륨

1. **Skydive에 요청** “이 실습에서 ‘VM과 파드가 요청한 스토리지’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 9-1. 이름만 다른 두 기록 연결하기’입니다.
3. **결과 확인** **요청과 연결된 실제 볼륨**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** PVC 이름을 RBD 이미지 이름으로 그대로 써도 될까요?

실행기 계획 · 출력 대조 1 / 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 9-1. 이름만 다른 두 기록 연결하기

[실습 안내](../labs/README.md)를 보고 저장소 최상위 폴더에서 실행합니다. 파이썬 예제에는 두 플랫폼의 연결 관계가 짧은 이름으로 들어 있습니다. 첫 줄과 둘째 줄에서 각각 몇 개의 기록을 거치는지 보세요.

```bash
python3 distributed-storage/ceph/labs/demo.py 09
```

예상 출력

<!-- lab: expect -->
```text
OpenStack | vol-17 → volumes/volume-17
Kubernetes | claim-shop → pv-42 → kube/csi-vol-42
```

`volumes/volume-17`의 앞부분은 풀이고 뒷부분은 이미지 이름입니다. 둘째 줄에서는 `claim-shop`이 가리키는 PV를 먼저 찾았습니다. 예시의 숫자 17과 42가 반복되는 것은 읽기 쉽게 만든 가상 기록입니다. 실제 ID에서 숫자를 잘라 이름을 만드는 규칙으로 쓰면 다른 이미지를 조사할 수 있습니다.

### LAB 9-2. 선택 실습으로 Cinder 볼륨 따라가기

이미 RBD를 연결한 별도 OpenStack 실습 환경에서만 진행합니다. [08강](08-cluster.md)의 Ceph만으로는 OpenStack이나 Kubernetes가 설치되지 않습니다. 아래 명령은 읽기 전용 절차이며 실행 결과는 환경마다 다릅니다.

실습 프로젝트에서 본인이 조회할 수 있는 볼륨 하나의 실제 ID를 입력합니다. 관리 전용 필드가 보이지 않으면 관리자에게 해당 볼륨의 연결 기록만 요청하세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
openstack volume list
read -r -p '실습용 볼륨 ID: ' VOL
openstack volume show "$VOL" -f yaml
```

1. `id`와 `attachments`의 서버 ID를 기록합니다. 다른 프로젝트의 이름이 같은 볼륨과 섞이지 않도록 합니다.
2. 관리자가 확인한 백엔드에서 `volume_driver`가 `cinder.volume.drivers.rbd.RBDDriver`인지, `rbd_pool`이 무엇인지 대조합니다. `volumes`는 흔한 예시입니다.
3. 해당 서버의 디스크 연결 기록에서 RBD 원본 경로를 확인합니다. 예를 들어 libvirt가 직접 RBD를 연결한 경우 해당 디스크의 `source`에 `protocol='rbd'`와 `name='풀/이미지'`가 있습니다. 이전이나 복원 이력이 있다면 더욱 이 기록을 우선합니다. 인증 키나 전체 연결 설정은 옮기지 마세요.

### LAB 9-3. 선택 실습으로 Kubernetes 요청 따라가기

이번에는 이미 RBD가 연결된 별도 Kubernetes 실습 환경에서 진행합니다. 사용 중인 클러스터를 먼저 확인하고, 권한이 있는 예제 네임스페이스와 PVC 이름을 지정합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
kubectl config current-context
read -r -p '실습 네임스페이스: ' NS
read -r -p '실습 PVC 이름: ' CLAIM
kubectl -n "$NS" get pvc "$CLAIM"
PV=$(kubectl -n "$NS" get pvc "$CLAIM" -o jsonpath='{.spec.volumeName}')
test -n "$PV" && kubectl get pv "$PV" -o jsonpath='{.spec.csi.driver}{"\n"}{.spec.csi.volumeHandle}{"\n"}{.spec.csi.volumeAttributes.pool}{"\n"}{.spec.csi.volumeAttributes.imageName}{"\n"}'
```

`Bound` 상태인지 보고, PV의 드라이버가 설치한 RBD 드라이버인지 대조합니다. 공식 예제는 `rbd.csi.ceph.com`을 씁니다. 풀이나 이미지 이름이 비어 있으면 해당 PV의 스토리지 클래스와 CSI가 볼륨을 생성한 기록에서 같은 식별자를 찾습니다. 확인할 수 없다면 그 지점에서 멈춥니다.

두 경로 중 하나에서 **클러스터와 풀, 이미지 이름을 모두 확인한 뒤** 해당 클러스터의 읽기 권한이 있는 Ceph 클라이언트에서 아래를 실행하세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '확인한 풀/이미지: ' IMAGE
rbd info "$IMAGE"
rbd status "$IMAGE"
```

이미지 크기를 원래 요청과 대조하고, 사용 중이라면 연결한 클라이언트 정보도 비교합니다. 크기가 같다는 사실만으로 같은 디스크라고 판단할 수 없습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이름만으로는 식별 불가 | 같은 이름이 다른 풀·클러스터에도 있을 수 있음 | 클러스터 식별자와 풀, 이미지 이름을 함께 기록 |
| 일부 정보가 보이지 않음 | 프로젝트 또는 클러스터 조회 권한 차이 | 승인된 연결 기록만 받아 확인 |
| 다른 저장소를 쓰는 PV | CephFS와 RBD는 서로 다른 방식으로 저장 | 드라이버를 먼저 확인 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 |
| --- | --- | --- |
| PVC가 `Pending` | 파드 배치 대기, 할당 오류 | `kubectl describe pvc`의 이벤트 |
| 볼륨은 있는데 연결 정보가 없음 | 아직 가상 머신에 연결되지 않음 | `openstack volume show`의 상태 |
| RBD 이미지가 안 보임 | 다른 클러스터·풀, 읽기 권한 부족 | 관리자 기록의 대상과 `rbd info` 오류를 대조 |

## 8. 확인 문제

1. PVC 이름을 RBD 이미지 이름으로 그대로 써도 될까요?
2. PV에 `volumeHandle`만 있다면 어디를 볼까요?
3. 두 볼륨의 크기가 같으면 같은 이미지일까요?

<details markdown="1">
<summary>답과 이유</summary>

1. PVC는 사용 요청의 이름입니다. 연결된 PV와 드라이버 기록을 따라가야 합니다.
2. 같은 식별자를 가진 CSI 생성 기록과 스토리지 클래스 설정을 대조합니다.
3. 크기가 같은 디스크는 많습니다. 저장 대상과 연결 기록을 함께 맞춰야 합니다.

</details>

[← 08 클러스터](08-cluster.md) · [학습 순서](../learning-path.md) · [10 성능 관찰 →](10-monitoring.md)
