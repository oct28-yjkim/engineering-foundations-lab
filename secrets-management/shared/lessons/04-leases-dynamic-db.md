# 04. Lease·동적 DB 계정 딥다이브 — 빌려 주고, 기한이 되면 회수한다

[← 03 KV v2](03-kv-v2.md) · [코스 홈](../../README.md) · [다음: 05 Transit →](05-transit.md)

[용어 사전](glossary.md) · [OpenBao Database 엔진](https://openbao.org/docs/secrets/databases/) · [Vault Database 엔진](https://developer.hashicorp.com/vault/docs/secrets/databases)

앱이 DB에 접속할 때마다 같은 비밀번호를 쓰는 대신 필요할 때만 쓸 계정을 발급받을 수 있습니다. **리스(lease)**에는 그 계정의 유효 기간이 기록됩니다. PostgreSQL에서 계정이 생기고 기한이 끝나거나 권한을 회수하면 사라지는 과정을 확인합니다.

이 강의를 마치면:

- lease의 `lease_id`·TTL·max_ttl·renew·revoke를 설명합니다.
- PostgreSQL에 동적 계정을 발급받고, 실제 DB에 계정이 생겼다가 사라지는 것을 `pg_roles`로 확인합니다.
- 토큰을 폐기하면 그 토큰이 빌린 DB 계정까지 함께 회수되는 것을 확인합니다.
- 동적 계정과 static role, root 비밀번호 교체의 차이를 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Lease | 대출증 | 동적으로 만든 계정 등의 유효 기간을 관리하는 기록입니다. `lease_id`로 조회하거나 기간을 연장하고 권한을 회수합니다. |
| TTL | 반납 기한 | 지금부터 유효 기간이 끝날 때까지 남은 시간입니다. 기간이 끝나면 서버가 계정을 회수합니다. |
| max_ttl | 최대 대출 기간 | 연장할 수 있는 최대 기간입니다. 처음 발급한 시점부터 계산합니다. |
| Renew | 대출 연장 | `sys/leases/renew`. max_ttl 안에서만 |
| Revoke | 반납 | `sys/leases/revoke`. 서버가 즉시 DB 계정 삭제 |
| Revoke-prefix | 서가 통째로 회수 | 경로 앞부분이 같은 lease 전부 반납. 사고 대응용 |
| Dynamic role | 계정 생성 레시피 | "이 SQL로 계정을 만들고 이 TTL로 빌려줘" |
| Static role | 이미 있는 계정의 비밀번호 관리자 | 계정은 그대로, 비밀번호만 주기적으로 바꿈 |
| Root credential | 관리자 열쇠 | 서버가 DB에 계정을 만들 때 쓰는 계정. `rotate-root`로 서버만 아는 값으로 교체 |

KV(03 강의)는 **사람이 넣은 값을 보관**합니다. Database 엔진은 **요청 시 값을 만들어 내고 기한이 지나면 지웁니다**. 그래서 유출돼도 피해 시간이 TTL로 제한됩니다.

## 2. 구조: 누가 DB 계정을 만들고 지우나

**그림 4-1. 논리 구조: Database 엔진·role·lease**

```mermaid
flowchart LR
    APP["애플리케이션 (토큰 보유)"] -->|"GET database/creds/readonly"| CORE["서버 Core"]
    CORE --> DBE["Database 엔진 (database/)"]
    DBE --> CFG["config/pg — 접속 정보 + root 계정"]
    DBE --> ROLE["roles/readonly — 생성 SQL · TTL"]
    DBE -->|"CREATE ROLE ... VALID UNTIL"| PG[("PostgreSQL")]
    CORE --> EXP["Expiration Manager — lease 목록·타이머"]
    EXP -->|"기한 도달 또는 revoke → DROP ROLE"| DBE
    CORE --> TOK["Token Store — 토큰 ↔ lease 연결"]
```

**그림 4-2. 물리 구조: LAB 컨테이너 배치**

```mermaid
flowchart TB
    APP["앱 · psql<br/>(호스트 셸)"]
    subgraph NET["docker 네트워크 seclab"]
        subgraph CT1["컨테이너 seclab-openbao"]
            SRV["서버 프로세스<br/>Expiration Manager 타이머"]
        end
        subgraph CT2["컨테이너 seclab-pg (postgres)"]
            PG["PostgreSQL :5432"]
            ROLES[("pg_authid<br/>v-token-readonly-… 계정")]
        end
    end
    APP -->|"GET database/creds/readonly"| SRV
    SRV -->|"root 계정으로 CREATE ROLE"| PG
    PG -->|"계정 저장"| ROLES
    APP -->|"받은 계정으로 접속"| PG
    SRV -.->|"TTL 만료 시 DROP ROLE"| PG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SRV,PG proc
    class ROLES store
    class APP ext
```

| 구성 | 하는 일 | 확인 경로 |
| --- | --- | --- |
| Database 엔진 | 플러그인으로 DB에 접속해 계정 생성·삭제 | `database/config/<이름>`, `database/roles/<이름>` |
| `postgresql-database-plugin` | PostgreSQL 전용 플러그인 (서버에 내장) | `config`의 `plugin_name` |
| Expiration Manager | 모든 lease의 만료 시각을 기억하고 때가 되면 revoke 호출 | `sys/leases/lookup` |
| Token Store | 어떤 토큰이 어떤 lease를 빌렸는지 기록 | 토큰을 폐기하면 그 토큰의 lease도 전부 revoke |

lease는 **그것을 빌린 토큰에 매달려 있습니다**. 토큰이 만료·폐기되면 그 토큰으로 받은 DB 계정도 회수됩니다(LAB 4-6).

## 3. 동작 흐름: 발급부터 회수까지

**그림 4-3a. 동작 흐름: 임시 DB 계정과 임대 정보 발급**

```mermaid
sequenceDiagram
    autonumber
    participant A as 애플리케이션
    participant S as 서버 (Database 엔진)
    participant E as Expiration Manager
    participant P as PostgreSQL
    A->>S: GET database/creds/readonly (X-Vault-Token)
    S->>P: CREATE ROLE "v-token-readonly-…" LOGIN PASSWORD … VALID UNTIL …
    P-->>S: 성공
    S->>E: lease 등록 (TTL 1h, max_ttl 2h)
    S-->>A: lease_id, lease_duration=3600, username, password
```

발급받은 계정의 사용 기간을 바꾸거나 끝낼 때는 함께 받은 임대 ID를 씁니다.

**그림 4-3b. 동작 흐름: 사용 기간 갱신과 계정 회수**

```mermaid
sequenceDiagram
    autonumber
    participant A as 애플리케이션
    participant S as 서버 (Database 엔진)
    participant E as Expiration Manager
    participant P as PostgreSQL
    A->>P: 받은 계정으로 접속
    A->>S: PUT sys/leases/renew (increment 90m)
    S-->>A: lease_duration=5400
    Note over E: 기한 도달 또는 PUT sys/leases/revoke
    E->>S: revoke(lease_id)
    S->>P: REVOKE … / DROP ROLE "v-token-readonly-…"
    P-->>S: 계정 삭제
```

## 4. 기능 한눈에

| 기능 | CLI | HTTP API |
| --- | --- | --- |
| 엔진 켜기 | `cli secrets enable database` | `POST sys/mounts/database` |
| DB 연결 등록 | `cli write database/config/pg ...` | `POST database/config/pg` |
| 동적 role 만들기 | `cli write database/roles/readonly ...` | `POST database/roles/readonly` |
| 계정 발급 | `cli read database/creds/readonly` | `GET database/creds/readonly` |
| lease 조회 | `cli lease lookup <lease_id>` | `PUT sys/leases/lookup` |
| lease 목록 | `cli list sys/leases/lookup/database/creds/readonly` | `LIST sys/leases/lookup/<prefix>` |
| 연장 | `cli lease renew -increment=90m <lease_id>` | `PUT sys/leases/renew` |
| 반납 | `cli lease revoke <lease_id>` | `PUT sys/leases/revoke` |
| 일괄 반납 | `cli lease revoke -prefix database/creds/readonly` | `PUT sys/leases/revoke-prefix/<prefix>` |
| static role | `cli write database/static-roles/app-static ...` | `POST database/static-roles/<이름>` |
| root 비밀번호 교체 | `cli write -f database/rotate-root/pg` | `POST database/rotate-root/pg` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　임대 시간과 갱신 시점 → 계정의 유효 기간과 만료 후 접근 결과

1. **Skydive에 요청** “이 실습에서 ‘임대 시간과 갱신 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-0. PostgreSQL 띄우기’입니다.
3. **결과 확인** **계정의 유효 기간과 만료 후 접근 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** role의 default&#95;ttl=1h, max&#95;ttl=2h입니다. 발급 후 30분에 increment=3h로 연장하면 lease는 언제 끝나나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
```

### LAB 4-0. PostgreSQL 띄우기

서버와 같은 docker 네트워크(`$LAB_NET`)에 띄우면 서버가 컨테이너 이름 `seclab-pg`로 접속합니다.

```bash
docker rm -f seclab-pg 2>/dev/null
docker run -d --name seclab-pg --network "$LAB_NET" -e POSTGRES_PASSWORD=rootpw postgres:17.12-alpine
until docker exec seclab-pg pg_isready -U postgres -q; do sleep 1; done; sleep 2

psql_q() { docker exec seclab-pg psql -U postgres -tAc "$1"; }            # 관리자로 조회
pg_login() { docker exec -e PGPASSWORD="$2" seclab-pg \
  psql -h seclab-pg -U "$1" -d postgres -tAc "${3:-select current_user}" 2>&1 | tail -1; }  # 비밀번호로 로그인

psql_q "CREATE ROLE vaultadmin WITH LOGIN SUPERUSER PASSWORD 'adminpw';"
psql_q "CREATE ROLE app_static LOGIN PASSWORD 'initial';"
```

Docker Hub에서 `429 Too Many Requests`가 나면 `docker pull mirror.gcr.io/library/postgres:17.12-alpine && docker tag mirror.gcr.io/library/postgres:17.12-alpine postgres:17.12-alpine`로 받습니다.

`pg_login`은 `-h seclab-pg`로 **네트워크를 거쳐** 접속합니다. 공식 postgres 이미지는 컨테이너 안 `127.0.0.1` 접속을 비밀번호 없이 허용(trust)하므로, 비밀번호 검사를 보려면 이 방식이어야 합니다.

### LAB 4-1. 엔진 연결과 동적 role

```bash
cli secrets enable database
api POST database/config/pg '{
  "plugin_name": "postgresql-database-plugin",
  "connection_url": "postgresql://{{username}}:{{password}}@seclab-pg:5432/postgres?sslmode=disable",
  "username": "vaultadmin", "password": "adminpw",
  "allowed_roles": "readonly,short,app-static"}'
