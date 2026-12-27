# 05. Realtime 딥다이브 — WAL에서 WebSocket까지

[← 04 Data API](04-data-api.md) · [학습 순서](../learning-path.md) · [다음: 06 Storage →](06-storage.md)

[용어 사전](../glossary.md#realtime) · [공식 문서: Realtime](https://supabase.com/docs/guides/realtime) · [Postgres Changes](https://supabase.com/docs/guides/realtime/postgres-changes) · [Realtime Authorization](https://supabase.com/docs/guides/realtime/authorization) · [Protocol](https://supabase.com/docs/guides/realtime/protocol)

메모를 고치면 다른 사용자의 화면도 바로 바뀝니다. 이때 Realtime은 **채널**을 통해 변경 소식을 전합니다. DB 변경, 사용자 메시지, 접속자 목록을 각각 구독해 보고 연결이 끊긴 동안 놓친 변경은 Data API로 다시 읽습니다.

이 강의를 마치면:

- Node.js 클라이언트(`sbrt`)로 채널에 들어가 Postgres 변경·Broadcast·Presence를 받습니다.
- 같은 INSERT를 두 사용자가 구독할 때 RLS가 전달 대상을 거르는 것을 확인합니다.
- 복제 슬롯·발행(publication)·구독 테이블에서 Realtime의 흔적을 찾습니다.
- 비공개 채널을 `realtime.messages` 정책으로 열고, DB에서 메시지를 보냅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 채널(channel) | 무전기 채널 | 같은 주제의 메시지를 주고받으려는 사용자가 구독하는 단위입니다. `realtime:<이름>`으로 구분합니다. |
| Postgres Changes | 장부 변경 알림 | 구독한 테이블에서 행이 추가·수정·삭제되면 해당 변경 내용을 알려 줍니다. |
| Broadcast | 확성기 | 채널에 보낸 임의 JSON 메시지를 같은 채널 구독자에게 전달 |
| Presence | 출석부 | 채널에 누가 있는지 상태를 공유. 들어오고 나갈 때 `presence_diff` |
| WAL | 장부 원본 일지 | Postgres가 데이터 변경 내용을 미리 기록하는 로그입니다. Realtime은 이 기록을 읽어 변경 사실을 알립니다. |
| 논리 복제 슬롯(logical replication slot) | 일지 읽기 책갈피 | 어디까지 읽었는지 기억하는 표시. 읽어 가지 않으면 WAL이 쌓임 |
| 발행(publication) | 알림 대상 목록 | `supabase_realtime`에 넣은 테이블만 변경을 내보냄 |
| 비공개 채널(private channel) | 출입 명부가 있는 방 | join할 때 `realtime.messages`의 RLS 정책으로 권한 확인 |
| 테넌트(tenant) | Realtime 서버의 입주 프로젝트 | Realtime 한 대가 여러 프로젝트를 받음. 이 LAB은 `realtime-dev` 하나 |

## 2. 구조

**그림 5-1. 물리 구조: realtime 컨테이너와 DB의 복제 슬롯**

```mermaid
flowchart TB
    C1["클라이언트 A<br/>WebSocket"]
    C2["클라이언트 B<br/>WebSocket"]
    subgraph NET["Docker 네트워크"]
        GW["gateway (Envoy)<br/>/realtime/v1 → /socket<br/>Host: realtime-dev.…"]
        subgraph RTC["realtime 컨테이너 (Elixir/Phoenix, :4000)"]
            CH["채널 프로세스<br/>(구독자마다)"]
            PC["Postgres Changes 폴러"]
            BR["Broadcast·Presence<br/>(메모리)"]
        end
        subgraph DBC["db 컨테이너"]
            S1[("슬롯 supabase_realtime_replication_slot_<br/>wal2json")]
            S2[("슬롯 …_messages_replication_slot_<br/>pgoutput")]
            SUB[("realtime.subscription<br/>구독 조건·claims")]
            MSG[("realtime.messages<br/>날짜별 파티션")]
            TEN[("_realtime.tenants<br/>테넌트 설정")]
        end
    end
    C1 -->|"WS ?apikey="| GW
    C2 -->|"WS ?apikey="| GW
    GW -->|"WS"| CH
    CH -->|"구독 등록"| SUB
    PC -.->|"변경 읽기(폴링)"| S1
    BR -.->|"DB발 메시지 읽기"| S2
    RTC -->|"설정 조회"| TEN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GW,CH,PC,BR proc
    class S1,S2,SUB,MSG,TEN store
    class C1,C2 ext
```

**그림 5-2. 논리 구조: 채널 하나에 실리는 세 기능**

```mermaid
flowchart LR
    T["테넌트 realtime-dev"] -->|"1:N"| CHN["채널 topic=room"]
    CHN -->|"구독 조건 schema·table·event"| PCH["Postgres Changes"]
    CHN -->|"event 이름 + JSON"| BC["Broadcast"]
    CHN -->|"key별 상태"| PR["Presence"]
    PUB["발행 supabase_realtime<br/>(테이블 목록)"] -->|"변경 원천"| PCH
    POL["RLS 정책<br/>(구독자 claims로 평가)"] -.->|"전달 대상 거름"| PCH
    MPOL["realtime.messages 정책"] -.->|"비공개 채널 join·send 허가"| CHN
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class POL,MPOL ctrl
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 게이트웨이 | WebSocket 업그레이드를 통과시키고 Host를 `realtime-dev.…`로 바꿈(Realtime은 Host 첫 이름을 테넌트 ID로 씀) |
| 채널 프로세스 | 구독자 한 명당 하나. JWT를 검사하고, 만료되면 채널을 닫음 |
| Postgres Changes 폴러 | `wal2json` 슬롯에서 변경을 가져와, 구독자마다 그 사람의 claims로 RLS를 평가한 뒤 보냄 |
| `realtime.subscription` | 누가 어떤 테이블·필터를 구독 중인지(claims 포함) |
| `realtime.messages` | 비공개 채널 권한 정책을 거는 테이블이자, DB에서 보내는 Broadcast(`realtime.send`)의 통로 |

## 3. 동작 흐름

**그림 5-3. 동작 흐름: INSERT 하나가 구독자 두 명에게 가는 길**

```mermaid
sequenceDiagram
    autonumber
    participant A as alice (구독)
    participant B as bob (구독)
    participant RT as Realtime
    participant D as Postgres
    A->>RT: phx_join realtime:room (postgres_changes notes, access_token)
    RT->>D: INSERT realtime.subscription (alice claims)
    B->>RT: phx_join realtime:room (bob 토큰)
    RT->>D: INSERT realtime.subscription (bob claims)
    RT-->>A: system: Subscribed to PostgreSQL
    Note over D: alice가 Data API로 notes에 INSERT, COMMIT
    D->>D: WAL 기록 → wal2json 슬롯
    RT->>D: 슬롯에서 변경 가져오기(폴링)
    RT->>RT: 구독자별 RLS 평가: alice 통과, bob 거름
    RT-->>A: postgres_changes INSERT {record}
    Note over B: 아무것도 받지 않음
```

Broadcast와 Presence는 DB를 거치지 않고 Realtime 메모리 안에서 바로 퍼집니다(공개 채널 기준). 그래서 빠르지만 Realtime 노드가 재시작되면 Presence 상태는 다시 모아야 합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 방법 |
| --- | --- |
| 테이블 변경 받기 | `alter publication supabase_realtime add table t` 후 채널 config `postgres_changes: [{event:"*", schema:"public", table:"t"}]` |
| 이전 값(old record)까지 | `alter table t replica identity full` |
| 일부 행만 | 구독 config에 `filter: "team_id=eq.1"` |
| 메시지 보내기 | 클라이언트: `broadcast` 이벤트, 서버: `POST /realtime/v1/api/broadcast`, DB: `select realtime.send(payload, event, topic, private)` |
| 접속자 목록 | 채널 config `presence: {key}` 후 `track` |
| 비공개 채널 | join config `private: true` + `realtime.messages`에 select(받기)·insert(보내기) 정책 |
| 상태 확인 | `pg_replication_slots`, `pg_publication_tables`, `realtime.subscription` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　커밋 시점과 구독 조건 → 구독자가 받은 변경 이벤트

1. **Skydive에 요청** “이 실습에서 ‘커밋 시점과 구독 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 발행에 넣고 두 사람이 구독’입니다.
3. **결과 확인** 두 구독이 모두 준비됐는지 확인한 뒤 Alice와 Bob의 INSERT 수신 건수를 비교하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** LAB 5-1에서 bob이 alice의 INSERT를 받지 못한 이유는 무엇이고, 그 판단은 어디서 일어나나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의의 클라이언트는 [labs/rt.mjs](../labs/rt.mjs)(Node 22 내장 WebSocket, 외부 패키지 없음)이고 `sbrt`로 부릅니다. 듣는 쪽은 백그라운드로 띄워 파일에 기록하고, 다른 명령을 실행한 뒤 `wait`로 끝나기를 기다립니다.

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
ALICE=$(sb_user alice@example.com alice-pw-1)
BOB=$(sb_user bob@example.com bob-pw-1)
sbq <<'SQL'
drop table if exists public.tasks cascade;
create table public.tasks (id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(), title text not null, done boolean not null default false);
alter table public.tasks enable row level security;
create policy "own tasks" on public.tasks for all to authenticated
  using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
SQL
```

<a id="lab-recheck"></a>

### LAB 5-1. 발행에 넣고 두 사람이 구독

> **재검증 통과 · 2026-12-27**　두 구독과 복제 슬롯이 준비된 뒤 INSERT가 HTTP 201로 성공했습니다. Alice가 ID 1을 받았고 같은 시간에 연결된 Bob은 0건을 받았습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639533)

