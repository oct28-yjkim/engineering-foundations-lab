# 첫 클라우드 — 생성·접속·관측·정리

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 생성한 서버와 접속 경로 → 정상 응답과 정리 후의 자원 목록

1. **Skydive에 요청** “이 문서에서 ‘생성한 서버와 접속 경로’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **정상 응답과 정리 후의 자원 목록**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[실습 입구](README.md) · [환경](../environment.md) · [사건](incidents.md)

**전용 학습 프로젝트의 일반 사용자**로 진행하는 Bash 수동 LAB입니다. 명령 블록마다 결과를 확인합니다. 실패한 생성 명령은 자동 rollback되지 않으므로 재실행 전 원장을 확인합니다. 이 문서의 기대값은 실제 실행 기록이 아닙니다.

## 1. 대상과 입력 준비

새 Bash 세션에서 다른 클라우드의 `OS_*` 환경 변수가 섞이지 않았는지 확인하고, 저장소 루트에서 시작합니다. 아래 대문자 입력을 실제 값으로 바꿉니다. `CLIENT_CIDR`은 SSH/HTTP 클라이언트의 실제 source 범위이며 호스트 NAT가 있으면 주소가 바뀔 수 있습니다. `DNS_IP`는 이 실습망에서 도달 가능한 DNS입니다.

```bash
export LAB_CLOUD=openstack-lab
export PROJECT_ID=REPLACE_PROJECT_UUID
export IMAGE_ID=REPLACE_UBUNTU_CLOUD_IMAGE_UUID
export FLAVOR_ID=REPLACE_FLAVOR_UUID
export EXTERNAL_NET_ID=REPLACE_EXTERNAL_NETWORK_UUID
export CLIENT_CIDR=REPLACE_CLIENT_IPV4_CIDR
export DNS_IP=REPLACE_REACHABLE_DNS_IPV4
export LAB_CIDR=10.77.0.0/24
export LAB_NAME=REPLACE_UNIQUE_LAB_PREFIX
export PUBLIC_KEY_FILE=REPLACE_PUBLIC_KEY_ABSOLUTE_PATH
export PRIVATE_KEY_FILE=REPLACE_PRIVATE_KEY_ABSOLUTE_PATH
osc() { command openstack --os-cloud "$LAB_CLOUD" "$@"; }
```

프로젝트 ID와 CIDR 충돌·이미지 최소 RAM/disk·키 파일을 확인합니다. `token issue` 전체 출력 대신 project_id만 조회합니다. 예상값과 다르면 이 세션에서 중단합니다.

```bash
ACTUAL_PROJECT_ID=$(osc token issue -f value -c project_id)
test "$ACTUAL_PROJECT_ID" = "$PROJECT_ID" || { echo 'project mismatch'; exit 1; }
osc image show "$IMAGE_ID" -f yaml -c id -c status -c min_disk -c min_ram
osc flavor show "$FLAVOR_ID" -f yaml -c id -c ram -c disk -c vcpus
osc network show "$EXTERNAL_NET_ID" -f yaml -c id -c router:external
osc quota show "$PROJECT_ID"
```

일부 quota 필드는 서비스/권한에 따라 제공되지 않습니다. 거부를 0으로 간주하지 않습니다. 외부 network는 관리자가 준비한 기존 자원이며 이 LAB에서 생성·삭제하지 않습니다. 공개키만 업로드하며 개인키는 저장소 밖에 둡니다.

## 2. network → subnet → router → security group

먼저 빈 작업 원장에 `run_id / project / resource_type / UUID / owner / created_at / retained` 칸을 만듭니다. 각 생성이 성공할 때마다 반환 UUID를 기록합니다. 이름은 고유하게 정하되 이름만으로 소유권을 판단하지 않습니다.

```bash
NET_ID=$(osc network create "$LAB_NAME-net" -f value -c id)
SUBNET_ID=$(osc subnet create "$LAB_NAME-subnet" --network "$NET_ID" --subnet-range "$LAB_CIDR" --dns-nameserver "$DNS_IP" -f value -c id)
ROUTER_ID=$(osc router create "$LAB_NAME-router" -f value -c id)
osc router set --external-gateway "$EXTERNAL_NET_ID" "$ROUTER_ID"
osc router add subnet "$ROUTER_ID" "$SUBNET_ID"
SG_ID=$(osc security group create "$LAB_NAME-sg" -f value -c id)
SSH_RULE_ID=$(osc security group rule create --ingress --ethertype IPv4 --protocol tcp --dst-port 22 --remote-ip "$CLIENT_CIDR" "$SG_ID" -f value -c id)
HTTP_RULE_ID=$(osc security group rule create --ingress --ethertype IPv4 --protocol tcp --dst-port 8080 --remote-ip "$CLIENT_CIDR" "$SG_ID" -f value -c id)
osc security group rule list "$SG_ID"
```

이 예시는 IPv4입니다. 새 SG의 egress 기본 규칙을 실제로 확인합니다. DNS·패키지 설치가 가능해야 cloud-init이 끝납니다. ingress 규칙은 해당 클라이언트 범위만 허용합니다. 다른 SG·port security 설정이 의도하지 않은 허용을 만드는지 뒤에서 확인합니다.

## 3. VM과 Floating IP