api GET database/config/pg | jq -c '.data|{plugin_name, allowed_roles, verify_connection}'

api POST database/roles/readonly '{
  "db_name": "pg",
  "creation_statements": ["CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '"'"'{{password}}'"'"' VALID UNTIL '"'"'{{expiration}}'"'"'; GRANT pg_read_all_data TO \"{{name}}\";"],
  "default_ttl": "1h", "max_ttl": "2h"}'
```

예상 출력 (OpenBao):

<!-- lab: expect -->
```text
Success! Enabled the database secrets engine at: database/
{"plugin_name":"postgresql-database-plugin","allowed_roles":["readonly","short","app-static"],"verify_connection":null}
```

Vault는 `"verify_connection":true`로 보입니다(아래 8절). 접속 정보가 틀리면 `config` 쓰기 단계에서 바로 오류가 납니다. `creation_statements`의 `{{name}}`·`{{password}}`·`{{expiration}}`은 서버가 채웁니다.

### LAB 4-2. 계정 발급받고 DB에서 확인

```bash
CRED=$(api GET database/creds/readonly)
echo "$CRED" | jq -c '{lease_id, lease_duration, renewable, data}'
U=$(echo "$CRED" | jq -r .data.username); P=$(echo "$CRED" | jq -r .data.password)
L=$(echo "$CRED" | jq -r .lease_id)