```bash
sbq -c "alter publication supabase_realtime add table public.tasks"
TOKEN=$ALICE sbrt listen room --table tasks --seconds 60 --max 1 > /tmp/sb-rt-a.log 2>&1 &
PA=$!
TOKEN=$BOB sbrt listen room --table tasks --seconds 60 > /tmp/sb-rt-b.log 2>&1 &
PB=$!
# 슬롯 활성화와 두 채널의 구독 완료를 따로 확인합니다.
both_ready() {
  grep -qx ready /tmp/sb-rt-a.log && grep -qx ready /tmp/sb-rt-b.log
}
if sb_rt_wait; then
  for i in {1..100}; do both_ready && break; sleep 0.2; done
  if both_ready && kill -0 "$PA" "$PB"; then
    TOKEN=$ALICE sbapi POST /rest/v1/tasks -H 'Content-Type: application/json' \
      -d '{"title":"alice 할 일"}' -o /dev/null -w 'INSERT HTTP %{http_code}\n'
    wait "$PA"
    sleep 2
    kill -0 "$PB" && echo "bob connected"
  fi
fi
kill "$PA" "$PB" 2>/dev/null || true
wait "$PA" "$PB" 2>/dev/null || true
echo "--- alice"; cat /tmp/sb-rt-a.log
echo "--- bob"; cat /tmp/sb-rt-b.log
awk '/^change / {n++} END {print "bob changes", n+0}' /tmp/sb-rt-b.log
```

