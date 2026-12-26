# 영수증을 받는 중에 MDS와 게이트웨이를 한 개씩 다시 띄워 보기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 메타데이터와 게이트웨이의 재시작 → 파일 접근과 객체 요청이 회복된 시점

1. **Skydive에 요청** “이 문서에서 ‘메타데이터와 게이트웨이의 재시작’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **파일 접근과 객체 요청이 회복된 시점**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 12강 데몬 교체](../lessons/12-daemons.md) · [실습 준비](README.md) · [관리 데몬 실습](control.md) · [앱별 연속성 판단](../continuity.md)

결제는 끝났습니다. 계산대에서는 방금 만든 영수증의 이름을 바꾸고, 손님은 휴대전화로 어제 영수증을 내려받고 있습니다. 이때 관리 화면에 ‘재시작 예약 완료’가 떴습니다. 두 사람은 무사히 일을 끝냈을까요?

계산대가 쓰는 공유 폴더에서는 **이름을 담당하는 MDS의 인계**를 봅니다. 휴대전화가 쓰는 S3 주소에서는 **어디로 새 요청이 가는지, 이미 시작한 다운로드가 어떻게 끝났는지**를 봅니다. 두 실험은 따로 진행하세요. [CephFS 상태 전환](https://docs.ceph.com/en/tentacle/cephfs/mds-states/) · [RGW와 ingress 구조](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/)

> **별도 실습망에서만 진행합니다.** [Ceph Tentacle v20.2.5](https://docs.ceph.com/en/tentacle/releases/tentacle/)와 cephadm으로 구성한 폐기 가능한 장비를 전제로 합니다. 실제 데몬이 재시작되고 시험 파일과 객체가 남습니다. 아래는 공식 문서와 소스로 대조한 실습 절차입니다. 실장비에서 측정한 결과나 무중단 보장은 없습니다. 실습망이 없으면 각 절의 ‘멈출 때’를 읽고 판단만 연습하세요.

## 1. 먼저 어느 계산대를 보고 있는지 확인합니다

운영망과 분리되어 실습 클러스터 하나만 접근할 수 있는 관리용 Bash와 Ceph CLI를 준비하세요. 실습 장비 대장에 적힌 클러스터 식별자(FSID)를 준비하세요. 지금 연결된 장비의 출력값을 그대로 정답으로 입력하면 엉뚱한 클러스터에 접속해도 통과합니다. 아래 함수는 **관리 명령을 호출할 때마다** 대장과 다시 비교합니다. 세션을 새로 열면 처음부터 설정합니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p '실습 장비 대장에 적힌 FSID: ' LAB_FSID
lab_ceph() {
    local current
    [[ $LAB_FSID =~ ^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$ ]] || return 1
    current=$(ceph fsid) || return 1
    if [[ "$current" != "$LAB_FSID" ]]; then
        printf 'FSID 불일치. 여기서 멈춥니다.\n' >&2
        return 1
    fi
    ceph "$@"
}
lab_ceph versions
lab_ceph -s
lab_ceph health detail
lab_ceph orch ls --refresh
lab_ceph orch ps --refresh
```

실습 대장과 호스트·서비스·버전이 일치하고, MON 과반과 활성 MGR이 안정적이며 관련 PG가 `active+clean`일 때 시작합니다. 업그레이드, 다른 데몬 정비, 복구 작업이 진행 중이면 기다리세요. `orch ps`의 데몬 전체 이름, 호스트, 상태, 가동 시간과 컨테이너 ID를 적습니다. [cephadm 상태 갱신](https://docs.ceph.com/en/tentacle/cephadm/services/) · [관리 데몬 확인](control.md)

| 무엇을 보나요? | 어디에서 확인하나요? | 어떤 기록이 필요한가요? |
| --- | --- | --- |
| 관리 경로 | 관리 셸에서 `lab_ceph orch ps --refresh`와 `lab_ceph health detail` | 대상 하나의 변경 전후 상태와 다른 데몬의 변화 |
| 데이터 경로 | CephFS를 마운트한 계산대 또는 S3 실습 클라이언트 | 시험 번호, 시작·종료 시각, 결과, 실제로 다시 읽은 내용 |
| 요청의 이동 | 로드 밸런서와 ingress 각 호스트 | 어떤 경로가 새 요청을 받는지, 기존 요청이 끝났는지, VIP를 가진 호스트 |

변경 전부터 관찰을 시작하고 **요청 기한과 관찰 구간**을 미리 적습니다. 예를 들어 2초를 기한으로 정했다면 3초 만에 성공한 요청도 따로 표시하세요. 임의로 정한 연습 수치입니다. 요청이 아예 없던 시간은 성공으로 계산하지 않습니다. [기록 판정 연습](../rehearsal.md)

`Scheduled`는 예약됐다는 뜻입니다. 앞 명령의 결과를 확인하기 전에는 다음 변경을 예약하지 마세요. 아래에서 `restart`는 같은 구성을 다시 기동하는 연습입니다. 이미지나 설정을 바꾸며 컨테이너를 다시 만드는 `redeploy`와 구분합니다. v20.2.5에서 `restart`·`stop`에 적용되는 정지 가능 검사를 `redeploy`에도 기대하면 위험합니다. 검사에서 거절되면 다른 명령으로 건너뛰지 않습니다. [데몬 단위 명령](https://docs.ceph.com/en/tentacle/cephadm/operations/) · [작업 예약과 사전 검사](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/module.py#L2591-L2639)

<a id="mds"></a>

## 2. MDS가 바뀌는 순간에도 영수증 이름을 바꿀 수 있을까요?

실습 파일 시스템 이름은 `shopfs`입니다. **활성 랭크 하나와 MDS 프로세스 한 개는 다릅니다.** 여기서는 이름과 권한을 맡은 0번 랭크 하나, 다른 호스트에서 이 랭크를 인계할 대기 MDS 한 개 이상을 준비합니다. MDS가 총 한 개라면 [배치 설정](https://docs.ceph.com/en/tentacle/cephadm/services/mds/)에서 대기 인스턴스를 확보할 때까지 정지 실습은 하지 않습니다.

### 계산대에서 이름을 바꾸고 다른 계산대에서 열기

두 Linux 클라이언트가 같은 실습용 CephFS를 `/mnt/shopfs`에 이미 마운트했고 시험용 `receipts-lab` 디렉터리에 접근할 수 있다고 가정합니다. 양쪽에서 먼저 마운트 정보와 실습 대장을 대조합니다. 마운트가 풀려 로컬 디스크가 보이거나 다른 파일 시스템이면 중단합니다. 관리 셸의 FSID 검사는 이 두 경로까지 확인해 주지 않습니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
findmnt -T /mnt/shopfs/receipts-lab -o TARGET,SOURCE,FSTYPE
```

첫 계산대에서 아래 함수를 정의하세요. 호출할 때마다 새 디렉터리에 고유한 번호를 적고 이름을 바꿉니다. 앱의 쓰기와 이름 변경을 나눠 보려면 어느 단계에서 기다리는지 살펴보세요.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_receipt() (
    set -e
    mountpoint -q /mnt/shopfs
    dir=$(mktemp -d /mnt/shopfs/receipts-lab/order.XXXXXXXX)
    printf '시험 번호 %s\n' "$dir"
    printf '%s\n' "$dir" > "$dir/receipt.txt"
    sync -d "$dir/receipt.txt"
    mv "$dir/receipt.txt" "$dir/paid.txt"
    cat "$dir/paid.txt"
)
time lab_receipt
```

둘째 계산대에는 첫 줄의 `/mnt/shopfs/receipts-lab/order.…` 경로만 입력합니다. 이전 이름은 사라지고 새 파일의 내용이 시험 번호와 같아야 합니다. 전환 전·중·후에 새 번호로 반복합니다. 전환 중에 요청이 한 건도 겹치지 않았다면 그 구간은 판정할 수 없습니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p '첫 계산대의 시험 경로: ' order
time ( mountpoint -q /mnt/shopfs &&
       [[ "$order" =~ ^/mnt/shopfs/receipts-lab/order\.[[:alnum:]]{8}$ ]] &&
       test ! -e "$order/receipt.txt" &&
       printf '%s\n' "$order" | cmp - "$order/paid.txt" &&
       printf '이름과 내용 일치\n' )
```

### 관리 셸에서 현재 담당자 한 명만 인계하기

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_ceph fs status shopfs
lab_ceph fs dump
lab_ceph orch ps --daemon_type mds --refresh
```

세 출력을 나란히 놓고 `shopfs`의 랭크 0, `up:active`인 MDS 이름, 이번 프로세스의 번호인 GID, 호스트를 한 줄로 적습니다. 같은 랭크의 `standby-replay` 또는 이 파일 시스템에 배정 가능한 일반 대기가 다른 호스트에 있어야 합니다. 다른 랭크를 따라가는 `standby-replay`는 대신 올 수 없습니다. `standby_count_wanted`는 부족을 알릴 기준이며 대기 프로세스를 만들지 않습니다. [MDS 선택 규칙과 GID](https://docs.ceph.com/en/tentacle/cephfs/standby/)

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p 'shopfs 랭크 0의 현재 GID: ' old_gid
[[ "$old_gid" =~ ^[1-9][0-9]*$ ]] && lab_ceph mds ok-to-stop --ids="$old_gid"
lab_ceph fs dump
```

**멈출 때** — 정지 가능 검사가 거절되거나 원래 GID가 바뀌었거나 적합한 대기가 없으면 중단합니다. 존재하지 않는 번호를 정지 가능 검사가 건너뛸 수 있어 성공 문구만 믿으면 안 됩니다. 저널 정리 지연이나 캐시 초과 경고도 먼저 해소합니다. [v20.2.5의 정지 가능 계산](https://github.com/ceph/ceph/blob/v20.2.5/src/mon/MDSMonitor.cc#L1014-L1064) · [인계 전 경고 검사](https://github.com/ceph/ceph/blob/v20.2.5/src/mon/MDSMonitor.cc#L1532-L1559)

이번에는 활성 담당자 교체만 연습합니다. 첫 계산대에서 시험을 반복하는 동안 관리자가 다음 명령을 **딱 한 번** 요청합니다. GID로 대상을 고정하면 랭크 0을 새로 인계받은 다른 프로세스를 실수로 다시 내릴 위험이 줄어듭니다. 파일 시스템 전체를 내리는 `fs fail`과 구분하세요. [단일 MDS의 명시적 장애 전환](https://docs.ceph.com/en/tentacle/cephfs/administration/)

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
[[ "$old_gid" =~ ^[1-9][0-9]*$ ]] &&
    lab_ceph mds ok-to-stop --ids="$old_gid" &&
    lab_ceph mds fail "$old_gid"
```

이제 위의 조회 세 줄만 반복합니다. 인계 중 `up:replay`에서 변경 기록을 읽고 `up:reconnect`에서 클라이언트를 기다릴 수 있습니다. 요청이 잠시 멈춰도 이상하지 않습니다. **새 GID가 같은 랭크에서 `up:active`가 되고 양쪽 계산대가 새 시험을 통과했는지** 확인합니다. 실행 중이던 원래 MDS는 재시작해 새 GID로 대기에 돌아올 수 있습니다. 이때 추가 재시작은 필요 없습니다. [MDS 상태 전환](https://docs.ceph.com/en/tentacle/cephfs/mds-states/)

**다시 들어갈 때** — 명령 응답을 잃었으면 먼저 `fs dump`에서 현재 담당자를 찾습니다. 인계가 진행 중이면 기다립니다. 랭크가 비거나 재연결이 진전되지 않으면 추가 변경을 보류하고 [장애별 대응](../incidents.md)으로 넘어갑니다. 원래 프로세스가 계속 정지 상태라면 원인을 먼저 해소하고 아래의 [정지한 대상 복귀](#return)를 따릅니다. 정상 활성 랭크를 예전 이름으로 돌리려고 다시 장애 전환할 필요는 없습니다. 필요한 대기 수가 회복돼야 이 실습이 끝납니다.

<a id="rgw"></a>

## 3. RGW에 들어오는 새 주문부터 다른 곳으로 보내기

가게의 S3 주소 뒤에는 요청을 여러 RGW로 나누는 HAProxy가 있습니다. 이 HAProxy에 연결할 가상 IP(VIP)는 Keepalived가 인계합니다. 이미 사진을 내려받는 손님까지 무사히 보내려면 **새 요청 배정을 막은 다음, 먼저 들어온 요청이 끝나는 것을 기다려야** 합니다. 이 과정을 드레인(drain)이라고 부릅니다. [cephadm의 RGW 고가용성 구성](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/)

이 실험은 경로를 분리해 둔 다음 구성을 씁니다. 실제 이름과 포트는 실습 대장을 따릅니다. 아래에서 `shop/vip`와 `shop/spare`는 **별도로 준비한 상위 HAProxy의 백엔드 이름과 서버 이름**입니다. Ceph가 만드는 이름이 아닙니다.

| 실습용 외부 주소에서 갈 수 있는 길 | 준비할 것 |
| --- | --- |
| 평소 경로 `shop/vip` → cephadm ingress VIP → RGW a·b | ingress 호스트 두 대 이상, 같은 서비스에서 정상인 RGW 두 개 이상 |
| 우회 경로 `shop/spare` → 독립된 S3 입구 → RGW c | 정비할 VIP와 RGW a·b를 전혀 거치지 않고 같은 존의 같은 시험 버킷을 읽고 쓸 수 있는 경로 |

두 길은 같은 서명 요청을 처리해야 합니다. 상위 HAProxy에는 원래 Host 헤더를 보존하고 고정 세션 없이 두 경로를 모두 사용할 수 있는 실습 구성을 준비합니다. 실습 전용 관리 소켓과 `socat`이 필요합니다. 한쪽만 남겨도 예상 요청량을 처리하는지 미리 확인합니다. 상위 장비가 한 대라면 그 장비 자체의 장애는 이 실험의 범위 밖입니다.

### 손님 휴대전화 역할을 하는 클라이언트

실습망에서만 해석되는 `shop.lab.test`, `vip.lab.test`, `spare.lab.test` 주소와 각 주소에 유효한 TLS 인증서, AWS CLI v2의 `shop-lab` 프로필과 전용 `shop-lab` 버킷을 준비했을 때의 예입니다. 프로필은 해당 시험 데이터만 읽고 쓸 수 있어야 합니다. 인증 정보를 본문이나 셸 기록에 넣지 마세요. 실제 주소가 다르면 실습 대장과 대조해 아래 허용 목록까지 바꿉니다. [S3 호환 범위](https://docs.ceph.com/en/tentacle/radosgw/s3/) · [AWS CLI 재시도 설정](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-retries.html)

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_s3() (
    set -e
    case "$1" in
        shop.lab.test|vip.lab.test|spare.lab.test) ;;
        *) return 1 ;;
    esac
    export AWS_MAX_ATTEMPTS=1 AWS_PAGER=""
    local_dir=$(mktemp -d)
    key="receipts/$(cat /proc/sys/kernel/random/uuid).txt"
    printf '%s %s %s\n' "$(date -u +%FT%TZ)" "$1" "$key"
    printf '%s\n' "$key" > "$local_dir/source"
    api=(aws --profile shop-lab --endpoint-url "https://$1" s3api)
    "${api[@]}" put-object --bucket shop-lab --key "$key" --body "$local_dir/source"
    "${api[@]}" get-object --bucket shop-lab --key "$key" "$local_dir/result"
    cmp "$local_dir/source" "$local_dir/result"
    printf '원본과 일치 %s\n' "$key"
)
time lab_s3 vip.lab.test
time lab_s3 spare.lab.test
time lab_s3 shop.lab.test
```

첫 두 호출은 각 입구를 직접 시험합니다. 세 번째가 손님이 쓰는 주소입니다. 직접 시험이 모두 끝나면 **정비 중에는 `time lab_s3 shop.lab.test`만 반복**하세요. VIP를 직접 부르면 우회를 건너뛰게 됩니다. 첫 요청까지 시도 횟수에 포함하는 `AWS_MAX_ATTEMPTS=1`을 지정했습니다. CLI가 자동으로 재시도하지 않으므로 짧은 오류도 볼 수 있습니다. 기존 영수증의 다운로드도 별도로 추적하세요. 큰 파일 전송이 있었다면 그 다운로드가 끝난 시각과 내용까지 기록합니다. [업로드](https://docs.aws.amazon.com/cli/latest/reference/s3api/put-object.html) · [다운로드](https://docs.aws.amazon.com/cli/latest/reference/s3api/get-object.html)

### 어디에서 새 요청을 끊어야 할까요?

기본 cephadm 구성의 HAProxy 관리 포트에서 `/stats`를 열면 통계가 보입니다. 하지만 v20.2.5 [설정 템플릿](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/templates/services/ingress/haproxy.cfg.j2#L1-L73)에 있는 `stats socket /var/lib/haproxy/stats`에는 `level admin`이 없고 웹 화면에도 관리 권한을 켜는 설정이 없습니다. HAProxy 2.8의 기본 소켓 권한은 `operator`이며 `set server`에는 관리자 권한이 필요합니다. 화면을 볼 수 있어도 트래픽을 뺄 수 있다고 가정하면 안 됩니다. [소켓 권한](https://docs.haproxy.org/2.8/configuration.html#5.1-level) · [명령 권한 검사](https://github.com/haproxy/haproxy/blob/v2.8.0/src/server.c#L3952-L3960)

이제 **상위 HAProxy가 있는 실습 호스트**에서 작업합니다. 이미 허용된 로컬 관리 소켓만 사용합니다. 경로는 예시입니다. 여러 대로 구성했다면 트래픽을 받을 수 있는 모든 장비에서 상태를 따로 확인하고 적용하세요. 관리 소켓이나 검증된 우회로가 없으면 여기서 멈춥니다. 관리 셸에서 확인한 FSID는 별도 로드 밸런서를 식별하지 않습니다. 호스트와 소켓이 실습 전용인지 대장과 대조하세요.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
LAB_SOCKET=/run/haproxy/shop-lab.sock
lab_proxy() {
    [[ -S "$LAB_SOCKET" ]] || return 1
    printf '%s\n' "$1" | socat - "UNIX-CONNECT:$LAB_SOCKET"
}
lab_proxy 'show cli level'
lab_proxy 'show stat'
```

권한이 `admin`인지, `pxname`이 `shop`인 행에 `svname`이 `vip`와 `spare`인 두 서버가 모두 `UP`인지 봅니다. 이름만 보고 판단하지 말고 양쪽 주소와 포트를 대조합니다. 예정된 실습 경로가 맞고 우회로 시험에 성공했을 때만 다음 한 줄을 적용합니다. [HAProxy Runtime API](https://www.haproxy.com/documentation/haproxy-runtime-api/reference/set-server/)

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_proxy 'set server shop/vip state drain'
lab_proxy 'show stat'
```

| 관찰 | 다음 단계로 넘어갈 조건 |
| --- | --- |
| `shop/vip` | `status`가 `DRAIN`이고 진행 세션 `scur`와 대기열 `qcur`가 0에 도달. 같은 프로세스의 누적 세션 `stot`가 여러 번 관찰해도 증가하지 않음 |
| `shop/spare` | `UP`으로 남고 손님 주소 시험을 반복할 때 `stot`가 증가. 시험 파일 원본 일치와 응답 기한 충족 |
| 실제 RGW와 ingress | 기존 다운로드가 정상 종료. 각 ingress의 `/stats`와 RGW 접근 기록에서 새 고객 요청이나 직접 연결 유입 없음. 정기 상태 확인 요청은 따로 구분 |

`drain` 중에도 상태 확인과 고정 세션 요청이 올 수 있습니다. 소켓 명령이 조용히 끝난 것만으로 성공을 판정하지 마세요. 로드 밸런서가 재기동되거나 바뀌면 상태를 다시 확인합니다. 직접 접속하는 다른 앱이 있거나 기존 요청이 계속 남으면 **RGW를 재시작하지 않습니다.** [HAProxy의 drain 동작](https://docs.haproxy.org/2.8/management.html#9.3) · [통계 필드](https://www.haproxy.com/documentation/haproxy-runtime-api/reference/show-stat/)

### 우회가 확인된 뒤 RGW 한 개만 재시작하기

관리 셸로 돌아와 아래 두 조회를 먼저 실행합니다. 실습 대장에서 정한 `rgw.shop`의 실제 데몬 전체 이름을 확인합니다. 다중 존 구성이라면 같은 이름처럼 보이는 다른 서비스의 인스턴스를 세지 마세요.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_ceph orch ps --service_name rgw.shop --refresh
lab_ceph health detail
```

cephadm에서 RGW의 `rgw_exit_timeout_secs` 기본값은 120초입니다. 0이면 비활성입니다. 활성 상태에서는 종료를 시작한 RGW가 새 요청을 거절하면서 진행 중인 요청을 해당 기한까지 마치려 합니다. 이미 배포된 데몬이 실제로 사용하는 값을 실습 구성 기록에서 확인하세요. 명세를 고쳐도 재배포 전에는 적용되지 않습니다. 이 시간은 **종료 때의 유예 시간**입니다. 유입을 빼고 완료를 확인하는 앞 단계를 대신하지 않습니다. [RGW 종료 시 연결 처리](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/#draining-client-connections-on-shutdown)

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p '정비할 rgw.shop 데몬의 전체 이름: ' rgw_target
[[ "$rgw_target" == rgw.shop.?* ]] && lab_ceph orch daemon restart "$rgw_target"
```

`lab_ceph orch ps --service_name rgw.shop --refresh`를 다시 확인합니다. 원래 대상의 가동 시간이 새로 시작되고 정상 실행 중이며, 다른 RGW도 정상이어야 합니다. ingress 각 호스트의 `/stats`에서 **그 RGW 행**이 다시 `UP`인지 확인합니다. 직접 VIP를 시험하고 해당 RGW의 접근 기록과 요청을 대조합니다. 한 번의 성공이 다른 RGW에서만 왔다면 아직 교체 대상의 정상 동작을 확인하지 못했습니다. 다음 ingress 실험으로 바로 넘어가지 말고 [원래 경로 복귀](#return)를 먼저 마칩니다. [v20.2.5 RGW 정지 사전 검사](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/services/cephadmservice.py#L1193-L1224)

<a id="ingress"></a>

## 4. 입구를 지키는 HAProxy와 Keepalived를 따로 바꾸기

HAProxy는 연결을 받고 요청을 보냅니다. Keepalived는 **어느 호스트가 VIP를 가질지** 결정합니다. VIP가 다른 호스트로 이동한다고 전송 중인 TCP 연결까지 복사되지는 않습니다. 이 절에서도 작업마다 [앞 절의 우회와 드레인](#rgw)을 다시 확인합니다. HAProxy와 Keepalived 실습 중 하나만 선택하고, 나머지는 원래 경로가 복구된 뒤 새로 시작합니다. [ingress의 구성과 인계](https://docs.ceph.com/en/tentacle/cephadm/services/rgw/)

### 현재 입구를 찾기

관리 셸에서 두 데몬 유형의 전체 이름과 호스트를 확인합니다. 실습에서는 VIP가 하나인 서비스만 다룹니다. 여러 VIP를 쓰면 각 주소의 소유자가 다를 수 있습니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_ceph orch ps --daemon_type haproxy --refresh
lab_ceph orch ps --daemon_type keepalived --refresh
```

각 ingress 호스트의 로컬 셸에서 아래를 확인합니다. 예시 관리 포트 `1967`은 실제 `monitor_port`로 바꾸세요. `local_ip`에는 해당 호스트의 HAProxy 관리용 주소를 입력합니다. `/stats`는 실습 관리망에서만 열고 계정 정보는 공유하지 않습니다. 이 예시는 IPv4입니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
ip -br -4 address show
read -r -p '이 호스트의 실습용 관리 IPv4 주소: ' local_ip
curl --fail --show-error --max-time 3 "http://$local_ip:1967/health"
```

모든 호스트를 비교해 VIP가 정확히 한 곳에만 있어야 합니다. 해당 호스트가 현재 입구입니다. `/health`는 Keepalived가 로컬 HAProxy의 응답을 확인하는 경로입니다. 버킷 접근 권한이나 RGW의 저장 성공까지 확인하지 않습니다. 관리 응답이 정상이어도 직접 VIP의 서명된 업로드·다운로드에 실패하면 중단하세요. [Keepalived가 확인하는 주소](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/services/ingress.py#L316-L329) · [VIP별 선출 설정](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/templates/services/ingress/keepalived.conf.j2#L7-L38)

### 선택 A. VIP가 없는 호스트의 HAProxy 한 개

상위 입구에서 `shop/vip`를 다시 드레인하고 대기 호스트가 맞는지 직전에 재확인합니다. 현재 소유자가 움직이거나 한쪽 HAProxy만 정상이라면 변경을 취소합니다. 준비가 되면 관리 셸에서 대기 호스트의 HAProxy만 다시 띄웁니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p 'VIP가 없는 호스트의 haproxy 전체 이름: ' proxy_target
[[ "$proxy_target" == haproxy.?* ]] && lab_ceph orch daemon restart "$proxy_target"
```

기존 VIP 소유자가 유지되는지, 대상 HAProxy의 가동 시간이 갱신됐는지, 두 호스트의 `/health`와 `/stats`가 모두 정상인지 봅니다. 대기 HAProxy의 백엔드 목록도 원래와 일치해야 합니다. 이 결과는 대기 프로세스의 복귀를 확인한 것입니다. **실제 VIP 인수까지 확인하려면** 원래 경로로 먼저 복귀한 뒤 선택 B를 별도 회차로 진행합니다.

### 선택 B. VIP 소유 호스트의 Keepalived 한 개

상위 우회와 드레인을 다시 마칩니다. 다른 호스트에서 HAProxy·Keepalived가 모두 실행 중이고 RGW 백엔드가 정상이어야 합니다. 전환을 관찰할 수 있게 현재 소유 호스트의 Keepalived 하나를 멈춘 뒤 같은 하나를 다시 시작합니다. 중간에 HAProxy도 함께 내리지 마세요.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p '현재 VIP 소유 호스트의 keepalived 전체 이름: ' vip_target
[[ "$vip_target" == keepalived.?* ]] && lab_ceph orch daemon stop "$vip_target"
```

관리 셸의 `orch ps`에서 정지 완료를 확인합니다. 각 호스트의 `ip -br -4 address show`를 반복해 **다른 호스트 한 곳에서만** 같은 VIP가 보이는지 확인합니다. 손님 주소는 우회로에서 계속 시험하고, 인계된 VIP는 `time lab_s3 vip.lab.test`로 별도 시험합니다. VIP가 없거나 두 곳에 보이면 새 변경을 멈추고 상위 우회를 유지합니다. 두 소유자가 보일 때는 통신 분리 여부를 확인하기 전 원래 소유자를 기동하지 않습니다.

정상 인계를 확인한 뒤 관리 셸에서 앞서 멈춘 프로세스만 복귀시킵니다. 인계에 실패해 이전 소유자로 돌아가야 할 때도 다른 소유자가 없고 원래 호스트의 HAProxy와 네트워크가 정상임을 먼저 확인합니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
[[ "$vip_target" == keepalived.?* ]] && lab_ceph orch daemon start "$vip_target"
```

기존 호스트가 다시 VIP를 가져갈 수 있습니다. 복귀 중에도 같은 관찰을 반복하고 마지막 소유자를 기록합니다. VIP 한 곳, 양쪽 데몬 정상, 직접 VIP의 새 연결과 내용 일치가 함께 확인될 때만 손님 경로를 원래대로 되돌립니다. [VIP 우선순위를 생성하는 코드](https://github.com/ceph/ceph/blob/v20.2.5/src/pybind/mgr/cephadm/services/ingress.py#L334-L352)

<a id="return"></a>

## 5. 응답을 놓쳤거나 중간부터 다시 시작한다면

| 다시 접속했을 때 보이는 상태 | 이어 갈 지점 |
| --- | --- |
| 관리 명령의 응답을 잃음 | FSID를 다시 확인하고 `lab_ceph orch ps --refresh`, `lab_ceph health detail`, 역할별 조회를 먼저 반복합니다. 결과가 불명확하면 변경을 다시 보내지 않습니다. |
| 원래 대상 하나가 계속 정지 상태 | 정지 원인과 남은 작업 예약을 확인합니다. 원인을 해결하고 격리가 필요 없을 때만 원래 대상 하나를 기동합니다. Keepalived는 선택 B에서 설명한 VIP 소유권부터 확인합니다. |
| 데몬은 실행 중이지만 이름 변경이나 S3 검증 실패 | 추가 정비를 멈춥니다. S3는 정상 우회로를 유지하고, 확인되지 않은 주문은 같은 번호로 결과를 대조합니다. [앱별 복구 판단](../continuity.md) |
| 정비 전부터 경로 우회가 실패 | 데몬을 건드리지 않습니다. 원래 경로가 여전히 정상일 때만 아래 복귀 절차로 배정을 되돌립니다. |

**정지한 대상 복귀** — 원래 작업 기록에서 전체 이름을 확인합니다. 이미 실행 중이거나 인계 중인 데몬에는 적용하지 않습니다. 아래는 MDS·RGW·HAProxy 중 정지한 한 개만을 위한 예외 절차입니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
read -r -p '정지 상태와 복귀 조건을 확인한 원래 데몬 이름: ' stopped_name
case "$stopped_name" in
    mds.?*|rgw.shop.?*|haproxy.?*) lab_ceph orch daemon start "$stopped_name" ;;
    *) printf '실습 대상 이름을 다시 확인하세요.\n' >&2 ;;
esac
```

**원래 경로 복귀** — S3 실험에서 VIP와 시험 업로드가 모두 정상이고 `shop/vip`가 여전히 드레인 상태라면, 앞에서 변경한 모든 **상위 HAProxy**에서 원래 배정 상태로 되돌립니다. 처음에 두 경로 모두 `UP`이었던 실습 구성입니다.

<!-- lab: skip reason="별도 Ceph 실습망과 역할별 전용 셸 필요" -->
```bash
lab_proxy 'set server shop/vip state ready'
lab_proxy 'show stat'
```

손님 주소에서 다시 여러 건을 발급합니다. `shop/vip`가 `UP`이고 실제로 새 요청을 받는지, 우회로도 여전히 정상인지 봅니다. 오류가 다시 나타나면 정상 우회로를 확인한 뒤 원래 경로에 들어오는 새 요청을 다시 빼고 조사합니다. 시간 초과나 내용 불일치는 뒤늦게 정상화되어도 기록에 남깁니다. 데몬의 가동 시간, 손님 요청 결과, 다음 장애를 받을 대기 여유까지 확인했다면 그때 다음 하나를 정비할 수 있습니다.

[12강으로 돌아가기](../lessons/12-daemons.md) · [가게 문을 연 채 장비 정비하기](../maintenance.md) · [실습 준비](README.md)