psql_q "SELECT rolname, rolvaliduntil FROM pg_roles WHERE rolname LIKE 'v-%';"
pg_login "$U" "$P"
pg_login "$U" "$P" "create table t(x int);"
```

예상 출력 (이름·비밀번호·시각은 매번 다름):

<!-- lab: expect -->
```text
{"lease_id":"database/creds/readonly/jG92ZqzQZdnwoYXyW4SIwWYm","lease_duration":3600,"renewable":true,"data":{"password":"Fax-nsz5BmUODdbaNneN","username":"v-token-readonly-HmiyfI7FNOwtpbX0SKNl-1796545929"}}
v-token-readonly-HmiyfI7FNOwtpbX0SKNl-1796545929|2026-12-06 09:32:14+00
v-token-readonly-HmiyfI7FNOwtpbX0SKNl-1796545929
                     ^
```

마지막 줄은 `ERROR: permission denied for schema public`의 꼬리입니다(`tail -1`). 읽기 전용 role이라 테이블을 만들 수 없습니다. 계정 이름 `v-<인증방식>-<role>-<랜덤>-<시각>`만 봐도 누가 어떤 role로 받았는지 알 수 있고, PostgreSQL 쪽 `VALID UNTIL`에도 만료 시각이 들어갑니다.

### LAB 4-3. lease 조회·연장·max_ttl

```bash
api PUT sys/leases/lookup "{\"lease_id\":\"$L\"}" | jq -c '.data|{ttl, issue_time, expire_time, renewable}'
api PUT sys/leases/renew  "{\"lease_id\":\"$L\",\"increment\":\"90m\"}" | jq -c '{lease_duration, warnings}'
api PUT sys/leases/renew  "{\"lease_id\":\"$L\",\"increment\":\"5h\"}"  | jq -c '{lease_duration, warnings}'
```

예상 출력:

<!-- lab: expect -->
```text
{"ttl":3599,"issue_time":"2026-12-06T08:32:09.705595302Z","expire_time":"2026-12-06T09:32:09.705595509Z","renewable":true}
{"lease_duration":5400,"warnings":null}
{"lease_duration":7199,"warnings":["TTL of \"5h\" exceeded the effective max_ttl of \"1h59m59s\"; TTL value is capped accordingly"]}
```

발급 후 1초가 지나면 `3599`·`7199`, 경고 문구의 `1h59m59s`처럼 1초 적게 보일 수 있습니다(Vault 실측). 5시간을 요청했지만 **max_ttl 2시간으로 잘렸고 경고**가 붙었습니다. 2시간이 지나면 연장할 수 없으므로 애플리케이션은 새 계정을 발급받아야 합니다.

### LAB 4-4. 반납하면 DB 계정이 사라진다

```bash
code PUT sys/leases/revoke "{\"lease_id\":\"$L\"}"
psql_q "SELECT count(*) FROM pg_roles WHERE rolname='$U';"
pg_login "$U" "$P"
```

예상 출력:

<!-- lab: expect -->
```text
204
0
psql: error: connection to server at "seclab-pg" (172.18.0.3), port 5432 failed: FATAL:  password authentication failed for user "v-token-readonly-HmiyfI7FNOwtpbX0SKNl-1796545929"
```

revoke 응답 직후 `pg_roles`에서 계정이 없어졌습니다(IP는 환경마다 다름).

### LAB 4-5. 기한이 지나면 자동 회수

```bash
api POST database/roles/short '{
  "db_name": "pg",
  "creation_statements": ["CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '"'"'{{password}}'"'"' VALID UNTIL '"'"'{{expiration}}'"'"';"],
  "default_ttl": "20s", "max_ttl": "40s"}'