<!-- lab: expect -->
```text
INSERT HTTP 201
bob connected
--- alice
joined room public
system ok Subscribed to PostgreSQL
ready
change INSERT tasks {"id":1,"done":false,"title":"alice 할 일","owner_id":"c22d4b00-0eac-4aa8-a23a-42b3a995d472"}
--- bob
joined room public
system ok Subscribed to PostgreSQL
ready
bob changes 0
```

같은 채널, 같은 테이블 구독인데 bob은 아무것도 받지 않았습니다. Realtime이 변경 하나마다 구독자의 claims로 `tasks`의 SELECT 정책을 평가했기 때문입니다.

`sb_rt_wait`는 `supabase_realtime_replication_slot_` 슬롯이 활성화될 때까지 기다리는 함수입니다([labs/env.sh](../labs/env.sh)). Realtime은 첫 구독이 들어온 뒤에야 슬롯을 만들고 폴링을 시작하므로, 갓 띄운 환경에서는 "Subscribed"를 받은 직후의 변경이 빠질 수 있습니다.

### LAB 5-2. 구독 중에 DB에서 보이는 것

```bash
TOKEN=$ALICE sbrt listen room --table tasks --seconds 5 > /dev/null 2>&1 &
sleep 2.5
sbq -c "select entity::regclass as tbl, claims_role::text as role, claims ->> 'aud' as aud
  from realtime.subscription where claims ->> 'email' = 'alice@example.com' order by created_at desc limit 1"
sbq -c "select slot_name, plugin, active from pg_replication_slots order by slot_name"
sbq -c "select pubname, tablename from pg_publication_tables order by 1, 2"
wait
```

