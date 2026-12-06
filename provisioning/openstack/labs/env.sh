# OpenStack LAB 환경. DevStack 호스트(Ubuntu 24.04)의 bash에서 불러옵니다.
#   source ~/engineering-foundations-lab/provisioning/openstack/labs/env.sh
#   lab_up     DevStack 관리자 자격 증명을 불러오고 토큰 발급 확인
#   lab_check  Nova·Neutron·Cinder 서비스가 모두 up인지 확인
#   lab_down   강의 00~07이 만든 이름의 리소스만 지움(DevStack 자체는 그대로)
#   lab_left   강의가 만든 이름의 리소스가 남았는지 목록
# 규격: foundations/lab-standard.md · DevStack 설치: provisioning/openstack/devstack-setup.md

export DEVSTACK_DIR="${DEVSTACK_DIR:-$HOME/devstack}"

# 강의가 만드는 리소스 이름(강의 본문과 같게 유지)
OS_LAB_SERVERS='^(vm[0-9]+|g-[a-z0-9-]+|n-[a-z0-9-]+|p-[a-z0-9-]+|net-vm[0-9]+|vol-vm[0-9]+|bfv-vm[0-9]*|ops-[a-z0-9-]+|bad[0-9]+)$'
OS_LAB_VOLUMES='^(v1|v1-copy|v-boot|data1|data1-copy|ops-vol|bfv-[a-z0-9-]+)$'
OS_LAB_SNAPSHOTS='^(s1|snap1)$'
OS_LAB_IMAGES='^(my-cirros|private-img|g-snap[0-9]+|wrong-format|g-[a-z0-9-]+)$'
OS_LAB_FLAVORS='^(needs-lab|over-quota|over-host)$'

os_admin() {  # 관리자 자격 증명(프로젝트 admin)
  [ -f "$DEVSTACK_DIR/openrc" ] && command -v openstack > /dev/null || return 1
  # shellcheck disable=SC1091
  source "$DEVSTACK_DIR/openrc" admin admin > /dev/null
}

_os_names() {  # _os_names <list 명령...> -- 정규식 : 이름이 맞는 리소스 ID
  local re="${*: -1}"; set -- "${@:1:$#-1}"
  openstack "$@" -f value -c ID -c Name 2>/dev/null | awk -v re="$re" '$2 ~ re {print $1}'
}

lab_up() {
  [ -f "$DEVSTACK_DIR/openrc" ] || { echo "FAIL: $DEVSTACK_DIR/openrc 없음 — devstack-setup.md로 DevStack을 먼저 설치하세요"; return 1; }
  command -v openstack > /dev/null || { echo "FAIL: openstack CLI 없음"; return 1; }
  os_admin
  openstack token issue -f value -c expires > /dev/null || { echo "FAIL: Keystone 토큰 발급 실패"; return 1; }
  echo "OpenStack: $OS_AUTH_URL region=${OS_REGION_NAME:-RegionOne} project=$OS_PROJECT_NAME"
}

lab_check() {
  os_admin || { echo "FAIL: DevStack openrc 또는 openstack CLI 없음"; return 1; }
  local bad
  bad=$(openstack compute service list -f value -c Binary -c State | awk '$2 != "up"')
  [ -z "$bad" ] || { echo "FAIL: Nova 서비스 down: $bad"; return 1; }
  bad=$(openstack network agent list -f value -c Binary -c Alive | awk '$2 != "True" && $2 != ":-)"')
  [ -z "$bad" ] || { echo "FAIL: Neutron 에이전트 응답 없음: $bad"; return 1; }
  bad=$(openstack volume service list -f value -c Binary -c State 2>/dev/null | awk '$2 != "up"')
  [ -z "$bad" ] || { echo "FAIL: Cinder 서비스 down: $bad"; return 1; }
  openstack image list -f value -c Name | grep -q . || { echo "FAIL: 이미지가 하나도 없음"; return 1; }
  echo "OK: Keystone 토큰, Nova·Neutron·Cinder 서비스 up, 이미지 있음"
}

lab_left() {
  os_admin || return 0
  {
    _os_names server list --all-projects "$OS_LAB_SERVERS" | sed 's/^/server /'
    _os_names volume list --all-projects "$OS_LAB_VOLUMES" | sed 's/^/volume /'
    _os_names volume snapshot list --all-projects "$OS_LAB_SNAPSHOTS" | sed 's/^/snapshot /'
    _os_names image list "$OS_LAB_IMAGES" | sed 's/^/image /'
    _os_names router list '^lab-router$' | sed 's/^/router /'
    _os_names network list '^lab-net$' | sed 's/^/network /'
    _os_names project list '^lab-[ab]$' | sed 's/^/project /'
  }
}

lab_down() {
  os_admin || { echo "DevStack 없음 — 지울 LAB 리소스 없음"; return 0; }
  local id fip
  for id in $(_os_names server list --all-projects "$OS_LAB_SERVERS"); do
    for fip in $(openstack floating ip list --port "$(openstack port list --server "$id" -f value -c ID | head -1)" -f value -c ID 2>/dev/null); do
      openstack floating ip delete "$fip"
    done
    openstack server delete --wait "$id"
  done
  for id in $(_os_names volume snapshot list --all-projects "$OS_LAB_SNAPSHOTS"); do openstack volume snapshot delete "$id"; done
  sleep 5
  for id in $(_os_names volume list --all-projects "$OS_LAB_VOLUMES"); do openstack volume delete --force "$id" 2>/dev/null || openstack volume delete "$id"; done
  for id in $(_os_names image list "$OS_LAB_IMAGES"); do openstack image delete "$id"; done
  for id in $(_os_names flavor list --all "$OS_LAB_FLAVORS"); do openstack flavor delete "$id"; done
  openstack server group delete spread 2>/dev/null
  openstack port delete ops-port 2>/dev/null
  if openstack router show lab-router > /dev/null 2>&1; then
    openstack router remove subnet lab-router lab-subnet 2>/dev/null
    openstack router unset --external-gateway lab-router 2>/dev/null
    openstack router delete lab-router
  fi
  for id in $(openstack port list --network lab-net -f value -c ID 2>/dev/null); do openstack port delete "$id" 2>/dev/null; done
  openstack network delete lab-net 2>/dev/null
  openstack security group delete lab-sg 2>/dev/null
  openstack keypair delete lab-key 2>/dev/null
  openstack user delete alice bob 2>/dev/null
  openstack project delete lab-a lab-b 2>/dev/null
  openstack trait delete CUSTOM_LAB 2>/dev/null
  local left; left=$(lab_left)
  echo "남은 LAB 리소스: $(printf '%s' "$left" | grep -c .)개"
  [ -z "$left" ] || echo "$left"
}