S=$(api GET database/creds/short); SU=$(echo "$S" | jq -r .data.username)
echo "$S" | jq -c '{lease_duration}'
psql_q "SELECT count(*) FROM pg_roles WHERE rolname='$SU';"
sleep 30
psql_q "SELECT count(*) FROM pg_roles WHERE rolname='$SU';"
```

예상 출력:

<!-- lab: expect -->
```text
{"lease_duration":20}
1
0
```

아무도 반납하지 않았지만 20초 뒤 Expiration Manager가 DB 계정을 지웠습니다.

### LAB 4-6. 일괄 반납과 토큰 폐기 연쇄

```bash
for i in 1 2 3; do api GET database/creds/readonly > /dev/null; done
api LIST sys/leases/lookup/database/creds/readonly | jq -c '.data.keys|length'
psql_q "SELECT count(*) FROM pg_roles WHERE rolname LIKE 'v-%';"
code PUT sys/leases/revoke-prefix/database/creds/readonly
psql_q "SELECT count(*) FROM pg_roles WHERE rolname LIKE 'v-%';"

# 다른 토큰으로 빌린 뒤 그 토큰을 폐기
T=$(api POST auth/token/create '{"policies":["root"],"ttl":"10m"}' | jq -r .auth.client_token)
TU=$(API_TOKEN=$T api GET database/creds/readonly | jq -r .data.username)
psql_q "SELECT count(*) FROM pg_roles WHERE rolname='$TU';"
API_TOKEN=$T code POST auth/token/revoke-self
sleep 1; psql_q "SELECT count(*) FROM pg_roles WHERE rolname='$TU';"
```

예상 출력:

<!-- lab: expect -->
```text
3
3
204
0
1
204
0
```

`revoke-prefix`는 유출 사고 때 "이 role로 나간 계정 전부 회수"에 씁니다. 토큰을 폐기하면 그 토큰이 빌린 lease도 **함께 revoke**되어 DB 계정이 사라집니다. (실습 편의상 root 정책 토큰을 만들었습니다. 실제로는 `database/creds/readonly` read만 주는 정책을 씁니다.)

### LAB 4-7. static role과 root 교체

동적 계정을 쓸 수 없는 레거시 앱은 **이미 있는 계정**의 비밀번호만 서버가 관리하게 합니다.

```bash
api POST database/static-roles/app-static '{"db_name":"pg","username":"app_static","rotation_period":"1h"}'
api GET database/static-creds/app-static | jq -c '{lease_id, data: (.data|{username, ttl, rotation_period})}'
P1=$(api GET database/static-creds/app-static | jq -r .data.password)
code POST database/rotate-role/app-static
P2=$(api GET database/static-creds/app-static | jq -r .data.password)
[ "$P1" != "$P2" ] && echo "static password changed"
pg_login app_static "$P2"
```

예상 출력:

<!-- lab: expect -->
```text
{"lease_id":"","data":{"username":"app_static","ttl":3600,"rotation_period":3600}}
204
static password changed
app_static
```

static role에는 **lease가 없습니다**(`lease_id:""`). 계정은 지워지지 않고 `rotation_period`마다 비밀번호만 바뀝니다.

마지막으로 서버가 쓰는 관리자 비밀번호를 서버만 아는 값으로 바꿉니다.

```bash
code POST database/rotate-root/pg
pg_login vaultadmin adminpw                                   # 사람이 알던 비밀번호
api GET database/creds/readonly | jq -r .data.username        # 서버는 계속 발급 가능
```

예상 출력:

<!-- lab: expect -->
```text
204
psql: error: connection to server at "seclab-pg" (172.18.0.3), port 5432 failed: FATAL:  password authentication failed for user "vaultadmin"
v-token-readonly-0YSwd1PuimHkbm1e9KV2-1796545962
```

### 정리

```bash
docker rm -f seclab-pg
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| max_ttl을 넘겨 연장 불가 | 오래 도는 앱이 max_ttl 시점에 접속 끊김 | 만료 전에 새 계정 발급 후 커넥션 풀 교체. Agent(07 강의)가 자동 갱신·재발급 |
| 계정이 요청마다 새로 생김 | 인스턴스·재시작이 많으면 DB에 role이 대량 생성 | TTL을 짧게, 앱이 계정을 재사용하도록 lease 유지 |
| revoke는 서버가 DB에 접속해야 성공 | DB가 내려가 있으면 revoke 실패, 서버가 재시도하며 lease가 남음 | DB 장애 후 `sys/leases/lookup`으로 남은 lease 확인 |
| 이미 열린 세션은 role 삭제만으로 안 끊길 수 있음 | DROP ROLE은 연결 중인 세션이 있으면 실패하거나 세션이 남음 | `revocation_statements`에 `pg_terminate_backend` 추가 |
| `rotate-root` 후 사람은 관리자 비밀번호를 모름 | DB 관리 작업에 이 계정을 쓸 수 없음 | 사람용 관리자 계정은 별도로 유지 |
| 토큰 폐기 = 빌린 계정 전부 회수 | 앱 토큰을 실수로 폐기하면 그 앱의 DB 접속이 동시에 끊김 | 앱마다 토큰 분리, 폐기 전에 연결된 lease 확인 |
| static role 비밀번호는 바뀌는 순간 앱도 바꿔야 함 | 교체 직후 옛 비밀번호를 가진 앱이 실패 | 앱이 매번 `static-creds`를 읽거나 Agent 템플릿 사용 |
| dev 서버 재시작 시 lease 기록 소멸 | 서버가 만든 DB 계정이 고아로 남음 | 운영은 Raft 등 영속 저장소 사용(08 강의) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `config` 쓰기 실패 | `connection_url`의 호스트 이름(같은 docker 네트워크인지), `username`·`password`, `sslmode` |
| `creds` 요청이 `role not allowed` 류 오류 | `config`의 `allowed_roles`에 role 이름이 있는지 |
| `creds` 요청이 SQL 오류 | `creation_statements`의 따옴표, 권한(관리자 계정이 CREATE ROLE 가능한지) |
| renew가 원하는 만큼 안 늘어남 | 응답의 `warnings`. role `max_ttl`, 마운트 `max_lease_ttl`, 시스템 최대값 중 가장 작은 값이 적용 |
| revoke했는데 DB에 계정이 남음 | 서버 로그의 revoke 오류, 열린 세션(`pg_stat_activity`), `revocation_statements` |
| 앱이 갑자기 인증 실패 | lease 만료(`sys/leases/lookup`), 앱 토큰 만료·폐기, static role 교체 시점 |

