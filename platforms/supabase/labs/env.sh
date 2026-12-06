#!/usr/bin/env bash
# Supabase RLS LAB 환경. 저장소 루트에서: source platforms/supabase/labs/env.sh
# Ubuntu·Amazon Linux 공용 bash + Docker Compose. 규격: foundations/lab-standard.md
SB_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SB_LAB
SB_COMPOSE=(docker compose -f "$SB_LAB/compose.yaml")

# sbq: 컨테이너 안 psql(postgres 역할). 예) sbq -c 'select 1'   /   sbq < 파일.sql
sbq() { "${SB_COMPOSE[@]}" exec -T db psql -X -q -U postgres -d postgres -v ON_ERROR_STOP=1 "$@"; }

# lab_up: DB 기동 → 준비 대기 → Auth 함수(전체 스택과 같은 정의) 적용. 두 번 불러도 안전
lab_up() {
  command -v docker >/dev/null || { echo "FAIL: docker 없음"; return 1; }
  "${SB_COMPOSE[@]}" up -d --wait --quiet-pull >/dev/null 2>&1 || { echo "FAIL: compose up 실패"; "${SB_COMPOSE[@]}" logs --tail 20; return 1; }
  "${SB_COMPOSE[@]}" exec -T db psql -X -q -U supabase_admin -d postgres -v ON_ERROR_STOP=1 < "$SB_LAB/auth-functions.sql" \
    || { echo "FAIL: auth 함수 적용 실패"; return 1; }
  echo "준비 완료: $(sbq -At -c 'show server_version'), 127.0.0.1:54322"
}
# lab_down: 컨테이너·볼륨·네트워크 삭제
lab_down() {
  "${SB_COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1
  echo "남은 컨테이너 $(docker ps -aq --filter label=efl.course=supabase | wc -l)개"
}
# lab_check: 사용자 A로 흉내 낸 요청이 자기 행 하나만 보는지(RLS + auth.uid())
lab_check() {
  local n
  n=$(sbq -At -c "begin; set local role authenticated;
    select set_config('request.jwt.claims', '{\"sub\":\"00000000-0000-0000-0000-000000000001\",\"role\":\"authenticated\"}', true);
    select auth.uid(); rollback;" 2>&1 | grep -c '^00000000-0000-0000-0000-000000000001$')
  [ "$n" = 1 ] || { echo "FAIL: auth.uid()가 request.jwt.claims의 sub를 읽지 못함"; return 1; }
  n=$(sbq -At < "$SB_LAB/rls-walkthrough.sql" | grep -c '^1|alpha-updated$')
  [ "$n" -ge 2 ] || { echo "FAIL: rls-walkthrough.sql에서 A 자기 행 수정 결과가 기대와 다름"; return 1; }
  echo "OK: auth.uid()·RLS 입문 SQL 정상"
}
