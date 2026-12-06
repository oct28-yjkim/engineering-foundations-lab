# Qdrant 3노드 복제와 가용성 LAB

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[기본 LAB](README.md) · [환경](../environment.md) · [운영](../operations.md)

목표는 **node 수, shard 수, replica 수, metadata consensus, point read/write consistency를 구분**하는 것입니다. 준비된 3노드 Compose와 아래 REST 절차는 2026-12-06 Qdrant 1.19.1에서 공통 러너로 실제 실행했습니다(`python3 scripts/lab_run.py search/qdrant cluster`). 네트워크 partition·AZ 손실·운영 HA 인증 실습은 아닙니다.

## 준비와 정상 상태

저장소 루트에서 실행합니다. 단일 노드 Compose와 합치지 않습니다. 총 container 한도 3GiB·3CPU 외에 OS/Docker 여유 자원을 확보하고 host port 16343–16345가 비어 있는지 확인합니다. 사용자 앱/실제 데이터를 연결하지 않습니다.

`cluster_up`은 qdrant1을 먼저 띄워 `/readyz`를 기다린 뒤 qdrant2·qdrant3을 붙이고, `/cluster`의 peer가 3개가 될 때까지 최대 60초 기다립니다. `depends_on`은 컨테이너 시작 순서일 뿐 API/consensus 준비 완료를 뜻하지 않기 때문입니다.

```bash
source search/qdrant/labs/env.sh
$QDCC config --services
cluster_up
$QDCC ps --format '{{.Service}} {{.State}}'
```

<!-- lab: expect -->
```text
qdrant1
qdrant2
qdrant3
...
qdrant1 running
qdrant2 running
qdrant3 running
```

세 endpoint의 `/readyz`와 `/cluster`를 읽습니다. 3개 peer, 같은 leader, 정상 consensus를 얻기 전 collection을 만들지 않습니다. peer ID는 uint64이므로 JavaScript 부동소수점으로 왕복 변환하지 않습니다.

```bash
QC_PORTS="16343 16344 16345"
for port in $QC_PORTS; do
  printf '%s readyz=%s ' "$port" "$(curl -sS --noproxy '*' -m 10 "http://127.0.0.1:$port/readyz")"
  curl -sS --noproxy '*' -m 10 "http://127.0.0.1:$port/cluster" \
    | jq -c '.result | {peers: (.peers | length), has_leader: (.raft_info.leader != null), status}'
done
QC_NAME=efl_qdrant_cluster_$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')

# qc METHOD PATH [JSON본문] [포트] : LAB endpoint 3개만 허용
qc() {
  local method=$1 path=$2 body=${3-} port=${4:-16343}
  case " $QC_PORTS " in *" $port "*) ;; *) echo 'LAB endpoint만 허용' >&2; return 2 ;; esac
  if [ -n "$body" ]; then
    curl -sS --noproxy '*' -m 15 -X "$method" "http://127.0.0.1:$port$path" -H 'Content-Type: application/json' -d "$body"
  else
    curl -sS --noproxy '*' -m 15 -X "$method" "http://127.0.0.1:$port$path"
  fi
  echo
}

# qc_states : 각 peer가 보는 shard copy 상태를 Active=n Dead=n 식으로 요약
qc_states() {
  local port out
  for port in $QC_PORTS; do
    out=$(qc GET "/collections/$QC_NAME/cluster" '' "$port" 2>/dev/null \
      | jq -r '[.result.local_shards[].state, .result.remote_shards[].state] | group_by(.) | map("\(.[0])=\(length)") | join(" ")' 2>/dev/null)
    echo "$port ${out:-응답 없음}"
  done
}

# qc_wait_active [초] : 세 peer 모두 /readyz 정상이고 9개 copy가 모두 Active가 될 때까지 대기
qc_wait_active() {
  local limit=${1:-60} i port ok
  for ((i = 0; i < limit; i++)); do
    ok=1
    for port in $QC_PORTS; do
      curl -fsS --noproxy '*' -m 2 "http://127.0.0.1:$port/readyz" > /dev/null 2>&1 || ok=0
      [ "$(qc GET "/collections/$QC_NAME/cluster" '' "$port" 2>/dev/null \
        | jq '[.result.local_shards[].state, .result.remote_shards[].state] | map(select(. == "Active")) | length')" = 9 ] || ok=0
    done
    [ $ok = 1 ] && { echo "9개 copy Active (${i}초)"; return 0; }
    sleep 1
  done
  echo "FAIL: ${limit}초 안에 Active로 돌아오지 않음"; qc_states; return 1
}

qc GET /collections | jq -e --arg n "$QC_NAME" '[.result.collections[].name] | index($n) | not' >/dev/null \
  || echo '기존 이름 사용 금지: 새 이름으로 다시 시작합니다.'
qc PUT "/collections/$QC_NAME" \
  '{"vectors":{"size":2,"distance":"Dot"},"shard_number":3,"replication_factor":3,"write_consistency_factor":3}'
qc GET "/collections/$QC_NAME" | jq -c '.result.config.params | {shard_number, replication_factor, write_consistency_factor}'
qc_wait_active 60 > /dev/null
qc_states
```