<!-- lab: expect -->
```text
  tbl  |     role      |      aud
-------+---------------+---------------
 tasks | authenticated | authenticated
(1 row)

                  slot_name                   |  plugin  | active
----------------------------------------------+----------+--------
 supabase_realtime_messages_replication_slot_ | pgoutput | t
 supabase_realtime_replication_slot_          | wal2json | t
(2 rows)

                pubname                 | tablename
----------------------------------------+-----------
 supabase_realtime                      | tasks
 supabase_realtime_messages_publication | messages
(2 rows)
```

구독 하나가 `realtime.subscription` 한 행이고, 토큰의 claims가 통째로 저장됩니다(RLS 평가에 씀). 복제 슬롯은 두 개로, `wal2json` 슬롯이 `supabase_realtime` 발행의 테이블 변경(Postgres Changes)을, `pgoutput` 슬롯이 `realtime.messages`(DB에서 보내는 Broadcast)를 읽습니다.

### LAB 5-3. UPDATE의 이전 값과 replica identity

```bash
TOKEN=$ALICE sbrt listen room --table tasks --event UPDATE --seconds 30 --max 2 > /tmp/sb-rt-a.log 2>&1 &
PA=$!
sleep 2.5
TOKEN=$ALICE sbapi PATCH '/rest/v1/tasks?id=eq.1' -H 'Content-Type: application/json' -d '{"done":true}' -o /dev/null
sbq -c "alter table public.tasks replica identity full"
TOKEN=$ALICE sbapi PATCH '/rest/v1/tasks?id=eq.1' -H 'Content-Type: application/json' -d '{"done":false}' -o /dev/null
wait $PA; cat /tmp/sb-rt-a.log
```

<!-- lab: expect -->
```text
joined room public
system ok Subscribed to PostgreSQL
ready
change UPDATE tasks {"id":1,"done":true,"title":"alice 할 일","owner_id":"c22d4b00-0eac-4aa8-a23a-42b3a995d472"} {"old":{"id":1}}
change UPDATE tasks {"id":1,"done":false,"title":"alice 할 일","owner_id":"c22d4b00-0eac-4aa8-a23a-42b3a995d472"} {"old":{"id":1,"done":true,"title":"alice 할 일","owner_id":"c22d4b00-0eac-4aa8-a23a-42b3a995d472"}}
```

기본 replica identity에서는 WAL에 이전 행의 기본 키만 남아 `old`에 `id`뿐입니다. `replica identity full`로 바꾸면 이전 행 전체가 옵니다(대신 WAL이 커짐).

### LAB 5-4. 끊긴 동안의 변경은 오지 않는다

```bash
TOKEN=$ALICE sbapi POST /rest/v1/tasks -H 'Content-Type: application/json' -d '{"title":"아무도 안 들을 때"}' -o /dev/null
sleep 3
TOKEN=$ALICE sbrt listen room --table tasks --seconds 4 > /tmp/sb-rt-a.log 2>&1 &
wait; grep -c '^change' /tmp/sb-rt-a.log
TOKEN=$ALICE sbapi GET '/rest/v1/tasks?select=title&order=id'; echo
```

<!-- lab: expect -->
```text
0
[{"title":"alice 할 일"},
 {"title":"아무도 안 들을 때"}]
```

