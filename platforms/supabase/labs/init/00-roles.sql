-- supabase/postgres 이미지 초기화 직후 한 번 실행됩니다(docker-entrypoint-initdb.d).
-- 공식 self-hosted 구성(github.com/supabase/supabase docker/volumes/db/roles.sql·jwt.sql·realtime.sql)과 같은 일:
-- 서비스 계정 비밀번호 설정, JWT 만료 기본값, Realtime 내부 스키마.
\set pgpass `echo "$POSTGRES_PASSWORD"`
ALTER USER authenticator WITH PASSWORD :'pgpass';
ALTER USER supabase_auth_admin WITH PASSWORD :'pgpass';
ALTER USER supabase_storage_admin WITH PASSWORD :'pgpass';
\set jwt_exp `echo "$JWT_EXP"`
ALTER DATABASE postgres SET "app.settings.jwt_exp" TO :'jwt_exp';
CREATE SCHEMA IF NOT EXISTS _realtime;
ALTER SCHEMA _realtime OWNER TO supabase_admin;