<!-- lab: expect -->
```text
16343 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
16344 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
16345 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
{"result":true,"status":"ok"
{"shard_number":3,"replication_factor":3,"write_consistency_factor":3}
16343 Active=9
16344 Active=9
16345 Active=9
```

정상 기대는 shard 3개 각각의 replica 3개, 총 9개 shard copy입니다. 각 peer는 자기 local copy 3개와 다른 peer의 remote copy 6개를 봅니다. 60초 안에 모든 copy가 `Active`가 되지 않으면 logs/배치를 조사하고 장애를 넣지 않습니다. shard/peer ID는 실제 응답에서 읽고 번호를 추측하지 않습니다.

```bash
QC_POINTS=$(jq -nc '{points: [range(1; 7) | {id: ., vector: [., 1], payload: {tenant: "synthetic", seq: .}}]}')
qc PUT "/collections/$QC_NAME/points?wait=true&ordering=weak" "$QC_POINTS" | jq -r .result.status
qc POST "/collections/$QC_NAME/points/count" '{"exact":true}' | jq -c .result
qc POST "/collections/$QC_NAME/points/query?consistency=all" \
  '{"query":[1,0],"limit":6,"params":{"exact":true},"with_payload":true}' | jq -c '[.result.points[] | {id, score}]'
```

<!-- lab: expect -->
```text
completed
{"count":6}
[{"id":6,"score":6.0},{"id":5,"score":5.0},{"id":4,"score":4.0},{"id":3,"score":3.0},{"id":2,"score":2.0},{"id":1,"score":1.0}]
```

count=6, query ID 순서=6,5,4,3,2,1, Dot score=6,5,4,3,2,1입니다. 다른 포트에서도 같은 요청으로 ID/score를 검산합니다. latency는 client wall time과 server `time`을 나누어 기록합니다. 6-point 전수 조회는 처리량 benchmark가 아닙니다.

## 읽기 일관성 4가지 먼저 보기

