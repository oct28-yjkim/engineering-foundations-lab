#!/usr/bin/env bash
# Supabase 로컬 스택 LAB 환경. 저장소 루트에서: source platforms/supabase/labs/env.sh
# Ubuntu·Amazon Linux 공용 bash + Docker Compose + curl·jq·python3. 규격: foundations/lab-standard.md
SB_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SB_LAB
SB_COMPOSE=(docker compose -f "$SB_LAB/compose.yaml")

# --- 로컬 전용 비밀값(127.0.0.1에만 노출되는 학습 환경. 운영에서 재사용 금지) ---
export SB_DB_PASSWORD="efl-local-postgres-password"
export SB_JWT_SECRET="efl-local-jwt-secret-with-at-least-32-characters"
export SB_JWT_EXP=3600
export SB_SECRET_KEY_BASE="efl-local-secret-key-base-0123456789abcdef0123456789abcdef0123456789"
export SB_URL="http://127.0.0.1:8000"

# sb_jwt ROLE [초]: JWT_SECRET으로 HS256 서명한 JWT를 만듭니다. API 키(anon·service_role)도 이렇게 만든 JWT입니다.
sb_jwt() {
  python3 - "$1" "${2:-}" <<'PY'
import base64, hashlib, hmac, json, os, sys, time
role, ttl = sys.argv[1], sys.argv[2]
enc = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
claims = {"role": role, "iss": "supabase-efl-local", "iat": 1764979200}
claims["exp"] = int(time.time()) + int(ttl) if ttl else 4102444800   # 기본 2100-01-01
h = enc(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
p = enc(json.dumps(claims, separators=(",", ":")).encode())
s = enc(hmac.new(os.environ["SB_JWT_SECRET"].encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
print(f"{h}.{p}.{s}")
PY
}
SB_ANON_KEY="$(sb_jwt anon)"; SB_SERVICE_KEY="$(sb_jwt service_role)"
export SB_ANON_KEY SB_SERVICE_KEY

# jwt_claims TOKEN: JWT 가운데(payload)를 풀어 JSON으로 보여 줍니다(서명 검증은 하지 않음)
jwt_claims() { python3 -c 'import base64,json,sys; p=sys.argv[1].split(".")[1]; print(json.dumps(json.loads(base64.urlsafe_b64decode(p+"="*(-len(p)%4))),ensure_ascii=False,sort_keys=True))' "$1"; }

# sbq: DB 컨테이너 안 psql(postgres 역할). 예) sbq -c 'select 1'   /   sbq < 파일.sql
sbq() { "${SB_COMPOSE[@]}" exec -T -e PGOPTIONS="-c client_min_messages=warning" db psql -X -q -U postgres -d postgres -v ON_ERROR_STOP=1 "$@"; }
# sbqa: supabase_admin(슈퍼유저)로 psql
sbqa() { "${SB_COMPOSE[@]}" exec -T -e PGOPTIONS="-c client_min_messages=warning" db psql -X -q -U supabase_admin -d postgres -v ON_ERROR_STOP=1 "$@"; }
# sbapi METHOD 경로 [curl 인자...]: 게이트웨이(:8000)로 요청. 기본 키는 anon, TOKEN 변수가 있으면 Authorization에 사용
sbapi() {
  local m="$1" p="$2"; shift 2
  curl --noproxy '*' -sS -X "$m" "$SB_URL$p" -H "apikey: ${APIKEY:-$SB_ANON_KEY}" \
    -H "Authorization: Bearer ${TOKEN:-${APIKEY:-$SB_ANON_KEY}}" "$@"
}
# sb_signup 이메일 비밀번호 → access_token 출력(자동 확인 켜짐)
sb_signup() { sbapi POST /auth/v1/signup -H 'Content-Type: application/json' -d "{\"email\":\"$1\",\"password\":\"$2\"}" | jq -r .access_token; }
# sb_login 이메일 비밀번호 → access_token 출력
sb_login() { sbapi POST '/auth/v1/token?grant_type=password' -H 'Content-Type: application/json' -d "{\"email\":\"$1\",\"password\":\"$2\"}" | jq -r .access_token; }
# sb_user 이메일 비밀번호 → 가입(이미 있으면 로그인)하고 access_token 출력. 강의를 다시 실행해도 같은 사용자
sb_user() { local t; t=$(sb_signup "$1" "$2"); case "$t" in ey*) echo "$t" ;; *) sb_login "$1" "$2" ;; esac; }
# sb_uid TOKEN → 토큰의 sub(사용자 UUID)
sb_uid() { jwt_claims "$1" | jq -r .sub; }
# sb_ensure_notes: 00 강의의 public.notes(자기 행만 정책)가 없으면 만듦
sb_ensure_notes() {
  sbq >/dev/null <<'SQL'
create table if not exists public.notes (id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(), title text not null);
alter table public.notes enable row level security;
do $$ begin
  if not exists (select 1 from pg_policies where tablename = 'notes' and policyname = 'own notes') then
    create policy "own notes" on public.notes for all to authenticated
      using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
  end if;
end $$;
SQL
}
# sblogs 서비스 [줄 수]: 컨테이너 로그
sblogs() { "${SB_COMPOSE[@]}" logs --no-log-prefix --tail "${2:-20}" "$1"; }
# sbrt: Realtime WebSocket 클라이언트(Node 22 내장 WebSocket). 사용법은 labs/rt.mjs 맨 위
sbrt() { node "$SB_LAB/rt.mjs" "$@"; }

# sb_rt_wait: Postgres Changes용 복제 슬롯(wal2json)이 활성화될 때까지 대기(최대 60초).
#   Realtime은 첫 구독이 들어온 뒤 슬롯을 만들고 폴링을 시작하므로, 그 전에 쓴 변경은 전달되지 않습니다.
sb_rt_wait() {
  local i
  for i in $(seq 1 60); do
    [ "$(sbq -At -c "select count(*) from pg_replication_slots where slot_name = 'supabase_realtime_replication_slot_' and active")" = 1 ] && return 0
    sleep 1
  done
  echo "FAIL: Postgres Changes 슬롯이 60초 안에 활성화되지 않음(sblogs realtime 확인)"
  return 1
}

# lab_up: 7개 컨테이너 기동 → 전부 healthy까지 대기. 두 번 불러도 안전
lab_up() {
  command -v docker >/dev/null || { echo "FAIL: docker 없음"; return 1; }
  "${SB_COMPOSE[@]}" up -d --wait --wait-timeout 240 --quiet-pull >/dev/null 2>&1 \
    || { echo "FAIL: compose up 실패"; "${SB_COMPOSE[@]}" ps -a
         local s; for s in $("${SB_COMPOSE[@]}" ps --format '{{.Service}} {{.Health}}' | awk '$2 != "healthy" {print $1}'); do
           echo "--- $s 로그(마지막 20줄)"; "${SB_COMPOSE[@]}" logs --tail 20 "$s"; done
         return 1; }
  local i
  for i in $(seq 1 60); do   # Auth 마이그레이션·PostgREST 스키마 캐시가 끝날 때까지
    [ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' "$SB_URL/rest/v1/" -H "apikey: $SB_ANON_KEY")" = 200 ] \
      && [ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' "$SB_URL/auth/v1/health" -H "apikey: $SB_ANON_KEY")" = 200 ] && break
    sleep 1
  done
  echo "준비 완료: 게이트웨이 $SB_URL, DB 127.0.0.1:54322 ($(sbq -At -c 'show server_version'))"
}
# lab_down: 컨테이너·볼륨·네트워크 삭제
lab_down() {
  "${SB_COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1
  echo "남은 컨테이너 $(docker ps -aq --filter label=efl.course=supabase | wc -l)개"
}
# lab_check: 가입한 두 사용자가 Data API에서 서로의 행을 못 보는지(Auth → JWT → PostgREST → RLS)
lab_check() {
  "${SB_COMPOSE[@]}" ps --status running -q db >/dev/null 2>&1 && [ -n "$("${SB_COMPOSE[@]}" ps --status running -q gateway)" ] || lab_up >/dev/null || return 1
  local id ta tb na nb
  id=$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')
  sbq >/dev/null <<'SQL' || { echo "FAIL: 점검용 테이블 생성 실패"; return 1; }
create table if not exists public.efl_check (id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(), body text not null);
alter table public.efl_check enable row level security;
grant select, insert on public.efl_check to authenticated;
drop policy if exists own on public.efl_check;
create policy own on public.efl_check for all to authenticated
  using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
notify pgrst, 'reload schema';
SQL
  sleep 1
  ta=$(sb_signup "check-a-$id@example.com" "pw-$id-a") ; tb=$(sb_signup "check-b-$id@example.com" "pw-$id-b")
  [ "${#ta}" -gt 100 ] && [ "${#tb}" -gt 100 ] || { echo "FAIL: Auth 가입에서 토큰을 받지 못함"; return 1; }
  TOKEN=$ta sbapi POST /rest/v1/efl_check -H 'Content-Type: application/json' -d '{"body":"a"}' -o /dev/null
  na=$(TOKEN=$ta sbapi GET '/rest/v1/efl_check?select=body' | jq length)
  nb=$(TOKEN=$tb sbapi GET '/rest/v1/efl_check?select=body' | jq length)
  [ "$na" -ge 1 ] && [ "$nb" = 0 ] || { echo "FAIL: RLS 격리 기대와 다름(A=$na, B=$nb)"; return 1; }
  [ "$(curl --noproxy '*' -s -o /dev/null -w '%{http_code}' "$SB_URL/rest/v1/efl_check")" = 401 ] \
    || { echo "FAIL: apikey 없는 요청이 게이트웨이를 통과함"; return 1; }
  echo "OK: Auth 가입·JWT·게이트웨이 키 확인·PostgREST·RLS 정상"
}
