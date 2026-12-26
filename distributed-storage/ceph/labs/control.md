# 계산대가 열려 있는 동안 MON·MGR·OSD를 하나씩 재시작해 보기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 교체한 MON·MGR·OSD의 역할 → 영수증 저장 성공 여부와 상태 변화

1. **Skydive에 요청** “이 문서에서 ‘교체한 MON·MGR·OSD의 역할’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **영수증 저장 성공 여부와 상태 변화**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[12강으로 돌아가기](../lessons/12-daemons.md) · [실습 준비](README.md) · [접속 경로 실습](access.md) · [앱에서 확인할 것](../continuity.md)

점원이 “관리 화면이 잠시 멈췄어요”라고 말하는 사이 손님은 방금 발급된 영수증을 휴대폰으로 열었습니다. 두 사람의 말이 모두 맞을까요?

Ceph에서 관리 명령을 처리하는 **MGR**와 영수증을 저장하는 **OSD**는 서로 다른 일을 합니다. 어느 서버들이 클러스터에 참여하고 있는지 합의하는 **MON**도 따로 있습니다. 세 프로그램이 한 서버에서 돌더라도 하나씩 따로 재시작할 수 있습니다. 이번에는 관리 명령이 멈춘 시간과 영수증을 발급하지 못한 시간을 **서로 다른 창에서** 관찰합니다.

> **실제 프로세스가 중단되는 선택 실습입니다.** [08강](../lessons/08-cluster.md)의 폐기 가능한 가상 머신 a, b, c와 Ceph Tentacle **20.2.5**, cephadm만 사용합니다. 운영망·공유 스토리지에 연결된 장비, 다른 클러스터의 설정이나 키가 있는 장비, Rook이 관리하는 환경에서는 실행하지 마세요. 이 글은 실습 절차이며 무중단을 실측한 결과는 없습니다.

## 1. 무엇을 바꾸려고 하나요?

| 하려는 일 | 한 데몬을 지정하는 형태 | 이번에 확인할 차이 |
| --- | --- | --- |
| 설정 파일 다시 생성 | `ceph orch daemon reconfig <이름>` | MON·MGR·OSD의 `ceph.conf`를 다시 씀. 이 요청 자체로 프로세스가 재시작되지는 않음 |
| 같은 데몬 재시작 | `ceph orch daemon restart <이름>` | 해당 유닛의 프로세스가 내려갔다 올라옴. **이번 실습은 이 동작만 비교** |
| 컨테이너 재배포 | `ceph orch daemon redeploy <이름>` | 컨테이너를 멈추고 다시 만들어 시작. 이미지와 배포 설정까지 확인해야 함 |