## 8. Vault와 OpenBao 차이

같은 LAB을 두 제품에서 실행했고 **발급·연장·반납·자동 회수·연쇄 회수·static role·rotate-root 결과가 같았습니다**.

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| `config` 조회의 `verify_connection` | `null`로 표시 (실측) | `true`로 표시 (실측). 둘 다 쓰기 때 접속 검증은 기본 수행 |
| PostgreSQL 플러그인 | 내장 `postgresql-database-plugin` | 같음 |
| LDAP secrets engine | 2.7에서 본체에서 빠져 외부 플러그인(openbao-plugins)으로 이동 | 본체에 포함 |
| 스냅샷에서 static role 하나만 복구 | 해당 기능 없음 | 1.20.4부터, **Enterprise 전용** |

## 확인 문제

1. role의 `default_ttl=1h`, `max_ttl=2h`입니다. 발급 후 30분에 `increment=3h`로 연장하면 lease는 언제 끝나나요?
2. 앱 서버 한 대가 해킹돼 그 앱이 받은 DB 계정이 유출됐습니다. 가장 빨리 막는 방법 두 가지는?
3. static role과 동적 role 중, DB 계정 수가 늘지 않는 쪽은? 대신 무엇을 감수하나요?
4. `rotate-root`를 실행한 뒤 사람이 `vaultadmin`으로 로그인하지 못합니다. 고장인가요?