장애를 넣기 전에 read `consistency` 값이 **몇 개 replica에 묻는지**를 정리합니다. 아래는 [공식 일관성 설명](https://qdrant.tech/documentation/scaling/consistency-guarantees/)의 정의입니다.

| 값 | 묻는 replica | 돌려주는 point | replica 3개 중 1개가 꺼졌을 때(1.19.1 실측) |
|---|---|---|---|
| `1`(기본)·`2` | 지정한 수만큼 무작위 | 물은 replica 모두에 있는 것 | 성공 |
| `quorum` | 무작위 과반(3개면 2개) | 물은 replica 모두에 있는 것 | 성공 |
| `majority` | **전부** | 과반에 있는 것 | **실패** |
| `all` | **전부** | 전부에 있는 것 | **실패** |

`majority`는 이름과 달리 "과반만 살아 있으면 된다"가 아니라 "전부에게 물어 과반이 가진 값을 고른다"입니다. 그래서 노드 하나가 꺼지면 `majority` 읽기도 실패합니다. 장애 중에 정합성 있는 읽기가 필요하면 `quorum`을 씁니다.

## 사건 1: 한 노드 이탈과 엄격한 쓰기 조건

정상 기준선 이후 **qdrant3 하나만** 정지합니다. 전체 LAB 10분, 정지 상태는 2분 이내를 예산으로 정합니다. collection/volume/peer를 삭제하지 않습니다.

```bash
$QDCC stop qdrant3
```

3-copy 모두의 적용을 요구하는 write consistency 3에서 다음 요청을 **한 번만** 보냅니다. 이어서 같은 point를 `majority`와 `quorum`으로 읽어 봅니다.

```bash
QC_CANARY='{"points":[{"id":99,"vector":[9,1],"payload":{"tenant":"synthetic","seq":99,"purpose":"availability-canary"}}]}'
start=$(date +%s%3N)
status=$(curl -sS --noproxy '*' -m 15 -o /tmp/qc-canary.json -w '%{http_code}' -X PUT \
  "http://127.0.0.1:16343/collections/$QC_NAME/points?wait=true&ordering=weak&timeout=3" \
  -H 'Content-Type: application/json' -d "$QC_CANARY") || status=transport/timeout
echo "elapsed_ms=$(( $(date +%s%3N) - start ))"
echo "canary status=$status"; jq -r '.status.error // .result.status' /tmp/qc-canary.json
echo '--- majority 읽기(ID 1)'
qc POST "/collections/$QC_NAME/points?consistency=majority" '{"ids":[1]}' | jq -r '.status.error // "ok"' | head -1
echo '--- quorum 읽기(ID 1)'
qc POST "/collections/$QC_NAME/points?consistency=quorum" '{"ids":[1]}' | jq -c '.result'
echo '--- 각 peer가 보는 copy 상태'
qc_states
```

<!-- lab: expect -->
```text
canary status=500
Service internal error: Tonic status error: code: 'The service is currently unavailable'
--- majority 읽기(ID 1)
Service internal error: 1 of 3 read operations failed:
--- quorum 읽기(ID 1)
[{"id":1}]
--- 각 peer가 보는 copy 상태
16343 Active=9
16344 Active=9
16345 응답 없음
```

읽는 법:

- 쓰기는 약 0.4초 만에 500으로 끝납니다. 꺼진 qdrant3에 연결하지 못했다는 오류입니다. 정지 직후에는 이름 조회 실패(`dns error`), 조금 뒤에는 `Failed to connect ... transport error`로 문구가 달라질 수 있습니다.
- 꺼진 노드의 copy가 아직 `Active=9`로 보입니다. 쓰기 조건 3을 못 채워 **요청 전체가 실패**했기 때문에, 한 copy만 빠진 상태로 성공한 쓰기가 없고 그래서 Dead 판정도 일어나지 않았습니다.
- write 실패/timeout은 **어느 replica에도 반영되지 않았다는 뜻이 아닙니다**. qdrant1·qdrant2에는 이미 적용됐을 수 있으니 point 99는 "unknown"으로 기록합니다. client timeout만 늘리거나 새 ID로 무조건 재시도하지 않습니다.
- 공유 기록에는 상태 코드·원인 분류·경과 시간만 옮깁니다.

## 사건 2: 가용성 조건을 바꾸고 동일 ID로 회복

의도적으로 일관성 조건을 낮추는 학습용 변경입니다. 운영에서 무조건 적용할 해결책이 아니며, 두 생존 replica와 같은 payload의 ID 99를 사용합니다. config 변경에는 정상 metadata consensus가 필요합니다(3개 중 2개 peer가 살아 있으므로 가능).

```bash
qc PATCH "/collections/$QC_NAME" '{"params":{"write_consistency_factor":2}}' | jq -c .result
qc PUT "/collections/$QC_NAME/points?wait=true&ordering=weak&timeout=5" "$QC_CANARY" | jq -r .result.status
sleep 2
echo '--- 각 peer가 보는 copy 상태'
qc_states
echo '--- all 읽기'
qc POST "/collections/$QC_NAME/points?consistency=all" '{"ids":[99]}' | jq -r '.status.error // "ok"'
echo '--- quorum 읽기'
qc POST "/collections/$QC_NAME/points?consistency=quorum" '{"ids":[99],"with_vector":true}' | jq -c '[.result[] | {id, vector}]'
qc POST "/collections/$QC_NAME/points/query?consistency=quorum" '{"query":[1,0],"limit":7,"params":{"exact":true}}' \
  | jq -c '[.result.points[].id]'
```

<!-- lab: expect -->
```text
true
completed
--- 각 peer가 보는 copy 상태
16343 Active=8 Dead=1
16344 Active=8 Dead=1
16345 응답 없음
--- all 읽기
does not have enough active replicas
--- quorum 읽기
[{"id":99,"vector":[9.0,1.0]}]
[99,6,5,4,3,2,1]
```

읽는 법:

- 쓰기 조건 2에서는 살아 있는 두 copy에 적용되어 `completed`가 됩니다.
- 이번에는 point 99가 들어가는 shard 하나에서 qdrant3의 copy가 **Dead**로 바뀝니다. 한 copy를 빼고 쓰기를 확정했으니 그 copy는 최신이 아니라는 표시입니다. 나머지 두 shard는 아직 쓰기가 없어서 Active로 남아 있습니다. 공식 문서 표현으로 "Dead replica는 쓰기를 받지 않고, 다시 요청을 처리하기 전에 복구됩니다".
- `all` 읽기는 Dead copy 때문에 바로 거부됩니다. `quorum`은 point 99와 전체 ID **99,6,5,4,3,2,1**을 돌려줍니다.
- 요청 성공만으로 전체 replica 동기화를 선언하지 않습니다.

```bash
$QDCC start qdrant3
```

qdrant3이 돌아오면 Dead copy를 먼저 복구한 뒤 Active로 바꿉니다. 컨테이너가 `Started`여도 `/readyz`가 잠시 `some shards are not ready`를 돌려주므로 `qc_wait_active`로 9개 copy가 모두 Active가 될 때까지 기다린 다음 검산합니다.

```bash
qc_wait_active 90 | sed 's/ ([0-9]*초)//'
qc_states
qc POST "/collections/$QC_NAME/points/query?consistency=all" '{"query":[1,0],"limit":7,"params":{"exact":true},"with_payload":true}' \
  | jq -c '[.result.points[].id]'
qc PATCH "/collections/$QC_NAME" '{"params":{"write_consistency_factor":3}}' | jq -c .result
qc PUT "/collections/$QC_NAME/points?wait=true&ordering=weak" "$QC_CANARY" | jq -r .result.status
qc POST "/collections/$QC_NAME/points/count?consistency=all" '{"exact":true}' | jq -c .result
```

<!-- lab: expect -->
```text
9개 copy Active
16343 Active=9
16344 Active=9
16345 Active=9
[99,6,5,4,3,2,1]
true
completed
{"count":7}
```

최종 count=7, ID/값·원래 consistency 설정·9개 active copy를 확인합니다. 마지막 upsert는 새 업무 이벤트가 아니라 동일 ID/동일 값의 확인입니다. 이것은 모든 동시 writer·out-of-order 업데이트의 업무적 멱등성을 증명하지 않습니다.

## 확장·재배치에서 반드시 조사할 질문

- 노드 추가가 기존 shard를 자동 재분배하는가? collection shard/replica 설정과 실제 배치의 차이를 관찰합니다.
- `move_shard`와 `replicate_shard`가 source copy·replica 수·transfer 비용에 주는 차이는 무엇인가? 이 LAB은 자동 이동 명령을 실행하지 않습니다.
- custom shard key를 사용하면 tenant filter, shard selector, 인가 경계는 각각 무엇인가? tenant 하나가 큰 경우의 편중을 설계합니다.
- resharding/자동 rebalance는 현재 OSS·Cloud·배포 형태에서 어디까지 지원되는가? OpenAPI에 이름이 있다는 것만으로 제공 기능/운영 지원을 확정하지 않습니다.
- Raft metadata 합의와 point 업데이트의 `ordering`, `write_consistency_factor`, read `consistency`는 서로 어떤 질문에 답하는가?

이 항목들은 기본 3노드 사건의 실행 완료와 별도의 확장 상태입니다. [공식 분산 배포](https://qdrant.tech/documentation/scaling/distributed_deployment/), [일관성 설명](https://qdrant.tech/documentation/scaling/consistency-guarantees/)과 고정 [OpenAPI](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/docs/redoc/master/openapi.json)를 대조합니다.

종료는 아래 명령으로 합니다. `stop`은 named volume과 collection을 남기고, `lab_down`은 단일 노드·3노드의 컨테이너와 볼륨을 모두 지웁니다. 실패 시에도 강제 peer 제거·volume 삭제·재초기화로 성공처럼 만들지 않습니다.

```bash
$QDCC stop
```

<!-- lab: skip reason="러너는 마지막에 lab_down을 따로 실행" -->
```bash
lab_down
```
