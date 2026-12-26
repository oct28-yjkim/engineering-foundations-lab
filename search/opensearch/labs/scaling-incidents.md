# OpenSearch 확장·복제 장애 실습 — 실제 3→4노드

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 세 노드에서 네 노드로 늘어난 구성 → 샤드 이동과 복제본 배치

1. **Skydive에 요청** “이 문서에서 ‘세 노드에서 네 노드로 늘어난 구성’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **샤드 이동과 복제본 배치**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 노드를 하나 추가하면 샤드 배치와 복제본 수가 각각 어떻게 달라지나요?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[실습 입구](README.md) · [운영 진단](../operations.md) · [별도 cluster Compose](../compose.cluster.yaml)

| 칸 | 내용 |
| --- | --- |
| 목적 | 3노드에서 복제본 자리 부족·새 인덱스 red·노드 이탈과 과반·라우팅 편중을 재현하고, 4번째 노드를 더해 해소 |
| 관련 강의 | [04 샤드·복제본·분산 검색](../lessons/04-shards-replicas.md) |
| 구조 | [그림 4-1 3→4노드 샤드 배치](../lessons/04-shards-replicas.md#2-구조) |
| 제약 | 노드 4개가 한 호스트의 컨테이너라 호스트·가용 영역 장애는 검증하지 않음. 노드당 메모리 2GB, `vm.max_map_count` 262144·파일 디스크립터 65535 이상 필요. 비용 없음, 약 4분 |

목표는 “노드를 늘리면 해결된다”를 외우는 것이 아니라 **복제본 자리 부족, allocation 설정 오류, 한 노드 이탈, routing 편중을 구분하고 복구하는 것**입니다. 단일 노드 정확성 실습을 마친 뒤 순서대로 수행합니다. 각 카드에서 예상 → 관측 → 경쟁 가설 → 조치 → 정확한 문서 검산을 기록합니다.

이 페이지의 명령은 2026-12-06 GitHub Actions `ubuntu-latest` 러너(4코어·16GB)에서 공통 러너(`python3 scripts/lab_run.py search/opensearch scaling`)로 실행해 모두 통과했습니다(약 4분). 결과는 [검증 기록](validation.md)에 남깁니다. 각 블록의 `fail`(STOP) 검사가 기대와 다른 상태를 만나면 종료 코드 1로 멈춥니다.

## 0. 범위와 비용

- 기존 `compose.yaml`/19200/volume과 별도 프로젝트입니다. 기존 서버나 실제 데이터에는 사용하지 않습니다. 모든 명령은 저장소 루트의 **bash**(Ubuntu, Amazon Linux, macOS, Windows는 WSL2 Ubuntu)에서 실행하며 `curl`, `jq`가 필요합니다.
- 기본 3개 노드 각각 memory limit 2GiB, heap 512MiB, CPU 1개입니다. 기본 memory limit 합계 6GiB, 선택 4번째 노드 포함 8GiB이며 Docker VM/OS/다른 프로세스 여유가 추가로 필요합니다. limit 합계가 예약량이나 충분한 호스트 메모리 보장은 아닙니다. 여유가 없으면 이 실습을 시작하지 않습니다.
- HTTP는 `127.0.0.1:19210` 하나만 공개하며 transport host port는 없습니다. 보안 플러그인/TLS/인증을 끈 **개인 로컬 합성 데이터 환경**입니다. 같은 호스트/컨테이너 네트워크 접근까지 차단하는 경계가 아니므로 공유 서버·포트 포워딩·운영에 쓰지 않습니다.
- `os-a/b/c`는 cluster-manager-eligible + data + ingest, 선택 `os-d`는 data + ingest입니다. 노드 4개가 되어도 manager 후보는 3개입니다. 전용 manager/다중 AZ 토폴로지를 재현하지 않습니다.
- 최초 bootstrap 목록은 `os-a,b,c`만 사용합니다. `os-d`는 기존 cluster에 join하며 bootstrap 설정이 없습니다. 이 파일은 **새 프로젝트/새 volume용**입니다. 실제 클러스터 확장/이전/재부트스트랩에 복사하지 않습니다. cluster UUID를 잃었을 때 volume 삭제나 강제 bootstrap으로 고치지 않습니다. [공식 bootstrap 설명](https://docs.opensearch.org/latest/tuning-your-cluster/discovery-cluster-formation/bootstrapping/)
- Linux 호스트는 `vm.max_map_count`가 262144 이상이어야 3노드가 bootstrap check를 통과합니다(`sudo sysctl -w vm.max_map_count=262144`). 컨테이너 파일 디스크립터 한도도 65535 이상이어야 하므로, 단일 노드에서 `os_limited_host`가 필요했던 환경(컨테이너 안의 Docker 등)에서는 이 실습을 할 수 없습니다.
- 자동 설치·host sysctl 변경·disk 채우기·무제한 부하·전체 index 설정 변경·volume 삭제는 없습니다. Docker daemon이 꺼졌거나 `vm.max_map_count`/메모리 조건이 부족하면 로그를 확인하고 여기서 멈춥니다. [공식 Docker 조건](https://docs.opensearch.org/latest/install-and-configure/install-opensearch/docker/)
- 최대 **4개 신규 index, 합성 문서 73개**입니다. 고정 ID는 각 신규 index 안에서만 사용합니다. 재실행은 새 UUID를 쓰므로 데이터가 누적됩니다. 이름·용량·실행 일시를 원장에 남깁니다. HTTP 요청별 timeout 70초, 대기 API 60초를 두며 무한 재시도하지 않습니다. 전체 절차에는 전역 자동 종료 타이머가 없습니다.

## 1. 기동·식별·정상 기준선

`up`은 이미지 다운로드·컨테이너/network/volume 생성을 수행합니다. 먼저 예산과 프로젝트 격리를 확인한 뒤 직접 실행합니다. 원래 single-node Compose와 함께 기동할 필요는 없습니다.

`env.sh`의 `cluster_up`은 `vm.max_map_count`를 먼저 확인하고 `os-a·os-b·os-c`를 `up -d --wait`로 띄웁니다. `$OSCC`는 cluster Compose 명령을 담은 변수입니다.

```bash
source search/opensearch/labs/env.sh
$OSCC config --quiet && echo 'compose OK'
cluster_up || { echo '기동 실패: 아래 로그를 확인하고 다음 단계로 진행하지 않습니다.'; $OSCC logs --tail=60 os-a os-b os-c; }
$OSCC ps --format '{{.Service}} {{.State}}'
```

<!-- lab: expect -->
```text
compose OK
...
os-a running
os-b running
os-c running
```

다음 helper는 이 문서 전용 loopback URL을 고정합니다. redirect/proxy를 사용하지 않습니다. cluster 식별자는 실수 방지 장치이지 인증은 아닙니다. 이후 모든 코드 블록은 **같은 bash 세션**에서 순서대로 실행합니다(함수와 변수가 이어집니다). 실패하면 다음 블록으로 넘어가지 않고 해당 카드의 복구 명령부터 확인합니다.

```bash
command -v jq >/dev/null || echo 'jq 설치 필요: Ubuntu는 sudo apt-get install -y jq, Amazon Linux는 sudo dnf install -y jq'
OS=http://127.0.0.1:19210

# os METHOD PATH [JSON본문] : 이 실습 전용 로컬 API 호출 (proxy 우회, 요청당 70초 제한)
os() {
  local method=$1 path=$2 body=${3-}
  case $path in /*) ;; *) echo 'Use a local API path.' >&2; return 2 ;; esac
  if [ -n "$body" ]; then
    curl -sS --noproxy '*' -m 70 -X "$method" "$OS$path" -H 'Content-Type: application/json' -d "$body"
  else
    curl -sS --noproxy '*' -m 70 -X "$method" "$OS$path"
  fi
}
fail() { echo "STOP: $*" >&2; return 1; }

os GET / | jq -e '.cluster_name == "engineering-foundations-opensearch-cluster-lab" and
  .version.distribution == "opensearch" and .version.number == "3.9.0" and .name == "os-a"' >/dev/null \
  || fail 'Unexpected lab server; stop.'
OS_UUID=$(os GET / | jq -r .cluster_uuid); echo "cluster_uuid=$OS_UUID"
os GET '/_cluster/health?wait_for_nodes=3&wait_for_status=yellow&timeout=60s' \
  | jq -e '.timed_out == false and .number_of_nodes == 3 and .number_of_data_nodes == 3' >/dev/null \
  || fail 'Expected exactly three baseline nodes.'
os GET '/_nodes?filter_path=nodes.*.name,nodes.*.roles' | jq -r '.nodes[] | "\(.name) \(.roles | join(","))"' | sort

RUN=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
IDX=efl-scale-$RUN
BAD=efl-allocation-$RUN
SKEW=efl-skew-$RUN
BAL=efl-balanced-$RUN
printf '%s\n' "$IDX" "$BAD" "$SKEW" "$BAL"
```

<!-- lab: expect -->
```text
os-a cluster_manager,data,ingest
os-b cluster_manager,data,ingest
os-c cluster_manager,data,ingest
```

Index 생성과 검산 함수를 준비합니다. `create`의 `acknowledged=false` 또는 응답 유실은 생성 여부가 불확정이므로 아래 함수는 후속 쓰기를 허용하지 않고 중단합니다. `shards_acknowledged=false`도 “index가 없다”가 아닙니다. 재생성하지 말고 `os GET "/$IDX/_mapping"`처럼 **해당 사건의 exact 이름**으로 mapping/meta·settings·health를 읽어 확인합니다. 자동 재시도나 확인 목록 강제 등록은 하지 않습니다. 생성 응답의 index·ack와 run marker가 확인된 신규 index만 이후 변경을 허용하고, 매 mutation 전에 marker를 다시 읽습니다. 이 장치는 실수 방지이며 인증/동시 관리자 차단이 아닙니다. [Create Index 응답 의미](https://docs.opensearch.org/latest/api-reference/index-apis/create-index/)

```bash
# new_index 이름 primary수 [추가settings JSON] [routing필수 true/false]
new_index() {
  local name=$1 shards=$2 extra=${3:-'{}'} routing=${4:-false} body
  body=$(jq -n --argjson shards "$shards" --argjson extra "$extra" --arg run "$RUN" --argjson routing "$routing" '{
    settings: ({number_of_shards: $shards, number_of_replicas: 1} + $extra),
    mappings: ({dynamic: "strict", _meta: {lab: "efl-scaling-v1", run_id: $run},
      properties: {seq: {type: "integer"}, category: {type: "keyword"}, value: {type: "integer"}}}
      + (if $routing then {_routing: {required: true}} else {} end))}')
  os PUT "/$name?wait_for_active_shards=0&timeout=10s" "$body" \
    | jq -e --arg n "$name" '.acknowledged == true and .index == $n' >/dev/null \
    || fail "Creation unconfirmed for $name; read its exact mapping/settings/health before any decision."
}
# wait_green 이름 primary수 : green, 미배치 0, primary+replica 1벌씩
wait_green() {
  local name=$1 p=$2
  os GET "/_cluster/health/$name?wait_for_status=green&wait_for_no_relocating_shards=true&wait_for_no_initializing_shards=true&timeout=60s" \
    | jq -e --argjson p "$p" '.timed_out == false and .status == "green" and .unassigned_shards == 0 and
        .active_primary_shards == $p and .active_shards == 2 * $p' >/dev/null \
    || fail "Index did not recover: $name"
}
# put_docs 이름 [routing값] : doc-1..doc-24 생성
put_docs() {
  local name=$1 routing=${2:+&routing=$2} i
  for i in $(seq 1 24); do
    os PUT "/$name/_create/doc-$i?wait_for_active_shards=all&timeout=10s$routing" \
      "{\"seq\":$i,\"category\":\"synthetic\",\"value\":$((i * 10))}" \
      | jq -e '.result == "created" and ._shards.failed == 0' >/dev/null || { fail "create doc-$i failed"; return 1; }
  done
  os POST "/$name/_refresh" >/dev/null
}
# assert_docs 이름 개수 : doc-1..N의 ID와 seq/category/value를 정확히 비교
assert_docs() {
  local name=$1 n=$2
  os POST "/$name/_search?allow_partial_search_results=false" \
    '{"size":100,"track_total_hits":true,"sort":[{"seq":"asc"}],"query":{"match_all":{}}}' \
    | jq -e --argjson n "$n" '.timed_out == false and ._shards.failed == 0 and
        .hits.total.relation == "eq" and .hits.total.value == $n and
        ([.hits.hits[] | [._id, ._source.seq, ._source.category, ._source.value]]
          == [range(1; $n + 1) | ["doc-\(.)", ., "synthetic", (. * 10)]])' >/dev/null \
    && echo "PASS $name : exact IDs and seq/category/value ($n documents)" \
    || fail "Search failed, partial, or wrong documents in $name"
}

new_index "$IDX" 4
wait_green "$IDX" 4
put_docs "$IDX"
assert_docs "$IDX" 24
os GET "/_cat/shards/$IDX?v&h=index,shard,prirep,state,docs,node"
os GET '/_nodes/stats/jvm,process,fs,thread_pool?filter_path=nodes.*.name,nodes.*.jvm.mem.heap_used_percent,nodes.*.process.cpu.percent,nodes.*.fs.total.available_in_bytes,nodes.*.thread_pool.write.rejected,nodes.*.thread_pool.search.rejected' \
  | jq '.nodes[] | {name, heap_pct: .jvm.mem.heap_used_percent, cpu_pct: .process.cpu.percent,
        disk_free: .fs.total.available_in_bytes, write_rejected: .thread_pool.write.rejected,
        search_rejected: .thread_pool.search.rejected}'
```

<!-- lab: expect -->
```text
: exact IDs and seq/category/value (24 documents)
```

기준선은 primary 4 + replica 4 = active copy 8개, exact index green, 문서 ID `doc-1`…`doc-24`, `seq=n/category=synthetic/value=10n`입니다. CPU/heap는 gauge, `rejected`는 프로세스 수명 누적 counter입니다. 사건 전후 UTC 시각과 node ID를 남기고 restart/reset을 고려합니다. shard docs는 replica까지 합산하면 중복이므로 primary만 비교합니다. 정상 기준선이 틀리면 장애를 주입하지 않습니다.

## 2. 사건 A — 노드 3개인데 replica를 3개로 올리니 yellow

**현상/경쟁 가설:** CPU 부족, 디스크 watermark, 노드 미등록, allocation filter, 같은 shard copy를 놓을 서로 다른 data node 부족. replica 수는 primary를 제외한 추가 copy 수입니다. 이 fixture에서는 primary 1 + replica 3을 위해 서로 다른 data node 4개가 필요합니다. replica 추가는 primary shard 수를 늘리지 않습니다.

```bash
os PUT "/$IDX/_settings" '{"index":{"number_of_replicas":3}}'
os GET "/_cluster/health/$IDX?wait_for_status=yellow&wait_for_no_initializing_shards=true&timeout=60s" \
  | jq -e '.timed_out == false and .status == "yellow" and .active_primary_shards == 4 and
      .unassigned_shards == 4 and .number_of_data_nodes == 3' >/dev/null \
  || fail 'Expected four unassigned replicas on three data nodes; inspect the actual cause.'
os POST '/_cluster/allocation/explain?include_disk_info=true' "{\"index\":\"$IDX\",\"shard\":0,\"primary\":false}" \
  | jq '{reason: .unassigned_info.reason, nodes: [.node_allocation_decisions[]? |
        {node: .node_name, no: [.deciders[]? | select(.decision == "NO") | .decider]}]}'
os GET "/_cat/shards/$IDX?v&h=index,shard,prirep,state,docs,node"
assert_docs "$IDX" 24
```

<!-- lab: expect -->
```text
"same_shard"
...
: exact IDs and seq/category/value (24 documents)
```

`allocation/explain`의 node별 decider를 읽습니다. 같은 copy가 이미 있는 노드에는 `same_shard`가 거부해야 합니다. disk/filter 같은 다른 거부도 있으면 이 가설만으로 결론 내리지 않습니다. 읽기가 성공해도 요청한 replica 수를 충족한 것은 아닙니다. 일시적인 allocation 진행 상태 때문에 정확한 수가 다르면 실패로 기록하고 설정·shard 상태를 읽습니다. 상태가 안정된 뒤 **관측 GET과 explain만 한 번 더** 수행할 수 있으나 설정 재주입·새 index 생성·무한 polling으로 통과시키지 않습니다. [Allocation Explain](https://docs.opensearch.org/latest/api-reference/cluster-api/cluster-allocation/)

**복구 선택:** 예산이 부족하면 replica를 원래 1로 되돌리고 green·정확성 검산 후 다음 사건으로 갑니다. 예산과 `os-d` 추가를 직접 승인했다면 아래 확장 경로를 수행합니다. 두 경로를 동시에 실행할 필요는 없습니다.

```bash
# 선택 확장: 추가 memory limit 2GiB / CPU 1개, 새 volume 생성
$OSCC --profile expansion up -d --wait --quiet-pull os-d \
  || echo 'Expansion failed; inspect logs and restore replica=1.'
os GET "/_cluster/health/$IDX?wait_for_nodes=4&wait_for_status=green&wait_for_no_relocating_shards=true&wait_for_no_initializing_shards=true&timeout=60s" \
  | jq -e '.timed_out == false and .status == "green" and .number_of_nodes == 4 and
      .number_of_data_nodes == 4 and .active_shards == 16 and .unassigned_shards == 0' >/dev/null \
  || fail 'Expansion has not allocated all sixteen copies.'
os GET '/_nodes?filter_path=nodes.*.name,nodes.*.roles' \
  | jq -e '([.nodes[] | select(.roles | index("cluster_manager"))] | length) == 3 and
      ([.nodes[] | select(.name == "os-d" and (.roles | index("data")) and ((.roles | index("cluster_manager")) | not))] | length) == 1' >/dev/null \
  || fail 'Unexpected expansion roles.'
assert_docs "$IDX" 24
os GET "/_cat/shards/$IDX?v&h=index,shard,prirep,state,docs,node"
```

<!-- lab: expect -->
```text
: exact IDs and seq/category/value (24 documents)
```

다음 원복 블록은 확장을 수행했든 생략했든 실행합니다. 확장 오류로 중단했을 때도 예산/로그를 확인한 후 같은 exact index에 적용할 수 있습니다.

```bash
# 확장 수행/생략 모두 공통: 원래 replica 설정으로 복구
os PUT "/$IDX/_settings" '{"index":{"number_of_replicas":1}}'
wait_green "$IDX" 4
assert_docs "$IDX" 24
```

<!-- lab: expect -->
```text
: exact IDs and seq/category/value (24 documents)
```

확장에 성공했다면 `os-d`는 이후 카드 동안 유지합니다. 종료 시 같이 stop합니다. 이 사건은 **copy 배치 가능성**을 검증하며 처리량 향상·검색 지연 개선은 측정하지 않습니다. 예산 부족/확장 미수행이면 확장 통과로 기록하지 않습니다. 원복 기준은 replica 1, active copy 8개, unassigned 0, 정확한 24개 문서입니다.

## 3. 사건 B — 노드는 정상인데 새 index만 red

**현상/경쟁 가설:** 없는 노드 이름을 require filter로 지정한 신규 index는 primary조차 배치되지 않습니다. 노드 장애·disk watermark·부트스트랩 실패와 구분해야 합니다. 기존 index에 강제 이주 설정을 걸지 않고 **빈 신규 index 하나**로 재현합니다. red 상태 동안 cluster health도 red가 될 수 있어 Compose healthcheck가 unhealthy로 표시되는 것은 이 카드의 예상 영향입니다.

```bash
new_index "$BAD" 1 '{"routing.allocation.require._name":"efl-no-such-node"}'
os GET "/_cluster/health/$BAD?timeout=10s" \
  | jq -e '.status == "red" and .active_primary_shards == 0' >/dev/null || fail 'Expected an unassigned primary.'
os GET "/$BAD/_settings?flat_settings=true" | jq .
os POST '/_cluster/allocation/explain?include_disk_info=true' "{\"index\":\"$BAD\",\"shard\":0,\"primary\":true}" \
  | jq '{reason: .unassigned_info.reason, nodes: [.node_allocation_decisions[]? |
        {node: .node_name, no: [.deciders[]? | select(.decision == "NO") | {decider, explanation}]}]}'
os GET '/_nodes?filter_path=nodes.*.name,nodes.*.roles' | jq -r '.nodes[].name' | sort
assert_docs "$IDX" 24

# 복구 대상은 방금 만든 exact index 하나뿐이다. cluster-wide settings는 변경하지 않는다.
os PUT "/$BAD/_settings" '{"index":{"routing.allocation.require._name":null}}'
wait_green "$BAD" 1
os PUT "/$BAD/_create/doc-1?wait_for_active_shards=all&timeout=10s" '{"seq":1,"category":"synthetic","value":10}' | jq -c '{result, _shards}'
os POST "/$BAD/_refresh" >/dev/null
assert_docs "$BAD" 1
assert_docs "$IDX" 24
```

<!-- lab: expect -->
```text
"index.routing.allocation.require._name": "efl-no-such-node"
...
"filter"
...
: exact IDs and seq/category/value (24 documents)
...
{"result":"created"
: exact IDs and seq/category/value (1 documents)
: exact IDs and seq/category/value (24 documents)
```

실제 결과의 `filter` decider와 `efl-no-such-node` 조건을 연결합니다. 존재하는 노드를 계속 추가해도 잘못된 이름 조건은 해결되지 않습니다. index 생성이 `acknowledged=true`여도 shard 준비와 데이터 요청 성공을 따로 검증해야 합니다. 복구는 require 조건을 `null`로 해제한 해당 index green, primary 1 + replica 1, 정확한 `doc-1`의 필드, 기존 24개 문서 보존입니다. 실패 시 새 index에 데이터를 더 넣거나 모든 index filter를 해제하지 않습니다. [Index allocation filtering](https://docs.opensearch.org/latest/api-reference/index-apis/shard-allocation/) · [Index 설정 변경](https://docs.opensearch.org/latest/api-reference/index-apis/update-settings/)

## 4. 사건 C — 한 노드 중지, 조회와 cluster-manager quorum 확인

**사전 조건:** 사건 B의 red를 복구했고 모든 실습 index는 replica 1/green입니다. `os-a`는 HTTP 입구이므로 중지하지 않습니다. 세 manager 후보 중 **os-c 하나만** 중지합니다. 다른 프로세스가 멈췄거나 노드 수가 예상과 다르면 진행하지 않습니다.

```bash
wait_green "$IDX" 4 && wait_green "$BAD" 1
BEFORE=$(os GET '/_cluster/health?wait_for_status=green&timeout=60s' | jq .number_of_nodes)
echo "nodes before stop: $BEFORE"    # 3 또는 4가 아니면 진행하지 않습니다
os GET '/_cluster/state?filter_path=cluster_manager_node,metadata.cluster_coordination.last_committed_config' | jq .

# --- 사건: os-c 하나만 중지 ---
$OSCC stop os-c
REMAINING=$((BEFORE - 1))
os GET "/_cluster/health/$IDX?wait_for_nodes=$REMAINING&wait_for_status=yellow&timeout=60s" \
  | jq -e --argjson r "$REMAINING" '.timed_out == false and .number_of_nodes == $r and
      .active_primary_shards == 4 and .status != "red"' >/dev/null \
  || fail 'Expected surviving active primaries; inspect before further changes.'
os GET '/_nodes?filter_path=nodes.*.name,nodes.*.roles' \
  | jq -e '([.nodes[] | select(.roles | index("cluster_manager"))] | length) == 2 and
      ([.nodes[] | select(.name == "os-c")] | length) == 0' >/dev/null \
  || fail 'Unexpected remaining manager candidates.'
os GET '/_cluster/state?filter_path=cluster_manager_node,metadata.cluster_coordination.last_committed_config' | jq .
os GET "/_cat/shards/$IDX?v&h=index,shard,prirep,state,docs,node"
os GET "/$IDX/_doc/doc-1" \
  | jq -e '.found and ._source.seq == 1 and ._source.category == "synthetic" and ._source.value == 10' >/dev/null \
  || fail 'Realtime document read failed.'
assert_docs "$IDX" 24
assert_docs "$BAD" 1

# --- 복구: 위 단계 중 하나가 실패했더라도 반드시 실행 ---
$OSCC start os-c \
  || echo 'os-c restart failed; inspect logs before continuing.'
os GET "/_cluster/health?wait_for_nodes=$BEFORE&wait_for_status=green&wait_for_no_relocating_shards=true&wait_for_no_initializing_shards=true&timeout=60s" \
  | jq -e --argjson b "$BEFORE" '.timed_out == false and .status == "green" and
      .unassigned_shards == 0 and .number_of_nodes == $b' >/dev/null \
  || fail 'Cluster has not recovered.'
[ "$(os GET / | jq -r .cluster_uuid)" = "$OS_UUID" ] || fail 'Cluster UUID changed; stop.'
wait_green "$IDX" 4
wait_green "$BAD" 1
assert_docs "$IDX" 24
assert_docs "$BAD" 1
```

<!-- lab: expect -->
```text
: exact IDs and seq/category/value (24 documents)
: exact IDs and seq/category/value (1 documents)
...
: exact IDs and seq/category/value (24 documents)
: exact IDs and seq/category/value (1 documents)
```

**해석:** 노드 이탈 후 일시적인 yellow/relocation이 가능하며 남은 노드에 replica를 다시 놓아 green이 먼저 될 수도 있습니다. yellow가 반드시 60초 유지된다고 가정하지 않습니다. `os-c`가 당시에 manager였다면 선출을, 아니었다면 manager 유지 상태를 기록합니다. 두 후보 생존·cluster state·정확한 조회로 관측한 범위를 설명하되, quorum을 잃는 두 노드 중지는 수행하지 않습니다. HTTP 단일 입구 장애, 프로세스 강제 kill, 네트워크 partition, AZ 손실, 디스크 손실·snapshot DR를 증명한 실험은 아닙니다. 클라이언트 retry/latency SLO 검증도 별도입니다. [Discovery와 quorum 문서 입구](https://docs.opensearch.org/latest/tuning-your-cluster/discovery-cluster-formation/) · [Cluster Health](https://docs.opensearch.org/latest/api-reference/cluster-api/cluster-health/)

## 5. 사건 D — 노드를 늘렸는데 특정 routing 편중은 그대로

이 카드는 실제 index의 **데이터 편중**을 재현합니다. 문서 24개로 CPU 병목/hot-thread/429를 재현했다고 주장하지 않습니다. “노드 개수”, “primary shard 개수”, “routing 분산”이 다른 레버라는 점을 직접 확인합니다. 카드 A에서 확장을 생략해도 3개 data node에서 수행할 수 있지만 “확장 후 실측”으로 제출하지 않습니다.

```bash
new_index "$SKEW" 4 '{}' true
wait_green "$SKEW" 4
put_docs "$SKEW" one-tenant
assert_docs "$SKEW" 24
os GET "/_cat/shards/$SKEW?format=json&h=shard,prirep,state,docs,node" \
  | jq -r '.[] | select(.prirep == "p") | "shard \(.shard)\tdocs \(.docs)\t\(.node)"'
os GET "/_cat/shards/$SKEW?format=json&h=shard,prirep,docs" \
  | jq -e '[.[] | select(.prirep == "p")] | length == 4 and
      ([.[] | select((.docs | tonumber) > 0)] | length) == 1 and (map(.docs | tonumber) | add) == 24' >/dev/null \
  || fail 'Expected a single populated primary.'
os GET "/$SKEW/_doc/doc-1?routing=one-tenant" | jq -e '.found and ._source.value == 10' >/dev/null \
  || fail 'Routed GET failed.'

# 적용 후보 비교: 별도 새 index에 원본 fixture를 ID routing으로 다시 넣는다.
# 기존 routing index/애플리케이션/alias를 바꾸는 운영 migration이 아니다.
new_index "$BAL" 4
wait_green "$BAL" 4
put_docs "$BAL"
assert_docs "$BAL" 24
os GET "/_cat/shards/$BAL?format=json&h=shard,prirep,state,docs,node" \
  | jq -r '.[] | select(.prirep == "p") | "shard \(.shard)\tdocs \(.docs)\t\(.node)"'
os GET "/_cat/shards/$BAL?format=json&h=shard,prirep,docs" \
  | jq -e '[.[] | select(.prirep == "p")] | ([.[] | select((.docs | tonumber) > 0)] | length) >= 2 and
      (map(.docs | tonumber) | add) == 24' >/dev/null \
  || fail 'Expected multiple populated primaries; record actual routing distribution.'
assert_docs "$SKEW" 24
```

<!-- lab: expect -->
```text
: exact IDs and seq/category/value (24 documents)
...
: exact IDs and seq/category/value (24 documents)
...
: exact IDs and seq/category/value (24 documents)
```

**진단과 조치 판단:** 노드별 CPU만 보지 말고 primary별 docs·store bytes·indexing/search counters를 확인합니다. 같은 routing 값은 같은 primary에 모이며 노드 추가만으로 그 routing을 여러 primary로 나누지 않습니다. 반면 replica로 검색을 분산할 수 있으므로 “추가 노드는 항상 무의미하다”고 결론 내리지 않습니다. 비교 index의 ID routing이 완전히 균등해진다는 보장도 없습니다.

운영에서는 tenant locality, 정확한 GET/update/delete routing, 권한 경계, dual-write/backfill, 검산, alias 전환과 rollback을 검토해야 합니다. 이 작은 카드의 복구/비교 완료 조건은 두 index의 정확한 24개 업무 문서 일치, 원본 routing index 보존, 비교 index에 둘 이상의 populated primary 관측입니다. 기존 index의 routing을 즉석에서 바꾸거나 routing 없이 update하지 않습니다. 실제 성능 개선은 동일 부하/시간 창/오류율로 별도 측정해야 합니다. [Search shard routing](https://docs.opensearch.org/latest/search-plugins/searching-data/search-shard-routing/) · [Routing metadata와 CRUD 일관성](https://docs.opensearch.org/latest/mappings/metadata-fields/routing/)

## 6. 증거·종료

각 사건마다 환경/version/digest/commit, cluster UUID, exact index 목록, UTC 시작/종료, node 역할, health/shard 상태, allocation decider, 가설 기각 근거, 조치, 원복, ID·업무 필드 비교를 기록합니다. green·문서 count만으로 통과시키지 않습니다. 정상/장애/복구의 관측을 [사건 보고서](../../../foundations/templates/incident-report.md)에 남깁니다.

```bash
$OSCC --profile expansion ps --format '{{.Service}} {{.State}}'
docker image inspect opensearchproject/opensearch:3.9.0 --format '{{json .RepoDigests}}'
$OSCC --profile expansion stop
```

<!-- lab: skip reason="로그 확인용(출력이 길고 실행마다 다름)" -->
```bash
$OSCC --profile expansion logs --tail=60
```

`stop`은 이 별도 프로젝트의 노드만 중지하고 volume을 보존합니다. 학습을 끝낼 때는 `lab_down`이 단일 노드·cluster(os-d 포함)의 컨테이너와 volume을 지웁니다. wildcard index 삭제나 시스템 데이터 디렉터리 삭제는 제공하지 않습니다. 같은 volume로 다시 시작하면 이전 index와 replica/routing 설정도 남습니다. 새 run을 시작하기 전 기존 장애 원복·노드 수·디스크 여유를 확인합니다. `os-d`가 계속 존재하는 4노드 상태에서는 사건 A의 “3노드인데 copy 4개” 전제가 성립하지 않으므로 무작정 반복하지 않습니다. 학습용 데이터 정리는 소유권과 보존 필요를 확인한 별도 결정입니다.
