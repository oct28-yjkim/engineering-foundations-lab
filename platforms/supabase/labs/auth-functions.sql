-- Supabase Auth(GoTrue)가 전체 스택에서 설치하는 auth.uid()/role()/email()/jwt() 정의.
-- supabase/postgres 이미지만 띄우면 옛 정의(request.jwt.claim.sub만 읽음)가 남아 있어
-- request.jwt.claims(JSON)로 사용자를 흉내 내는 RLS 실습이 0행이 됩니다. lab_up이 이 파일을 적용합니다.
-- 출처: github.com/supabase/auth migrations 20220224000811_update_auth_functions.up.sql,
--       20220531120530_add_auth_jwt_function.up.sql (커밋 0c8e2523a25d295cc56ad8dda3175bb0d131fcae)
-- 전체 스택에서 GoTrue가 쓰는 역할(auth 스키마 소유자)로 실행합니다.
set role supabase_auth_admin;
create or replace function auth.uid() returns uuid language sql stable as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')
  )::uuid
$$;
create or replace function auth.role() returns text language sql stable as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.role', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role')
  )::text
$$;
create or replace function auth.email() returns text language sql stable as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.email', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'email')
  )::text
$$;
create or replace function auth.jwt() returns jsonb language sql stable as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim', true), ''),
    nullif(current_setting('request.jwt.claims', true), '')
  )::jsonb
$$;