```bash
KEY_NAME="$LAB_NAME-key"
osc keypair create --public-key "$PUBLIC_KEY_FILE" "$KEY_NAME"
SERVER_ID=$(osc server create "$LAB_NAME-web" --image "$IMAGE_ID" --flavor "$FLAVOR_ID" --network "$NET_ID" --security-group "$SG_ID" --key-name "$KEY_NAME" --user-data provisioning/openstack/labs/config/cloud-init.yaml -f value -c id)
osc server show "$SERVER_ID" -f yaml -c id -c status
```

5~10초 간격으로 `server show`를 직접 확인하고 **최대 5분**에 ACTIVE 또는 ERROR를 판정합니다. 시간 초과 시 실패 원인을 조사하고 같은 create를 반복하지 않습니다. ACTIVE 뒤에 실제 port와 security group 연결을 확인합니다.

```bash
osc port list --server "$SERVER_ID"
osc server show "$SERVER_ID" -f yaml -c security_groups -c addresses
FIP_ID=$(osc floating ip create "$EXTERNAL_NET_ID" -f value -c id)
FIP_ADDRESS=$(osc floating ip show "$FIP_ID" -f value -c floating_ip_address)
osc server add floating ip "$SERVER_ID" "$FIP_ADDRESS"
```

관리망 클라이언트에서 외부 network까지 라우팅이 있어야 합니다. FIP 할당·연결은 경로 존재를 보장하지 않습니다. 키·주소·라우팅을 확인한 뒤 SSH host key fingerprint를 console 등 신뢰할 경로와 대조하고 접속합니다. 검증을 끄는 SSH 옵션은 사용하지 않습니다.

```bash
ssh -i "$PRIVATE_KEY_FILE" "ubuntu@$FIP_ADDRESS"
```

게스트 안에서는 `cloud-init status --wait`를 최대 5분까지 관찰합니다. 지연 시 무한 대기하지 않고 다른 세션/console에서 로그를 확인합니다. `sudo systemctl status openstack-lab-web`, `sudo journalctl -u openstack-lab-web --no-pager -n 50`, `curl --max-time 5 http://127.0.0.1:8080/`로 초기화와 local HTTP를 구분합니다. Ubuntu가 아닌 이미지라면 사용자와 패키지·systemd 전제를 먼저 수정해야 합니다.

호스트 클라이언트에서 다음 응답이 정확히 `openstack-lab-ok`인지 확인합니다.

```bash
curl --fail --connect-timeout 5 --max-time 10 "http://$FIP_ADDRESS:8080/"
```

## 4. 볼륨과 정상 기준선

```bash
VOLUME_ID=$(osc volume create --size 1 "$LAB_NAME-data" -f value -c id)
osc volume show "$VOLUME_ID" -f yaml -c id -c status
```

최대 5분 내 `available`을 확인한 다음 연결합니다. 오류나 timeout이면 중단합니다.

```bash
osc server add volume "$SERVER_ID" "$VOLUME_ID"
osc volume show "$VOLUME_ID" -f yaml -c id -c status -c attachments
python3 provisioning/openstack/labs/observe.py --run --cloud "$LAB_CLOUD" --expect-project-id "$PROJECT_ID" --server "$SERVER_ID" --network "$NET_ID" --volume "$VOLUME_ID"
```

`in-use`와 게스트 디스크 표시를 확인하되 임의 `/dev/vdb`를 바로 format하지 않습니다. 실제 파일·checksum은 [스토리지 LAB](storage-recovery.md)의 장치 식별 절차를 따릅니다. 기본 기준선은 SSH·HTTP marker·데이터 checksum·API 상태·포트/SG·소요 시간을 함께 남깁니다. 이후 [두 사건](incidents.md)으로 이동합니다.

## 5. 정리와 잔존 자원

기록할 데이터와 복구 실습이 끝났을 때만 정리합니다. 게스트에서 작성 중인 작업을 멈추고 `sync`·unmount한 뒤 volume을 분리하여 `available`과 attachment 해제를 확인합니다. 보존할 볼륨은 삭제 단계에서 제외하고 원장에 남깁니다.

```bash
osc server remove volume "$SERVER_ID" "$VOLUME_ID"
# Confirm volume available and no attachment before continuing.
osc server remove floating ip "$SERVER_ID" "$FIP_ADDRESS"
osc floating ip delete "$FIP_ID"
osc server delete --wait "$SERVER_ID"
# Only if the recorded synthetic volume is no longer needed:
osc volume delete "$VOLUME_ID"
osc router remove subnet "$ROUTER_ID" "$SUBNET_ID"
osc router unset --external-gateway "$ROUTER_ID"
osc router delete "$ROUTER_ID"
osc subnet delete "$SUBNET_ID"
osc network delete "$NET_ID"
osc security group delete "$SG_ID"
osc keypair delete "$KEY_NAME"
```

복구 LAB에서 서버를 교체했다면 원장의 현재 SERVER_ID와 attachment 상태에 맞춰 적용합니다. 이미 분리된 volume에 remove를 반복하지 않습니다. 실패한 정리는 해당 UUID의 의존 객체를 조사하고, 외부 network·이미지·flavor·프로젝트를 삭제하지 않습니다. 정확 UUID의 `show`가 Not Found인지 확인하며, 인증/권한 오류를 삭제 성공으로 세지 않습니다.

참고: [server CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/server.html), [network CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/network.html), [security group rule CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/security-group-rule.html), [volume CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/volume.html). 실제 설치 CLI의 `--help`와 extension 차이를 확인합니다.
