# 01. Keystone 딥다이브 — 누가, 어디서, 무엇을 할 수 있나

[← 00 개요](00-overview-first-vm.md) · [학습 순서](../learning-path.md) · [다음: 02 Glance →](02-glance.md)

[용어 사전](../glossary.md#keystone-인증) · [공식 문서](https://docs.openstack.org/keystone/2026.1/admin/index.html)

OpenStack에 로그인한 뒤 가상 머신 목록을 조회하려면 누구의 권한으로 어느 주소에 요청을 보낼지 알아야 합니다. **Keystone**은 사용자를 확인해 토큰을 발급하고, 각 서비스의 API 주소를 카탈로그로 알려 줍니다.

이 강의를 마치면:

- 프로젝트·사용자·역할의 관계를 그림으로 설명합니다.
- 토큰이 발급되고 각 서비스에서 검증되는 흐름을 따라갑니다.
- 권한이 다른 사용자 두 명을 만들어 허용·거절을 직접 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Domain | 회사 | 사용자와 프로젝트의 이름을 구분하는 범위입니다. 기본 도메인은 `Default`입니다. |
| Project | 팀 | 가상 머신, 네트워크, 볼륨 등의 자원이 속하는 단위입니다. |
| User | 직원 | OpenStack에 로그인하는 사람이나 프로그램의 계정입니다. |
| Role | 직급 | `reader` < `member` < `admin`. 위 등급은 아래 등급 권한을 포함 |
| Role assignment | 인사 발령 | "alice는 lab-a 팀에서 member" 같은 기록 |
| Token | 출입증 | 로그인하면 받는 문자열. 기본 1시간 유효 |
| Scope | 출입증의 출입 가능 구역 | 토큰이 어느 프로젝트용인지 |
| Catalog | 건물 안내판 | 서비스별 API 주소 목록 |

핵심은 **사용자에게 권한을 직접 주지 않는다**는 점입니다. 권한은 항상 "사용자 × 프로젝트 × 역할" 세 가지 조합으로 주어집니다.

**그림 1-1. 논리 구조: 사용자 × 프로젝트 × 역할 배정**

```mermaid
flowchart LR
    subgraph D["Domain: Default"]
        A["User: alice"]
        B["User: bob"]
        PA["Project: lab-a"]
        PB["Project: lab-b"]
    end
    A -- "member" --> PA
    B -- "reader" --> PA
    A -- "reader" --> PB
```

위 그림이면 alice는 lab-a에서 자원을 만들 수 있고 lab-b는 보기만 합니다. bob은 lab-a를 보기만 하고 lab-b에는 아예 들어갈 수 없습니다.

## 2. 구조: Keystone 안에는 무엇이 있나

| 구성 | 하는 일 | DevStack에서 |
| --- | --- | --- |
| Keystone API (WSGI 앱) | 인증·토큰·사용자/프로젝트 관리 API | `devstack@keystone` (uwsgi) |
| Identity backend | 사용자·그룹 저장. 기본은 SQL, 회사 LDAP 연동 가능 | MySQL `keystone` DB |
| Assignment·Resource | 프로젝트·도메인·역할 배정 저장 | MySQL `keystone` DB |
| Token provider | 토큰 발급·검증. 기본은 Fernet(암호화된 짧은 토큰, DB에 저장하지 않음) | 키 파일 `/etc/keystone/fernet-keys/` |
| Catalog | 서비스·엔드포인트 목록 | MySQL `keystone` DB |
| memcached | 검증 결과 캐시 | `memcached` |

**그림 1-2. 물리 구조: DevStack 안 Keystone 프로세스와 저장 위치**

```mermaid
flowchart TB
    CLI["openstack CLI"]
    subgraph HOST["DevStack VM"]
        subgraph KSU["devstack@keystone (uwsgi)"]
            KAPI["Keystone API<br/>/identity"]
        end
        KDB[("MySQL keystone DB<br/>user · project · role · catalog")]
        FKEY[("/etc/keystone/fernet-keys/<br/>토큰 암호화 키")]
        MC[("memcached<br/>검증 결과 캐시")]
        subgraph NOVAU["devstack@n-api"]
            MW["keystonemiddleware"]
            POL["policy 규칙"]
        end
    end
    CLI -->|"1 토큰 요청"| KAPI
    KAPI -->|"사용자·배정 조회"| KDB
    KAPI -->|"토큰 암호화"| FKEY
    CLI -->|"2 X-Auth-Token"| MW
    MW -->|"3 토큰 검증"| KAPI
    MW -->|"캐시 확인"| MC
    MW -->|"역할 전달"| POL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class KAPI,MW proc
    class KDB,FKEY,MC store
    class POL ctrl
    class CLI ext
```

설정 파일은 `/etc/keystone/keystone.conf`, 로그는 `sudo journalctl -u devstack@keystone`입니다.

각 서비스(Nova, Neutron 등)에는 **keystonemiddleware**가 붙어 있어서, 요청이 들어오면 토큰을 Keystone에 물어 검증하고 "이 사람은 lab-a의 member"라는 정보를 서비스에 넘깁니다. 그다음 서비스는 자기 **policy**(어떤 API를 어떤 역할이 쓸 수 있는지 규칙표)로 허용 여부를 결정합니다. 즉 **인증은 Keystone, 인가(허용 판단)는 각 서비스**가 합니다.

## 3. 동작 흐름: 토큰 발급부터 API 허용까지

**그림 1-3. 동작 흐름: 토큰 발급부터 API 허용까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant K as Keystone
    participant N as Nova API
    participant M as keystonemiddleware (Nova 안)
    U->>K: POST /v3/auth/tokens (이름, 비밀번호, 프로젝트)
    K->>K: 비밀번호 확인 · 프로젝트 역할 조회
    K-->>U: X-Subject-Token 헤더(토큰) + 본문(역할, 카탈로그)
    U->>N: GET /servers  (X-Auth-Token: 토큰)
    N->>M: 요청 전달
    M->>K: 이 토큰 유효한가? (결과는 캐시)
    K-->>M: 유효, user=alice, project=lab-a, roles=[member, reader]
    M-->>N: 인증 정보 첨부
    N->>N: policy 확인 (member는 server list 가능?)
    N-->>U: 200 OK 또는 403 Forbidden
```

응답 코드로 어느 단계에서 막혔는지 구분할 수 있습니다.

| 코드 | 뜻 | 어디서 |
| --- | --- | --- |
| 401 Unauthorized | 신분 확인 실패. 비밀번호가 틀렸거나 토큰이 만료·폐기됨 | Keystone 또는 middleware (2, 7단계) |
| 403 Forbidden | 신분은 맞지만 권한 부족 | 서비스의 policy (9단계) |
| 404 Not Found | 그 프로젝트에서 보이지 않는 자원 (다른 프로젝트 자원 포함) | 서비스 |

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 토큰 발급·폐기 | `openstack token issue`, `openstack token revoke <token>` |
| 프로젝트·사용자 관리 | `openstack project create`, `openstack user create` |
| 역할 배정 | `openstack role add --project lab-a --user alice member` |
| 배정 확인 | `openstack role assignment list --names --project lab-a` |
| 카탈로그·엔드포인트 | `openstack catalog list`, `openstack endpoint list` |
| 프로그램용 열쇠 | `openstack application credential create` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　인증 주체와 프로젝트 → 토큰의 유효 범위와 서비스 목록

1. **Skydive에 요청** “이 실습에서 ‘인증 주체와 프로젝트’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 1-1. 토큰을 손으로 받아 보기’입니다.
3. **결과 확인** **토큰의 유효 범위와 서비스 목록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** Keystone을 5분간 멈추면 이미 떠 있는 VM의 웹 서비스는 어떻게 되나요? 새로 VM을 만들려는 사용자는요?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

DevStack VM에서 `stack` 사용자로 진행합니다.

### LAB 1-1. 토큰을 손으로 받아 보기

CLI가 숨기는 요청을 `curl`로 직접 보내 봅니다.

```bash
source ~/devstack/openrc admin admin
cat > /tmp/auth.json <<EOF
{"auth": {
  "identity": {"methods": ["password"],
    "password": {"user": {"name": "admin", "domain": {"id": "default"}, "password": "$OS_PASSWORD"}}},
  "scope": {"project": {"name": "admin", "domain": {"id": "default"}}}}}
EOF
curl -si -X POST "$OS_AUTH_URL/v3/auth/tokens" \
  -H 'Content-Type: application/json' -d @/tmp/auth.json | head -20
```

예상: `HTTP/1.1 201 Created`와 `X-Subject-Token: gAAAAA...` 헤더. 본문 JSON의 `token.roles`와 `token.catalog`를 확인합니다.

```bash
TOKEN=$(curl -si -X POST "$OS_AUTH_URL/v3/auth/tokens" -H 'Content-Type: application/json' \
  -d @/tmp/auth.json | awk '/X-Subject-Token/ {print $2}' | tr -d '\r')
NOVA=$(openstack endpoint list --service compute --interface public -f value -c URL)
curl -s -H "X-Auth-Token: $TOKEN" "$NOVA/servers" | python3 -m json.tool | head
```

같은 토큰으로 Nova API를 직접 불렀습니다. CLI도 내부에서 똑같은 일을 합니다.

### LAB 1-2. 권한이 다른 사용자 만들기

```bash
source ~/devstack/openrc admin admin
openstack project create lab-a
openstack project create lab-b
openstack user create --password alicepw alice
openstack user create --password bobpw bob
openstack role add --project lab-a --user alice member
openstack role add --project lab-b --user alice reader
openstack role add --project lab-a --user bob   reader
openstack role assignment list --names --project lab-a
```

사용자를 바꿔 가며 같은 명령을 실행해 결과를 표로 채웁니다.

```bash
as_user() {  # 사용법: as_user <user> <password> <project> <openstack 명령...>
  local u=$1 p=$2 pr=$3; shift 3
  openstack --os-username "$u" --os-password "$p" --os-project-name "$pr" "$@"
}
as_user alice alicepw lab-a network create alice-net     # 성공 예상
as_user bob   bobpw   lab-a network list                 # 성공 (보기)
as_user bob   bobpw   lab-a network create bob-net       # 403 예상
as_user bob   bobpw   lab-b network list                 # 401 예상 (lab-b 역할 없음)
as_user alice alicepw lab-b network create x             # 403 예상 (reader)
```

| 사용자 · 프로젝트 | 보기 | 만들기 | 예상 응답 |
| --- | --- | --- | --- |
| alice · lab-a | 가능 | 가능 | 200 / 201 |
| alice · lab-b | 가능 | 불가 | 403 |
| bob · lab-a | 가능 | 불가 | 403 |
| bob · lab-b | 불가 | 불가 | 401 (토큰 자체를 못 받음) |

bob·lab-b가 403이 아니라 401인 이유: bob은 lab-b에 아무 역할이 없어서 **lab-b용 토큰을 발급받는 단계에서** 거절됩니다.

### LAB 1-3. 토큰 폐기와 캐시

```bash
source ~/devstack/openrc admin admin
T=$(openstack token issue -f value -c id)
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Auth-Token: $T" "$NOVA/servers"   # 200
openstack token revoke "$T"
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Auth-Token: $T" "$NOVA/servers"   # 401 (캐시 때문에 잠시 200일 수 있음)
```

폐기 직후에도 200이 나온다면, Nova 쪽 middleware가 검증 결과를 캐시하고 있기 때문입니다. 몇 분 뒤 다시 시도해 401로 바뀌는지 봅니다. 이것이 아래 제약사항의 "권한 변경 반영 지연"입니다.

### LAB 1-4. 프로그램용 열쇠 (application credential)

스크립트에 사람 비밀번호를 넣지 않기 위한 기능입니다. 역할을 줄여서 발급할 수 있습니다.

```bash
AC=$(as_user alice alicepw lab-a application credential create --role reader \
     -f value -c id -c secret ci-reader)
AC_ID=$(echo "$AC" | sed -n 1p); AC_SECRET=$(echo "$AC" | sed -n 2p)

env -u OS_USERNAME -u OS_PASSWORD -u OS_PROJECT_NAME -u OS_TENANT_NAME \
    -u OS_USER_DOMAIN_ID -u OS_PROJECT_DOMAIN_ID \
  OS_AUTH_TYPE=v3applicationcredential \
  OS_APPLICATION_CREDENTIAL_ID="$AC_ID" OS_APPLICATION_CREDENTIAL_SECRET="$AC_SECRET" \
  openstack network list        # 성공 (reader)
```

같은 방식으로 `network create`를 시도하면 403이 납니다. alice 본인은 member지만, 이 열쇠는 reader로만 발급했기 때문입니다.

### LAB 1-5. 로그에서 확인

```bash
sudo journalctl -u devstack@keystone --since "15 min ago" --no-pager | grep -E "POST /identity/v3/auth/tokens" | tail -5
sudo journalctl -u devstack@q-svc --since "15 min ago" --no-pager | grep -i "403\|forbidden" | tail -5
```

401은 Keystone 로그에, 403은 해당 서비스(여기서는 Neutron `q-svc`) 로그에 남는 것을 확인합니다.

### 정리

```bash
source ~/devstack/openrc admin admin
openstack network delete alice-net 2>/dev/null
openstack user delete alice bob
openstack project delete lab-a lab-b
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| Keystone이 멈추면 새 API 요청이 전부 실패 | 토큰 발급·검증이 안 되므로 VM 생성·조회가 모두 막힘. **이미 실행 중인 VM과 네트워크는 영향 없음** | 운영에서는 Keystone을 여러 대로 띄우고 로드 밸런서 뒤에 둠 |
| 토큰 기본 유효시간 1시간 | 오래 걸리는 스크립트가 중간에 401 | CLI·SDK는 자동 재발급. 직접 토큰을 다루는 코드는 만료 처리 필요 |
| 권한 변경이 바로 반영되지 않을 수 있음 | 역할을 빼도 캐시된 검증 결과로 몇 분간 허용 | 급할 때는 해당 사용자의 토큰 폐기 |
| `admin` 역할은 사실상 클라우드 전체 권한 | 기본 정책에서 많은 서비스가 어느 프로젝트의 admin이든 전체 관리자로 취급 | admin은 운영자에게만. 팀 관리자에게는 member 이상 주지 않기 |
| Fernet 키는 모든 Keystone 노드가 같아야 함 | 노드마다 키가 다르면 한 노드에서 받은 토큰이 다른 노드에서 401 | 키 교체(rotate) 후 모든 노드에 동기화 |
| LDAP 연동은 보통 읽기 전용 | OpenStack에서 사용자 생성·비밀번호 변경 불가 | 사용자 관리는 LDAP 쪽에서 |
| 권한 규칙(policy)은 서비스마다 따로 | Keystone에서 역할을 줘도 서비스 policy가 다르면 결과가 다름 | 서비스별 `policy.yaml` 재정의 여부 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 모든 명령이 401 | `openstack token issue`가 되는가. 비밀번호·도메인·프로젝트 이름 환경 변수(`env \| grep OS_`) |
| 특정 명령만 403 | 그 프로젝트에서의 역할(`role assignment list --names --user <u>`), 서비스 policy |
| 자원이 안 보임 (404·빈 목록) | 다른 프로젝트로 로그인하지 않았는지 (`openstack token issue -c project_id`) |
| `Could not find endpoint` 류 오류 | 카탈로그(`openstack catalog list`)에 해당 서비스·인터페이스·region이 있는가 |

## 8. 소스로 더 보기 (선택)

- 토큰 검증 middleware: [keystonemiddleware `auth_token`](https://docs.openstack.org/keystonemiddleware/latest/middlewarearchitecture.html)
- 기본 역할 설계: [Keystone 기본 역할(reader/member/admin)](https://docs.openstack.org/keystone/2026.1/admin/service-api-protection.html)

## 확인 문제

1. alice에게 lab-a의 admin 역할을 주면 lab-b의 VM도 지울 수 있을까요? 위 제약사항으로 답해 보세요.
2. Keystone을 5분간 멈추면 이미 떠 있는 VM의 웹 서비스는 어떻게 되나요? 새로 VM을 만들려는 사용자는요?
3. 같은 명령인데 401과 403이 나는 경우를 각각 하나씩 만들어 보세요.

<details><summary>답 보기</summary>

1. 기본 정책에서는 가능할 수 있습니다. 많은 서비스가 admin 역할을 프로젝트와 무관한 관리자 권한으로 보기 때문입니다. 그래서 admin은 운영자에게만 줍니다.
2. 실행 중인 VM은 그대로 동작합니다(데이터 경로는 Keystone을 거치지 않음). 새 VM 생성은 토큰을 받을 수 없어 401 또는 연결 오류로 실패합니다.
3. 401: 틀린 비밀번호, 역할이 없는 프로젝트로 로그인, 폐기된 토큰. 403: reader로 `network create`.

</details>

---

[← 00 개요](00-overview-first-vm.md) · [학습 순서](../learning-path.md) · [다음: 02 Glance →](02-glance.md)
