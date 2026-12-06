# Vault·OpenBao 공통 LAB 환경. 사용법:
#   export PRODUCT=openbao   # 또는 vault (기본값 openbao)
#   source secrets-management/shared/labs/env.sh
#   lab_up            # dev 서버 시작 (메모리 저장, 자동 unseal)
#   api GET sys/health | jq
#   cli kv get secret/demo
#   lab_check         # health·KV 쓰기·읽기 확인
#   lab_down
# 실제 비밀·운영 토큰을 넣지 마세요. dev 서버는 재시작하면 모든 데이터가 사라집니다.

: "${PRODUCT:=openbao}"
case "$PRODUCT" in
  openbao) IMAGE="${IMAGE:-openbao/openbao:2.7.3}"; CLI=bao;   PREFIX=BAO ;;
  vault)   IMAGE="${IMAGE:-hashicorp/vault:2.2.2}"; CLI=vault; PREFIX=VAULT ;;
  *) echo "PRODUCT는 openbao 또는 vault" >&2; return 1 2>/dev/null || exit 1 ;;
esac
: "${LAB_PORT:=8200}"                       # 호스트 쪽 포트 (127.0.0.1에만 열림)
: "${LAB_NAME:=seclab-$PRODUCT}"            # 컨테이너 이름
: "${LAB_NET:=seclab}"                      # 실습용 docker 네트워크 (DB 등 다른 컨테이너와 공유)
: "${TOKEN:=lab-root}"                      # dev 서버 root 토큰 (공개 실습용 값)
ADDR="http://127.0.0.1:${LAB_PORT}"
export PRODUCT IMAGE CLI PREFIX LAB_PORT LAB_NAME LAB_NET TOKEN ADDR

# HTTP API 호출: api <METHOD> <path(v1 뒤)> [JSON 본문]
api() {
  local m=$1 p=$2; shift 2
  curl -s --noproxy '*' -X "$m" -H "X-Vault-Token: ${API_TOKEN:-$TOKEN}" \
       -H 'Content-Type: application/json' ${1:+-d "$1"} "$ADDR/v1/$p"
}

# 상태 코드만 보기: code <METHOD> <path> [JSON 본문]
code() {
  local m=$1 p=$2; shift 2
  curl -s --noproxy '*' -o /dev/null -w '%{http_code}\n' -X "$m" \
       -H "X-Vault-Token: ${API_TOKEN:-$TOKEN}" ${1:+-d "$1"} "$ADDR/v1/$p"
}

# 컨테이너 안의 CLI 실행: cli <명령...>  (vault/bao 명령이 같은 문법)
cli() {
  # 터미널에서 붙여 넣을 때 -i가 다음 줄까지 먹지 않도록, 파이프 입력일 때만 -i를 씁니다.
  local it=(); [ -t 0 ] || it=(-i)
  docker exec "${it[@]}" -e "${PREFIX}_ADDR=http://127.0.0.1:8200" \
    -e "${PREFIX}_TOKEN=${CLI_TOKEN:-$TOKEN}" "$LAB_NAME" "$CLI" "$@"
}

lab_net() { docker network inspect "$LAB_NET" >/dev/null 2>&1 || docker network create "$LAB_NET" >/dev/null; }

lab_up() {
  lab_net
  docker rm -f "$LAB_NAME" >/dev/null 2>&1
  docker run -d --name "$LAB_NAME" --network "$LAB_NET" --cap-add IPC_LOCK \
    -p "127.0.0.1:${LAB_PORT}:8200" "$IMAGE" \
    server -dev -dev-root-token-id="$TOKEN" -dev-listen-address=0.0.0.0:8200 >/dev/null || return 1
  local i
  for i in $(seq 1 30); do
    [ "$(curl -s --noproxy '*' -o /dev/null -w '%{http_code}' "$ADDR/v1/sys/health")" = 200 ] && {
      echo "$PRODUCT 준비 완료: $ADDR ($(api GET sys/health | jq -r .version))"; return 0; }
    sleep 1
  done
  echo "서버가 30초 안에 준비되지 않음: docker logs $LAB_NAME 확인" >&2; return 1
}

# 정상 기능 한 묶음: health → KV 쓰기 → 읽기 → 삭제. 통과 exit 0, 실패면 FAIL: 이유
lab_check() {
  local c v
  [ "$(code GET sys/health)" = 200 ] || lab_up >/dev/null || { echo "FAIL: lab_up 실패"; return 1; }
  c=$(code GET sys/health)
  [ "$c" = 200 ] || { echo "FAIL: sys/health $c"; return 1; }
  c=$(code POST secret/data/lab-check '{"data":{"ok":"yes"}}')
  [ "$c" = 200 ] || { echo "FAIL: KV 쓰기 $c"; return 1; }
  v=$(api GET secret/data/lab-check | jq -r .data.data.ok)
  [ "$v" = yes ] || { echo "FAIL: KV 읽기 값 '$v'"; return 1; }
  api DELETE secret/metadata/lab-check >/dev/null
  echo "OK: $PRODUCT $(api GET sys/health | jq -r .version) health·KV 쓰기·읽기"
}

# 강의에서 만든 컨테이너·볼륨·네트워크까지 모두 삭제하고 남은 것을 출력
lab_down() {
  local c
  for c in "$LAB_NAME" "$LAB_NAME-agent" seclab-pg seclab-seal seclab-raft-1 seclab-raft-2 seclab-raft-3; do
    docker rm -f "$c" >/dev/null 2>&1
  done
  docker volume rm seclab-seal-data seclab-raft-data1 seclab-raft-data2 seclab-raft-data3 >/dev/null 2>&1
  docker network rm seclab-seal seclab-raft >/dev/null 2>&1
  [ -n "$(docker ps -q --filter network="$LAB_NET")" ] || docker network rm "$LAB_NET" >/dev/null 2>&1
  echo "$LAB_NAME 삭제 · 남은 seclab 컨테이너: $(docker ps -aq --filter name=seclab | wc -l)"
}