<details><summary>답 보기</summary>

1. 발급 시점부터 2시간 뒤입니다. max_ttl은 발급 시점 기준이라 연장 요청이 3시간이어도 남은 1시간 30분으로 잘리고 warning이 붙습니다.
2. 그 앱의 토큰을 폐기(토큰이 빌린 lease 전부 회수)하거나, `sys/leases/revoke-prefix/database/creds/<role>`로 해당 role 계정을 전부 회수합니다.
3. static role입니다. 계정은 그대로 두고 비밀번호만 바꾸므로, 교체 시점에 옛 비밀번호를 쓰는 앱이 실패할 수 있고 계정이 유출되면 다음 교체 전까지 유효합니다.
4. 정상입니다. rotate-root는 서버만 아는 비밀번호로 바꾸는 기능입니다. 사람용 관리자 계정은 따로 둡니다.

</details>

## 더 보기

- [OpenBao PostgreSQL database 엔진](https://openbao.org/docs/secrets/databases/postgresql/)
- [Vault PostgreSQL database 엔진](https://developer.hashicorp.com/vault/docs/secrets/databases/postgresql)
- [Vault lease·renew·revoke 개념](https://developer.hashicorp.com/vault/docs/concepts/lease)
- [OpenBao `sys/leases` API](https://openbao.org/api-docs/system/leases/)
