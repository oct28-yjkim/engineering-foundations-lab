# Sentry LAB 공용 함수. 사용(저장소 루트): source observability/sentry/labs/env.sh
#   lab_up     lab-workspaces/sentry-sdk에 @sentry/node·esbuild 고정 버전 설치 + 예제(kit.mjs 등) 복사
#   lab_check  메모리 transport 예제가 SDK_MEMORY_PASS로 끝나고 샘플링 oracle이 PASS인지 확인
#   lab_down   lab-workspaces/sentry-sdk, lab-workspaces/sentry-self-hosted 삭제
#   sh_fetch   06강용: getsentry/self-hosted를 고정 태그로 얕게 받아 옴(실행하지 않고 구성만 읽음)
# Sentry 서버·DSN·계정은 쓰지 않습니다. 예제 transport는 envelope를 메모리나 127.0.0.1 가짜 Relay에만 보냅니다.
SENTRY_LAB_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SENTRY_REPO="$(cd "$SENTRY_LAB_SRC/../../.." && pwd)"
export SENTRY_SDK_VERSION=${VERSION_SENTRY_NODE:-11.23.0}
export ESBUILD_VERSION=${VERSION_ESBUILD:-0.28.2}
export SENTRY_SELF_HOSTED_VERSION=${VERSION_SENTRY_SELF_HOSTED:-26.11.0}
export SENTRY_SDK_DIR=${SENTRY_SDK_DIR:-$SENTRY_REPO/lab-workspaces/sentry-sdk}
export SENTRY_SH_DIR=${SENTRY_SH_DIR:-$SENTRY_REPO/lab-workspaces/sentry-self-hosted}

_pkg_version() { node -p "require('$1/package.json').version" 2>/dev/null; }

lab_up() {        # 두 번 불러도 안전: 이미 같은 버전이 있으면 설치를 건너뜀
  mkdir -p "$SENTRY_SDK_DIR" || return 1
  cp "$SENTRY_LAB_SRC"/sdk-memory.mjs "$SENTRY_LAB_SRC"/kit.mjs "$SENTRY_SDK_DIR/"
  ( cd "$SENTRY_SDK_DIR" || exit 1
    [ -f package.json ] || npm init -y >/dev/null
    local want=()
    [ "$(_pkg_version @sentry/node)" = "$SENTRY_SDK_VERSION" ] || want+=("@sentry/node@$SENTRY_SDK_VERSION")
    [ "$(_pkg_version esbuild)" = "$ESBUILD_VERSION" ] || want+=("esbuild@$ESBUILD_VERSION")
    if [ ${#want[@]} -gt 0 ]; then
      npm install --save-exact --ignore-scripts --no-audit --no-fund "${want[@]}" >/dev/null || exit 1
    fi
    echo "node $(node --version) · @sentry/node $(_pkg_version @sentry/node) · esbuild $(_pkg_version esbuild) · $SENTRY_SDK_DIR" )
}
lab_check() {     # 통과 exit 0, 실패면 FAIL: 이유
  local out
  [ -f "$SENTRY_SDK_DIR/kit.mjs" ] || lab_up >/dev/null || { echo "FAIL: lab_up 실패"; return 1; }
  out=$(cd "$SENTRY_SDK_DIR" 2>/dev/null && node sdk-memory.mjs) || { echo "FAIL: sdk-memory.mjs 실패"; return 1; }
  grep -q '"SDK_MEMORY_PASS"' <<<"$out" || { echo "FAIL: SDK_MEMORY_PASS가 아님"; return 1; }
  node "$SENTRY_LAB_SRC/sampling-oracle.mjs" | grep -q '"assertions": "PASS"' || { echo "FAIL: sampling-oracle 실패"; return 1; }
  echo "OK: SDK 메모리 transport PASS · sampling oracle PASS"
}
lab_down() {
  rm -rf "$SENTRY_SDK_DIR" "$SENTRY_SH_DIR"
  echo "남은 작업 폴더: $( { [ -e "$SENTRY_SDK_DIR" ] && echo "$SENTRY_SDK_DIR"; [ -e "$SENTRY_SH_DIR" ] && echo "$SENTRY_SH_DIR"; } || echo 없음)"
}
sh_fetch() {      # 이미 같은 태그가 있으면 건너뜀. 약 2.3MB
  if [ "$(git -C "$SENTRY_SH_DIR" describe --tags 2>/dev/null)" != "$SENTRY_SELF_HOSTED_VERSION" ]; then
    rm -rf "$SENTRY_SH_DIR"
    git -c advice.detachedHead=false clone -q --depth 1 --branch "$SENTRY_SELF_HOSTED_VERSION" https://github.com/getsentry/self-hosted "$SENTRY_SH_DIR" || return 1
  fi
  echo "self-hosted $(git -C "$SENTRY_SH_DIR" describe --tags)"
}
# docker-compose.yml의 services 아래 서비스 이름과 profiles 값을 "이름 프로필" 줄로 출력
sh_services() {
  awk '/^services:/{s=1;next} /^[a-z]/{s=0}
       s && /^  [a-z0-9-]+:$/{if(n!="")print n, (p==""?"(항상)":p); n=$1; sub(":","",n); p=""; next}
       s && /^    profiles:/{getline; sub(/^ *- */,""); p=$0}
       END{if(n!="")print n, (p==""?"(항상)":p)}' "$SENTRY_SH_DIR/docker-compose.yml"
}