연결하기 전에 생긴 INSERT는 전달되지 않습니다(0건). 데이터 자체는 DB에 있으므로, 앱은 다시 연결할 때 Data API로 최신 목록을 읽고 그다음부터 변경을 받습니다.

### LAB 5-5. Broadcast와 Presence

```bash
TOKEN=$ALICE sbrt listen lobby --presence alice --seconds 5 > /tmp/sb-rt-a.log 2>&1 &
sleep 1.5
TOKEN=$BOB sbrt listen lobby --presence bob --seconds 2 > /tmp/sb-rt-b.log 2>&1 &
sleep 1
sbrt send lobby chat '{"text":"hi"}'
wait
echo "--- alice"; cat /tmp/sb-rt-a.log
```

<!-- lab: expect match=lines -->
```text
broadcast chat {"text":"hi"}
sent chat
--- alice
joined lobby public
ready
presence_diff {"joins":["alice"],"leaves":[]}
presence_state ["alice"]
presence_diff {"joins":["bob"],"leaves":[]}
broadcast chat {"text":"hi"}
presence_diff {"joins":[],"leaves":["bob"]}
```

alice는 bob이 들어오고(`joins`) 나가는(`leaves`) 것을 보고(`presence_state`와 첫 `presence_diff`의 순서는 실행마다 바뀔 수 있음), 세 번째 클라이언트가 보낸 `chat` 메시지도 받았습니다. 둘 다 DB를 거치지 않았습니다.

### LAB 5-6. 비공개 채널: 정책이 없으면 못 들어간다

```bash
sbq -c "drop policy if exists \"team room read\" on realtime.messages"
TOKEN=$ALICE sbrt listen private-room --private --seconds 3
docker compose -f platforms/supabase/labs/compose.yaml logs --no-log-prefix realtime 2>&1 | grep -o 'Unauthorized: You do not have permissions to read from this Channel topic: private-room' | tail -1
```

<!-- lab: expect -->
```text
not_joined
Unauthorized: You do not have permissions to read from this Channel topic: private-room
```

`realtime.messages`에 정책을 걸어 alice만 들어오게 하고, DB에서 메시지를 보냅니다.

```bash
UA=$(sb_uid "$ALICE")
sbq -c "create policy \"team room read\" on realtime.messages for select to authenticated
  using (realtime.topic() = 'private-room' and (select auth.uid()) = '$UA')"
TOKEN=$ALICE sbrt listen private-room --private --seconds 4 > /tmp/sb-rt-a.log 2>&1 &
TOKEN=$BOB sbrt listen private-room --private --seconds 4 > /tmp/sb-rt-b.log 2>&1 &
sleep 2
sbq -At -c "select realtime.send('{\"text\":\"배포 시작\"}'::jsonb, 'notice', 'private-room', true)" >/dev/null
wait
echo "--- alice"; cat /tmp/sb-rt-a.log
echo "--- bob"; cat /tmp/sb-rt-b.log
```

<!-- lab: expect -->
```text
--- alice
joined private-room private
ready
broadcast notice {"id":"e0668211-22a7-4462-938d-78093f223853","text":"배포 시작"}
--- bob
not_joined
```

`realtime.send()`는 `realtime.messages`에 행을 넣고, Realtime이 `pgoutput` 슬롯으로 읽어 채널에 보냅니다. 트리거에서 부르면 "DB 변경 → 원하는 모양의 메시지"를 만들 수 있습니다.

### LAB 5-7. 발행에 없는 테이블을 구독하면

```bash
sbq -c "drop table if exists public.drafts; create table public.drafts (id int primary key)"
TOKEN=$ALICE sbrt listen room --table drafts --seconds 3
```

<!-- lab: expect -->
```text
joined room public
system error Unable to subscribe to changes with given parameters. Please check Realtime is enabled for the given connect parameters: [event: *, schema: public, table: drafts, filters: [], select: nil]
```

