# Sentry SDK LAB 공용 함수. 사용(저장소 루트): source observability/sentry/labs/env.sh
#   lab_up     lab-workspaces/sentry-sdk에 @sentry/node 고정 버전 설치 + 예제 복사
#   lab_check  메모리 transport 예제가 SDK_MEMORY_PASS로 끝나는지 확인
#   lab_down   lab-workspaces/sentry-sdk 삭제
# Sentry 서버·DSN·계정은 쓰지 않습니다. 예제 transport는 envelope를 메모리에만 보관합니다.
SENTRY_LAB_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SENTRY_REPO="$(cd "$SENTRY_LAB_SRC/../../.." && pwd)"
export SENTRY_SDK_VERSION=${VERSION_SENTRY_NODE:-11.23.0}
export SENTRY_SDK_DIR=${SENTRY_SDK_DIR:-$SENTRY_REPO/lab-workspaces/sentry-sdk}

lab_up() {        # 두 번 불러도 안전: 이미 같은 버전이 있으면 설치를 건너뜀
  mkdir -p "$SENTRY_SDK_DIR" || return 1
  cp "$SENTRY_LAB_SRC/sdk-memory.mjs" "$SENTRY_SDK_DIR/"
  ( cd "$SENTRY_SDK_DIR" || exit 1
    [ -f package.json ] || npm init -y >/dev/null
    if [ "$(node -p "require('@sentry/node/package.json').version" 2>/dev/null)" != "$SENTRY_SDK_VERSION" ]; then
      npm install --save-exact --ignore-scripts --no-audit --no-fund "@sentry/node@$SENTRY_SDK_VERSION" >/dev/null || exit 1
    fi
    echo "node $(node --version) · @sentry/node $(node -p "require('@sentry/node/package.json').version") · $SENTRY_SDK_DIR" )
}
lab_check() {     # 통과 exit 0, 실패면 FAIL: 이유
  local out
  out=$(cd "$SENTRY_SDK_DIR" 2>/dev/null && node sdk-memory.mjs) || { echo "FAIL: sdk-memory.mjs 실패(lab_up을 먼저 실행)"; return 1; }
  grep -q '"SDK_MEMORY_PASS"' <<<"$out" || { echo "FAIL: SDK_MEMORY_PASS가 아님"; return 1; }
  node "$SENTRY_LAB_SRC/sampling-oracle.mjs" | grep -q '"assertions": "PASS"' || { echo "FAIL: sampling-oracle 실패"; return 1; }
  echo "OK: SDK 메모리 transport PASS · sampling oracle PASS"
}
lab_down() {
  rm -rf "$SENTRY_SDK_DIR"
  echo "남은 작업 폴더: $([ -e "$SENTRY_SDK_DIR" ] && echo "$SENTRY_SDK_DIR" || echo 없음)"
}