예를 들어 `mon.b`는 한 데몬의 이름입니다. `daemon`을 뺀 서비스 단위 명령은 같은 서비스의 여러 데몬에 적용됩니다. OSD 서비스 전체를 재시작하면 사본을 함께 잃어 요청이 끊길 수 있습니다. [호스트 정비 모드](../maintenance.md)는 그 호스트의 Ceph 데몬을 전부 세웁니다. 이번에는 **같은 호스트의 다른 프로그램을 계속 실행**합니다. [Ceph의 데몬 제어와 서비스 단위 작업 경고](https://docs.ceph.com/en/tentacle/cephadm/operations/#ceph-daemon-control)

설정 변경을 준비한다면 먼저 `ceph config help <옵션>`에서 실행 중 변경 가능 여부를 보고, `ceph config show <이름> <옵션>`으로 실행 중인 값을 확인하세요. 중앙 저장소의 값과 다를 수 있습니다. 재배포를 준비한다면 승인된 이미지와 설정의 복구 방법을 먼저 확보하세요. 20.2.5에서 `stop`과 `restart` 요청에 적용되는 공통 정지 검사가 `redeploy`에는 그대로 적용되지 않습니다. 아래의 인계·안전 판정을 생략하면 안 됩니다. [설정 출처와 실행 중인 값](https://docs.ceph.com/en/tentacle/rados/configuration/ceph-conf/) · [20.2.5의 요청 처리](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/module.py#L2533-L2616)

## 2. 관리 창과 영수증 창 나누기

가상 머신 a에서 **실습 전용 Bash 셸 두 개**를 엽니다. 첫 번째 창은 관리 명령용, 두 번째 창은 가짜 주문용입니다. `ceph`, `rados`, Python 3, GNU `timeout`이 준비돼 있어야 합니다. 두 창 모두 08강에서 만든 실습 클러스터 하나에만 접근할 수 있어야 합니다.

**두 창에서 각각** 아래를 실행합니다. FSID는 클러스터마다 부여되는 고유 번호입니다. 실습 환경을 만들 때 따로 기록해 둔 값을 입력합니다. 지금 접속한 곳의 출력을 그대로 복사해 넣으면 잘못 접속한 곳도 검사를 통과합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '실습 대장에 기록한 FSID 입력 > ' LAB_FSID
lab_target() {
    local actual
    actual=$(timeout 10s ceph fsid) || return 1
    if [[ -z "$LAB_FSID" || "$actual" != "$LAB_FSID" ]]; then
        echo 'FSID 불일치. 실습을 중단하세요.' >&2
        return 1
    fi
    printf '실습 대상 확인 %s\n' "$actual"
}
lab_target && ceph versions
```

불일치·시간 초과·권한 오류가 나면 다음 블록으로 넘어가지 않습니다. 새 창을 열 때도 같은 확인을 거칩니다. **관리 창**에서 실습 전 상태를 기록합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph -s
ceph health detail
ceph orch status
ceph orch upgrade status
ceph orch host ls
ceph orch ps --refresh --format yaml
ceph quorum_status --format json-pretty
ceph mgr dump --format json-pretty
ceph osd tree
ceph osd stat
ceph osd pool ls detail
ceph pg stat
```

먼저 출력에서 다음 네 가지를 찾아보세요. 하나라도 조건이 맞지 않으면 실습을 미룹니다.

| 볼 곳 | 이번 실습의 시작 조건 |
| --- | --- |
| `ceph -s`와 cephadm 상태 | `HEALTH_OK`, 관리 기능 정상, 업그레이드·타 정비·복구·재배치 없음 |
| `quorum_names` | MON 세 개 a, b, c가 모두 참여. `quorum_leader_name`도 기록 |
| `active_name`과 `standbys` | 활성 MGR 하나와 다른 호스트에 합류한 대기 MGR 한 개 이상. 시작 중인 관리자는 준비될 때까지 대기 |
| `ceph osd tree`와 `ceph pg stat` | a, b, c마다 OSD 하나씩 모두 `up`·`in`. 모든 배치 그룹(PG)에 `active`·`clean` 표시 |

`ceph orch ps`에서 실제 데몬 이름, 호스트, 시작 시각(`started`), 최근 이벤트도 보관합니다. 기본 목록에는 이전 상태가 남을 수 있어 `--refresh`로 갱신합니다. 이때도 갱신 시각을 꼭 확인하세요. [클러스터 상태 읽기](https://docs.ceph.com/en/tentacle/rados/operations/monitoring/) · [데몬 목록 갱신](https://docs.ceph.com/en/tentacle/cephadm/services/)

## 3. 손님 역할을 맡길 작은 실험

### 새 영수증 전용 풀 준비하기

**관리 창**에서 `ceph osd pool ls`를 읽습니다. 아래 이름이 이미 있거나 용도가 불분명하면 중단합니다. 다른 수업에서 만든 풀이나 Ceph 내부 풀을 쓰지 않습니다. 이제 비어 있는 실습 환경에만 전용 복제 풀을 한 번 만듭니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
lab_target && ceph osd pool create lab-receipts 8 8 replicated
```

새 풀이 정상적으로 만들어졌을 때만 용도를 표시합니다. 마지막 명령에서는 풀 설정의 `crush_rule`에 해당하는 배치 규칙을 찾으세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
lab_target && ceph osd pool application enable lab-receipts receipt-lab
ceph osd pool get lab-receipts size
ceph osd pool get lab-receipts min_size
ceph osd pool get lab-receipts crush_rule
ceph osd crush rule dump
```

이 풀은 `size=3`, `min_size=2`이고 **서로 다른 호스트**에 한 벌씩 놓아야 합니다. 규칙에 `chooseleaf` 계열 단계와 `host`가 있는지 확인합니다. 다른 풀도 OSD 정지의 영향을 받습니다. 사본 수나 승인에 필요한 최소 사본 수를 낮추지 말고 조건이 다른 환경은 여기서 멈추세요. 풀 생성 뒤 2절의 시작 조건이 회복될 때까지 기다립니다. [복제 풀 만들기와 용도 등록](https://docs.ceph.com/en/tentacle/rados/operations/pools/) · [배치 규칙 읽기](https://docs.ceph.com/en/tentacle/rados/operations/crush-map/)

### 영수증 창에서 한 번만 시작하기

다음 코드는 고유한 주문 번호를 만들고 영수증을 저장한 뒤 다시 읽습니다. 두 번째 주문부터는 첫 영수증도 매번 읽습니다. 한 동작이 5초를 넘으면 결과를 모른다고 표시합니다. 세 동작의 합계가 2초를 넘으면 가게의 예시 약속을 어겼다고 판단합니다. 두 기준 모두 수업용입니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
lab_target && python3 -u - <<'PY'
import datetime
import subprocess
import time
import uuid

def request(action, key, data=None):
    return subprocess.run(
        ["rados", "-p", "lab-receipts", action, key, "-"],
        input=data, stdout=subprocess.PIPE, timeout=5, check=True
    ).stdout

run = uuid.uuid4().hex
first = f"{run}-1"
for n in range(1, 1201):
    key = f"{run}-{n}"
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    start = time.monotonic()
    print(stamp, key, "시작")
    try:
        request("put", key, key.encode())
        for target in dict.fromkeys([key, first]):
            if request("get", target) != target.encode():
                raise ValueError(f"{target} 영수증 내용 불일치")
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        print(key, "확인 필요", error)
        break
    elapsed = time.monotonic() - start
    print(key, f"{elapsed:.3f}초", "지연" if elapsed > 2 else "일치")
    if elapsed > 2:
        break
    time.sleep(1)
PY
```

최대 1,200건만 만듭니다. 정상일 때도 요청 사이에는 1초의 관측 공백이 있습니다. 첫 영수증 번호를 적고, 여러 건이 연속으로 `일치`한 뒤에만 실험을 시작합니다. **창이 멈췄거나 `지연`·`확인 필요`가 나오면 다음 변경을 금지**합니다. 시간 초과된 쓰기가 이미 완료됐을 수 있으므로 같은 번호로 다시 쓰지 않습니다. [RADOS의 put과 get](https://docs.ceph.com/en/tentacle/man/8/rados/) · [20.2.5의 표준 입출력 처리](https://github.com/ceph/ceph/blob/v20.2.5/src/tools/rados/rados.cc#L479-L578)

이 실험은 매번 새 `rados` 클라이언트를 띄웁니다. 측정값에는 프로세스 시작·접속·인증 시간도 포함됩니다. 손님의 실제 앱과 기존 연결이 버텼는지, 두 요청 사이에 끊긴 적이 없는지까지 증명하지는 못합니다.

## 4. MON 한 개를 다시 시작하면 누가 결정을 내릴까?

먼저 b의 모니터 `mon.b`만 다룹니다. 세 명 가운데 한 명이 자리를 비우면 남은 두 명이 합의해야 합니다. b가 리더였다면 새 리더를 뽑는 동안 관리 요청이나 새 접속이 지연될 수 있습니다. 리더를 미리 특정 서버로 옮기는 절차는 필요하지 않습니다.

**관리 창**에서 b가 실제로 정족수에 참여하는지, a와 c도 정상인지 다시 봅니다. `ok-to-stop`에 전달하는 이름은 `b`입니다. 전체 이름 `mon.b`와 구별하세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph quorum_status --format json-pretty
ceph orch ps --daemon_type mon --daemon_id b --refresh --format yaml
ceph mon ok-to-stop --ids=b
```

세 MON이 모두 참여 중이고 판정에 성공했으며 영수증이 계속 일치할 때 **한 번만** 요청합니다. 아래처럼 시각을 적어 두면 두 창의 기록을 맞출 수 있습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
date -u
lab_target && ceph mon ok-to-stop --ids=b && ceph orch daemon restart mon.b
```

`Scheduled`는 요청을 접수했다는 뜻입니다. 아래 조회를 반복해 실제로 바뀐 것을 확인합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph quorum_status --format json-pretty
ceph orch ps --daemon_type mon --daemon_id b --refresh --format yaml
ceph -s
```

- **관찰할 것** — 잠시 a, c만 보일 수도 있습니다. 빠르게 복귀하면 중간 상태를 못 볼 수도 있습니다. b의 새 시작 시각과 이벤트를 이전 기록과 비교합니다.
- **멈출 때** — 정족수를 잃거나 응답이 끊기면 다음 MON을 건드리지 않습니다. 원래 두 MON이 서로 통신하는지, b가 다시 합류할 수 있는지 확인합니다.
- **통과할 때** — b가 다시 참여해 세 이름이 모두 보이고 리더가 안정됐으며 2절의 조건과 영수증 검사가 정상입니다. 리더가 바뀌었더라도 이전 리더를 다시 뽑을 필요는 없습니다.

[MON 정지 가능 판정](https://docs.ceph.com/en/tentacle/api/mon_command_api/#mon-ok-to-stop) · [정족수와 선거 상태 확인](https://docs.ceph.com/en/tentacle/rados/troubleshooting/troubleshooting-mon/)

## 5. MGR은 일을 넘겨준 뒤에 재시작하기

이번에는 **현재 활성 MGR 하나**를 고릅니다. 이 프로세스는 a에서 실행 중일 수도 있습니다. 호스트 b를 고집하지 말고 실제 이름을 읽습니다. 분석할 기준은 누가 관리 요청을 처리하고 있느냐입니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph mgr dump --format json-pretty
ceph orch ps --daemon_type mgr --refresh --format yaml
ceph orch status
```

`active_name`이 가령 `a.xkqprm`이면 전체 데몬 이름은 `mgr.a.xkqprm`입니다. `standbys` 안에 **다른 호스트의 관리자**가 실제로 등록되어 있어야 합니다. 기존 관리자가 실제로 재시작되는 순간에도 다른 대기 관리자까지 남아야 하는 환경이라면 MGR 두 개로는 부족합니다. 이 실습은 잠시 대기 관리자가 0개가 될 수 있는 조건을 받아들입니다.

### 먼저 담당자를 바꿉니다

`ceph mgr fail`은 지정한 활성 관리자를 실패로 표시해 MON이 대기 관리자 중 하나에 업무를 넘기도록 합니다. 다음 활성 관리자의 이름을 지정하는 명령이 아닙니다. 이 자체가 관리 경로에 영향을 미치는 작업입니다. 앞 단계가 모두 끝났을 때만 `active_name` 값을 입력하세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '기존 active_name 입력 (mgr. 제외) > ' OLD_MGR
date -u
lab_target && [[ -n "$OLD_MGR" ]] &&
    ceph mgr dump --format json |
    python3 -c 'import json,sys
m = json.load(sys.stdin)
sys.exit(0 if m["active_name"] == sys.argv[1] and m["standbys"] else 1)' "$OLD_MGR" &&
    ceph mgr fail "$OLD_MGR"
```

아래 명령으로 바뀐 담당자를 확인합니다. 새 관리자가 `active (starting)` 상태인 동안에는 관리 명령이 대기할 수 있습니다. 영수증 창이 어떻게 보이는지도 동시에 확인하세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph mgr dump --format json-pretty
ceph -s
ceph orch status
ceph orch ps --daemon_type mgr --refresh --format yaml
```

### 인계받은 쪽이 준비됐을 때만 이전 담당자를 재시작합니다

새 `active_name`이 이전과 다르고 초기화를 마쳤으며, `ceph orch status`가 정상 응답하고 **이전 이름이 `standbys`에 다시 나타나야** 합니다. 인계 직후 이전 프로세스가 다시 뜰 수 있으므로 이 시점의 시작 시각을 새로 기록하세요. 기존 이름이 사라졌거나 다시 활성 관리자가 됐다면 중단합니다. 인계를 반복해서 시도하지 않습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
date -u
lab_target && [[ -n "$OLD_MGR" ]] && ceph orch daemon restart "mgr.$OLD_MGR"
```

바로 앞의 인계 확인용 조회를 반복합니다. **새 활성 관리자가 계속 업무를 처리하고, 이전 관리자의 시작 시각이 바뀌고 대기로 복귀**하면 성공입니다. `ceph orch`가 응답하지 않는 동안에도 영수증은 처리될 수 있습니다. 반대로 관리 상태가 정상으로 보이더라도 영수증 기록이 끊겼다면 통과할 수 없습니다. 다음 실험 전에 2절의 시작 조건으로 돌아옵니다.

[관리자 인계와 시작 중 상태](https://docs.ceph.com/en/tentacle/mgr/administrator/) · [MGR 중단이 미치는 영향](https://docs.ceph.com/en/tentacle/rados/operations/health-checks/#mgr-down) · [20.2.5가 활성 MGR 직접 정지를 거절하는 이유](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/services/cephadmservice.py#L865-L882)

## 6. 영수증을 실제로 들고 있는 OSD 하나 재시작하기

마지막으로 **b에 배치된 OSD 프로세스 하나**를 재시작합니다. 디스크는 그대로 둡니다. 이번에는 손님이 방금 확인한 영수증을 그 OSD가 실제로 맡고 있는지부터 봅니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph osd tree
ceph osd stat
ceph pg stat
read -r -p 'b 아래 osd. 뒤의 숫자만 입력 > ' OSD_ID
read -r -p '영수증 창의 첫 주문 번호 입력 > ' FIRST_RECEIPT
[[ "$OSD_ID" =~ ^[0-9]+$ ]] && ceph osd find "$OSD_ID"
ceph osd map lab-receipts "$FIRST_RECEIPT"
ceph orch ps --daemon_type osd --daemon_id "$OSD_ID" --refresh --format yaml
```

`ceph osd find`의 `crush_location`에서 호스트가 b인지 확인합니다. `ceph osd map`의 `acting`은 지금 이 영수증이 속한 PG를 담당하는 OSD 목록입니다. 그 안에 선택한 번호가 있는지 봅니다. 배치 계산은 존재하지 않는 주문 번호로도 가능하므로 **영수증 창에서 실제로 성공한 번호**와 대조해야 합니다.

세 벌 중 b의 사본이 잠시 빠지면 a와 c에 두 벌이 남습니다. 최소 두 벌이라는 숫자만 맞으면 될까요? 담당 OSD들이 최신 기록을 맞춰 PG를 활성화하는 동안에는 요청이 기다릴 수 있습니다. 다른 풀의 PG도 영향을 받습니다. 이 때문에 숫자와 함께 `ok-to-stop` 판정과 실제 응답 시간을 확인합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph -s
ceph health detail
[[ "$OSD_ID" =~ ^[0-9]+$ ]] && ceph osd ok-to-stop --ids="$OSD_ID"
```

안전 판정이 거절되거나 다른 OSD가 이미 빠져 있으면 멈춥니다. 이번 실험에서는 정지 직전 안전 판정을 다시 거칩니다. `noout`이나 복구 억제 플래그는 추가하지 않습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
date -u
lab_target && [[ "$OSD_ID" =~ ^[0-9]+$ ]] &&
    ceph osd ok-to-stop --ids="$OSD_ID" &&
    ceph orch daemon restart "osd.$OSD_ID"
```

관리 창에서는 아래를 반복하고, 영수증 창에서는 지연이 시작된 주문 번호를 찾습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph osd stat
ceph osd tree
ceph pg stat
ceph osd map lab-receipts "$FIRST_RECEIPT"
ceph orch ps --daemon_type osd --daemon_id "$OSD_ID" --refresh --format yaml
ceph health detail
```

| 관찰 | 판단 |
| --- | --- |
| `active+degraded`에서 주문이 계속됨 | 요청은 처리할 수 있지만 사본이 아직 부족합니다. 다른 변경을 시작하지 않습니다. |
| PG가 활성화되지 않거나 영수증이 늦음 | `ok-to-stop`이 통과했어도 가게의 응답 시간 약속은 보장되지 않습니다. 추가 작업을 중지합니다. |
| 대상의 시작 시각이 바뀌고 세 OSD가 모두 `up`·`in`, 모든 PG가 `active+clean` | 영수증 창에서 기존 건과 새 건의 내용·응답 시간까지 다시 확인합니다. |
| 중간 상태를 못 봤고 시작 시각도 그대로임 | 이전 목록을 보고 있을 수 있습니다. 재시작 성공으로 기록하거나 재요청하지 말고 이벤트와 로그를 확인합니다. |

[OSD 정지 가능 판정](https://docs.ceph.com/en/tentacle/api/mon_command_api/#osd-ok-to-stop) · [영수증 위치와 PG 합의 과정](https://docs.ceph.com/en/tentacle/rados/operations/monitoring-osd-pg/) · [오래 멈춘 OSD를 배치에서 제외하는 조건](https://docs.ceph.com/en/tentacle/rados/configuration/mon-osd-interaction/)

## 7. 복귀가 안 되면 어디까지 되돌릴 수 있을까?

**다음 작업을 멈추는 것과 지금 멈춘 데몬을 되살리는 것은 별개입니다.** 시작 전에 정한 대기 한도를 넘기거나 두 번째 이상이 보이면 영수증 번호와 시각을 보존하고 해당 데몬 하나만 조사합니다. 대기 한도를 넘겼다는 이유로 다음 명령을 자동 실행하지 않습니다.

1. `ceph orch ps --refresh --format yaml`에서 대상의 호스트, 상태, 이벤트, 마지막 갱신 시각을 봅니다. `Scheduled` 직후의 `running`은 이전 값일 수 있습니다. 한 데몬의 예약 작업에는 우선순위가 있어 `stop` 직후 `start`를 보내면 시작 요청이 무시될 수 있습니다. [20.2.5의 예약 처리](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/inventory.py#L1438-L1455)
2. **기존 유닛이 단순히 멈춘 상태**이고 요청이 끝났으며 정상 시작 가능한 원래 장비·설정이 그대로인지 확인합니다. 불량 디스크, 중복 실행 가능성, 정비 중인 서버, 원인 미상의 반복 종료가 있으면 아래 시작 요청을 보내지 않습니다.
3. 관리 경로가 정상일 때만 바로 전에 변경한 대상 **하나의 전체 이름**을 대조해 입력합니다. `mon.b`, `mgr.` 뒤에 기존 관리자 ID가 붙은 이름, `osd.` 뒤에 번호가 붙은 이름 중 이번 대상만 선택합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '정지가 확인된 방금 그 데몬의 전체 이름 > ' STOPPED
lab_target && [[ "$STOPPED" == mon.b ||
    ( -n "$OLD_MGR" && "$STOPPED" == "mgr.$OLD_MGR" ) ||
    ( "$OSD_ID" =~ ^[0-9]+$ && "$STOPPED" == "osd.$OSD_ID" ) ]] &&
    ceph orch daemon start "$STOPPED"
```

다시 시작됐더라도 **해당 절의 복귀 기준**을 모두 확인합니다. `start`는 원래 프로세스를 기동합니다. 바뀐 설정이나 컨테이너 이미지를 예전 버전으로 돌려 주지 않습니다.

**관리 명령까지 멈추면** 다른 프로세스를 연달아 재시작하지 마세요. 정족수와 활성 MGR부터 확인합니다. 예를 들어 `mon.b`가 대상이었다면 b의 가상 머신 콘솔에서 원래 유닛의 기록을 확인할 수 있습니다. 다음 두 줄은 **b에 별도로 cephadm이 설치돼 있고** 실습 대장과 가상 머신의 이름을 대조한 경우에만 사용합니다. a에서 쓴 셸 변수는 b에 전달되지 않습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '실습 대장의 FSID 입력 > ' LAB_FSID
sudo cephadm logs --fsid "$LAB_FSID" --name mon.b
```

관리 경로가 복구되지 않으면 이 수업의 변경 실험을 마치고 [장애별 대응](../incidents.md)으로 넘어갑니다. [cephadm의 데몬별 이벤트와 로그](https://docs.ceph.com/en/tentacle/cephadm/troubleshooting/)

## 8. 손님에게 답할 수 있는 범위

영수증 창에서 실험 후 정상 주문까지 확인한 뒤 `Ctrl+C`로 관측을 마칩니다. 발급 중에 끊었다면 마지막 주문도 결과 미확인으로 기록합니다. 관리 창에서 2절의 상태를 다시 읽고, 결과가 불확실한 번호는 **쓰기 없이** 조회합니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
read -r -p '확인할 주문 번호 > ' RECEIPT
lab_target && [[ "$RECEIPT" =~ ^[a-f0-9]{32}-[0-9]+$ ]] &&
    timeout 5s rados -p lab-receipts get "$RECEIPT" -
```

저장한 내용은 주문 번호 그 자체입니다. 다시 읽혀도 처음 응답이 시간 안에 도착했다는 뜻은 아닙니다. 읽기에 실패해도 곧바로 재발급하지 말고 원래 요청 기록부터 대조합니다.

| 바꾼 데몬 | 관리 창에서 남길 기록 | 영수증 창에서 남길 기록 |
| --- | --- | --- |
| MON | 작업 전후 정족수와 리더, b의 시작 시각 | 선거 전후 주문 번호와 성공·지연 여부 |
| MGR | 이전·새 담당자, 관리 명령의 응답 공백, 이전 담당자의 대기 복귀 | 인계 중에 발급하고 다시 읽은 번호 |
| OSD | 대상 번호, PG의 변화와 회복 시각 | 기존·신규 영수증 일치 여부와 가장 긴 응답 시간 |

관측한 주문 수와 공백도 적으세요. 관리 명령이 잠깐 늦었어도 관측한 주문은 모두 통과했을 수 있습니다. 실제 가게의 무중단 여부를 판단하려면 [앱의 결제·재시도 기록](../continuity.md)과 [클라이언트의 접속 경로](access.md)도 함께 확인해야 합니다. 이 실습의 풀과 가상 머신은 실습망에서 정한 보관·종료 절차를 따릅니다.

[12강으로 돌아가기](../lessons/12-daemons.md) · [실습 목록](README.md) · [계획 정비와 장치 교체](../maintenance.md)