채널 join은 되지만 Postgres Changes 구독은 `system error`로 거절됩니다. 실측에서는 갓 띄운 Realtime이 첫 구독부터 이 오류를 받으면, 그 뒤 정상 구독의 변경 전달이 수십 초 늦게 시작됐습니다. 발행 설정은 구독 코드보다 먼저, 마이그레이션에서 끝내 둡니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 전달은 연결된 구독자에게 한 번, 저장·재전송 없음 | 실시간 알림 설계 | 재연결 시 Data API로 최신 상태를 다시 읽기. 알림은 "다시 읽으라는 신호"로 취급 |
| Postgres Changes는 변경 하나마다 구독자 수만큼 RLS 평가 | 구독자별 권한 확인 | 구독자가 많고 쓰기가 잦으면 병목. 공식 문서도 대규모에는 Broadcast(+DB 트리거의 `realtime.send`) 권장 |
| 발행에 넣은 테이블만 | `supabase_realtime` 발행 | 필요한 테이블만 추가(전체 추가는 WAL 디코딩 부하) |
| UPDATE·DELETE의 이전 값은 기본 키뿐 | 기본 replica identity | `replica identity full`(WAL 증가). RLS가 켜진 테이블의 DELETE는 이전 값 필터링이 불가해 기본 키만 옴 |
| 복제 슬롯이 WAL을 붙잡음 | 슬롯이 읽지 않은 WAL은 지우지 못함 | Realtime 장애가 길면 디스크가 참. `pg_replication_slots`의 지연 감시 |
| JWT 만료 시 채널이 닫힘 | 채널 프로세스가 만료를 검사 | 클라이언트가 갱신한 토큰을 `access_token` 메시지로 다시 보냄(supabase-js가 자동) |
| 비공개 채널 권한은 join 시점에 판단(일정 시간 캐시) | 매 메시지마다 정책 평가는 비쌈 | 권한 철회가 즉시 필요하면 채널을 끊고 다시 join시키는 서버 로직 |
| 호스팅 요금제별 동시 연결·메시지 수 한도 | 서비스 한도 | [Realtime Limits](https://supabase.com/docs/guides/realtime/limits) 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Subscribed`인데 변경이 안 옴 | 테이블이 발행에 없음, RLS가 구독자에게 SELECT를 허용 안 함 | `select * from pg_publication_tables where pubname='supabase_realtime'`, LAB 5-1처럼 사용자 토큰으로 Data API GET |
| 비공개 채널 join 응답이 없음 | `realtime.messages` select 정책 없음 | `sblogs realtime 50`에서 `Unauthorized` |
| WebSocket 연결 즉시 끊김 | `apikey` 쿼리 누락·틀림(게이트웨이 401), 테넌트 ID 불일치 | 게이트웨이 로그, Host 재작성 설정 |
| DB 디스크가 계속 늘어남 | 비활성 복제 슬롯이 WAL 보존 | `select slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) from pg_replication_slots` |
| `old`에 id만 옴 | replica identity 기본값 | `select relreplident from pg_class where relname='t'`(d=기본, f=full) |

## 확인 문제

1. LAB 5-1에서 bob이 alice의 INSERT를 받지 못한 이유는 무엇이고, 그 판단은 어디서 일어나나요?
2. 모바일 앱이 터널에서 30초 끊겼다 돌아왔습니다. 그동안 바뀐 데이터를 어떻게 맞춰야 하나요?
3. Realtime 서버가 하루 동안 멈췄을 때 DB 쪽에서 생길 수 있는 문제는?

<details><summary>답 보기</summary>

1. Realtime이 변경마다 구독자의 claims(`realtime.subscription`에 저장)로 `tasks`의 RLS 정책을 평가했고, bob은 alice 행에 대한 SELECT 정책을 통과하지 못했습니다. 판단은 Realtime 서버가 DB에 그 사용자 역할로 확인하는 단계에서 일어납니다.
2. Realtime은 놓친 변경을 다시 보내지 않으므로, 재연결 때 Data API로 최신 상태를 읽고 그 뒤부터 변경을 반영합니다(LAB 5-4).
3. 복제 슬롯이 읽히지 않아 WAL이 지워지지 않고 쌓여 디스크가 찰 수 있습니다.

</details>

---

[← 04 Data API](04-data-api.md) · [학습 순서](../learning-path.md) · [다음: 06 Storage →](06-storage.md)
