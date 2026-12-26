# 07. 운영과 장애 훈련 — 저장·변경 관리·성능 사고

[← 06 온톨로지 기반 에이전트](06-ontology-agent.md) · [학습 순서](../learning-path.md) · [코스 개요 →](../README.md)

[용어 사전](../glossary.md#운영) · [TDB2](https://jena.apache.org/documentation/tdb2/) · [Fuseki 설정](https://jena.apache.org/documentation/fuseki2/fuseki-configuration.html) · [Fuseki 서버 프로토콜](https://jena.apache.org/documentation/fuseki2/fuseki-server-protocol.html)

서버를 다시 켰더니 주문이 사라졌다면 먼저 그래프를 어디에 저장했는지 확인합니다. 이어 스키마를 바꾼 뒤 조회가 실패하는 경우와 관계를 깊이 따라가다 조회가 느려지는 경우를 재현합니다.

이 강의를 마치면:

- Fuseki를 TDB2(디스크)로 띄워 재시작 후에도 데이터가 남는지 확인하고, 전체 데이터셋을 내보냅니다.
- 데이터 변경을 N-Triples 정렬 비교로 검토하고, 스키마 변경이 영향을 주는 행동·셰이프를 쿼리로 찾습니다.
- sameAs 폭증과 깊은 경로식 사고를 재현해 트리플 수·시간이 어떻게 늘어나는지 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| TDB2 | 금고 | Jena의 디스크 저장소. 트랜잭션(MVCC)으로 읽기 중에도 쓰기 가능 |
| 압축(compact) | 금고 정리 | 삭제한 데이터가 쓰던 공간을 회수하기 위해 남은 데이터를 새 저장 공간으로 옮깁니다. |
| 데이터셋 내보내기 | 금고 통째 복사 | 모든 그래프를 N-Quads·TriG로 받아 두기 |
| 변경 리뷰 | 결재 전 비교표 | 정렬한 N-Triples를 `diff`로 비교 |
| 영향 분석 | 이 단어를 쓰는 곳 찾기 | 속성 이름을 바꾸기 전에, 그 속성을 쓰는 행동·셰이프·쿼리를 찾음 |
| sameAs 폭증 | 동명이인 합치기 사고 | 개체 n개가 서로 같다고 추론되면 모든 속성이 n배로 복제 |
| 경로식 폭발 | 길 찾기 무한 확장 | `?a p+ ?b`처럼 양끝이 열린 경로는 결과가 n²까지 늘어남 |

## 2. 구조: 운영 환경 한 장

**그림 7-1. 논리 구조: 운영 환경 한 장**

```mermaid
flowchart LR
    subgraph GIT["Git 저장소"]
        ONT["shop-ontology.ttl<br/>owl:versionInfo"]
        SHP["shop-shapes.ttl"]
        ACT["shop-actions.ttl"]
    end
    subgraph PIPE["적재 파이프라인"]
        MAP["매핑 (05강)"]
        GATE["관문 검증<br/>SHACL, 추론 없이"]
        INF["전방 추론<br/>OWL RL (선택)"]
    end
    subgraph SRV["Fuseki + TDB2"]
        G1["graph/schema"]
        G2["graph/data"]
        G3["graph/inferred"]
    end
    BAK["백업<br/>N-Quads 내보내기"]
    AG["에이전트 (06강)<br/>쿼리 엔드포인트만"]
    GIT -->|"리뷰 후 배포"| G1
    MAP --> GATE --> G2
    G1 --> INF
    G2 --> INF --> G3
    SRV --> BAK
    AG --> SRV
```

**그림 7-2. 물리 구조: 운영 배치 예**

```mermaid
flowchart TB
    DEV["작성자 PC"]
    GIT[("Git 리포지토리<br/>*.ttl")]
    subgraph CI["CI 러너"]
        GATE["SHACL 검증 · 추론"]
    end
    subgraph SRV["Fuseki 서버 (VM · 컨테이너)"]
        FUS["Fuseki :3030"]
        TDB[("TDB2 디스크")]
    end
    BKT[("백업 버킷<br/>N-Quads")]
    AGENT["에이전트 서비스<br/>SPARQL 엔드포인트만"]
    DEV -->|"push · 리뷰"| GIT
    GIT -->|"트리거"| GATE
    GATE -->|"그래프 업로드"| FUS
    FUS -->|"쓰기"| TDB
    FUS -.->|"정기 내보내기"| BKT
    AGENT -->|"HTTP 쿼리"| FUS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GATE,FUS,AGENT proc
    class GIT,TDB,BKT store
    class DEV ext
```

| 운영 항목 | 권장 | 이유 |
| --- | --- | --- |
| 스키마·셰이프·행동 | Git으로 관리, PR 리뷰 | 단어 하나가 에이전트 행동을 바꿈(06강 LAB 6-4) |
| 그래프 분리 | schema·data·inferred를 named graph로 | 추론 결과만 지우고 다시 계산 가능 |
| 추론 | 적재 시 한 번 계산해 `graph/inferred`에 | 쿼리마다 추론하면 느림(02강 LAB 2-5) |
| 에이전트 권한 | 쿼리 엔드포인트만, 변경은 행동 실행기 경유 | 06강의 방어선 유지 |
| 백업 | 정기 내보내기 + 복원 시험 | TDB2 파일 복사는 서버 정지 상태에서만 안전 |

## 3. 동작 흐름: 스키마 변경 한 건을 배포하는 순서

**그림 7-3. 동작 흐름: 스키마 변경 한 건을 배포하는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant Dev as 작성자
    participant PR as Git PR
    participant CI as 검사
    participant F as Fuseki
    Dev->>PR: shop:status 값에 "RETURNED" 추가 (셰이프 sh:in 수정)
    PR->>CI: 영향 분석 질의 (LAB 7-3)
    CI-->>PR: 영향: OrderShape, CancelOrder·MarkDelivered·IssueDelayCoupon
    PR->>CI: 전체 데이터 SHACL 검증, 행동 dry-run
    CI-->>PR: 통과
    PR->>F: graph/schema 교체 (PUT), owl:versionInfo 1.1.0
    F->>F: graph/inferred 재계산
    Note over F: 문제가 생기면 이전 버전 파일로 graph/schema를 다시 PUT
```

## 4. 기능 한눈에

| 하고 싶은 일 | 명령 |
| --- | --- |
| 디스크 저장으로 시작 | `fz_up tdb2` |
| 데이터셋 통째 내보내기 | `curl -s --noproxy '*' -H 'Accept: application/n-quads' "$FUSEKI_URL/shop"` |
| 서버 상태 | `curl -s --noproxy '*' "$FUSEKI_URL/\$/ping"` |
| 변경 비교 | 두 파일을 `ont convert --to nt`로 풀어 정렬한 뒤 `diff` (LAB 7-2) |
| 장애 데이터 생성 | `python3 "$ONT_LAB/gen_big.py" dup 40`, `python3 "$ONT_LAB/gen_big.py" chain 900` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　규칙과 데이터 변경 순서 → 회복 뒤 다시 통과한 검사

1. **Skydive에 요청** “이 실습에서 ‘규칙과 데이터 변경 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. TDB2: 재시작해도 남는가’입니다.
3. **결과 확인** **회복 뒤 다시 통과한 검사**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 스키마와 추론 결과를 다른 named graph에 두면 무엇이 쉬워지나요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 7-1. TDB2: 재시작해도 남는가

```bash
fz_reset
fz_up tdb2
fz_load "$SCHEMA" https://example.org/graph/schema
fz_load "$DATA"   https://example.org/graph/data
fz_down
fz_up tdb2
fzq 'SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g'
```

컨테이너를 지웠다가 다시 만들었는데도 schema 95, data 76이 그대로입니다. 데이터는 Docker 볼륨 `fuseki-lab-data`의 `/data/shop`에 있습니다. 03강의 `fz_up mem`으로 같은 일을 하면 0행입니다.

이어서 전체를 내보내 백업 파일을 만듭니다.

```bash
curl -s --noproxy '*' -H 'Accept: application/n-quads' "$FUSEKI_URL/shop" > "$ONT_STATE/backup.nq"
wc -l "$ONT_STATE/backup.nq"
cut -d' ' -f4 "$ONT_STATE/backup.nq" | sort | uniq -c
fz_down
```

N-Quads는 트리플 끝에 그래프 이름이 붙은 형식이라 named graph 구분이 보존됩니다. 복원은 빈 서버에 `curl -X POST "$FUSEKI_URL/shop" -H 'Content-Type: application/n-quads' --data-binary @backup.nq`입니다.

### LAB 7-2. 데이터 변경 리뷰: 정렬 비교

<!-- lab: expect-fail -->
```bash
act reset
act run IssueDelayCoupon order=o-1002 amount=5000
act run CancelOrder order=o-1004
diff <(ont convert "$DATA" --to nt | sort) <(ont convert "$ONT_STATE/state.ttl" --to nt | sort)
```

예상 출력:

<!-- lab: expect -->
```text
> <https://example.org/data/coupon-o-1002> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://example.org/shop#Coupon> .
> <https://example.org/data/coupon-o-1002> <https://example.org/shop#amount> "5000"^^<http://www.w3.org/2001/XMLSchema#integer> .
> <https://example.org/data/coupon-o-1002> <https://example.org/shop#compensates> <https://example.org/data/o-1002> .
> <https://example.org/data/coupon-o-1002> <https://example.org/shop#issuedTo> <https://example.org/data/c-lee> .
< <https://example.org/data/o-1004> <https://example.org/shop#status> "PLACED" .
> <https://example.org/data/o-1004> <https://example.org/shop#status> "CANCELLED" .
```

Turtle은 같은 내용이라도 줄 순서·줄임 방식이 바뀌어 `git diff`가 지저분합니다. **한 줄 = 한 트리플**인 N-Triples를 정렬하면 변경이 정확히 보입니다. 빈 노드가 있으면 이름이 매번 바뀌어 비교가 깨지므로(01강 LAB 1-5), 리뷰 대상 데이터에는 IRI를 씁니다.

### LAB 7-3. 스키마 변경 영향 분석

`shop:status`의 값 체계를 바꾸려 합니다. 이 속성을 쓰는 행동과 셰이프를 찾습니다.

```bash
ont query "$D/shop-actions.ttl" "$SHAPES" -q '
SELECT ?where ?kind WHERE {
  { ?where shop:precondition ?t BIND("행동 조건" AS ?kind) }
  UNION { ?where shop:effect ?t BIND("행동 변경" AS ?kind) }
  UNION { ?shape sh:property/sh:path shop:status BIND(?shape AS ?where) BIND("셰이프" AS ?kind) BIND("shop:status" AS ?t) }
  FILTER(CONTAINS(?t, "shop:status"))
} ORDER BY ?kind ?where'
```

예상 출력:

<!-- lab: expect -->
```text
where                 | kind
----------------------+----------
shop:OrderShape       | 셰이프
shop:CancelOrder      | 행동 변경
shop:MarkDelivered    | 행동 변경
shop:CancelOrder      | 행동 조건
shop:IssueDelayCoupon | 행동 조건
shop:MarkDelivered    | 행동 조건
```

행동과 셰이프도 트리플이라 **"이 단어를 쓰는 곳"을 쿼리로 찾을 수 있습니다**. 여기에 저장해 둔 에이전트 쿼리 로그(06강)까지 같은 방식으로 검색하면 변경의 파급 범위를 배포 전에 압니다.

### LAB 7-4. 장애 훈련 1: sameAs 폭증

주문 하나에 서로 다른 고객 n명이 `placedBy`로 붙은 데이터(잘못된 조인으로 흔히 생김)를 OWL RL로 추론합니다.

```bash
for n in 10 20 40; do
  python3 "$ONT_LAB/gen_big.py" dup $n > "$ONT_STATE/dup.ttl"
  echo "고객 $n명: $(ont stats "$ONT_STATE/dup.ttl" | head -1)"
  ont infer "$SCHEMA" "$ONT_STATE/dup.ttl" --profile owl --show 0
done
ont query "$SCHEMA" "$ONT_STATE/dup.ttl" --infer owl -q 'SELECT (COUNT(*) AS ?names) WHERE { ex:cx0 shop:name ?n }'
```

| 고객 수 n | 원본 트리플 | 추론으로 늘어난 트리플 | 시간 (측정 예) |
| --- | --- | --- | --- |
| 10 | 137 | +440 | 0.13초 |
| 20 | 177 | +1,330 | 0.36초 |
| 40 | 257 | +4,910 | 2.36초 |

n이 2배가 될 때 늘어나는 트리플은 약 3.5배씩, 고객 한 명의 이름은 40개가 됩니다. `placedBy`가 FunctionalProperty라서 40명 모두가 서로 `owl:sameAs`(n²개)가 되고, 각자의 이름·이메일이 서로에게 복제되기 때문입니다. 실제 서비스 데이터라면 메모리가 먼저 바닥납니다.

| 진단 순서 | 명령·쿼리 |
| --- | --- |
| 1. sameAs가 몇 개인가 | `SELECT (COUNT(*) AS ?n) WHERE { ?a owl:sameAs ?b }` |
| 2. 어느 개체가 원인인가 | `SELECT ?o (COUNT(?c) AS ?k) WHERE { ?o shop:placedBy ?c } GROUP BY ?o HAVING(COUNT(?c) > 1)` |
| 3. 막기 | 관문 검증의 `sh:maxCount 1`(04강)로 적재 전에 거부 |

### LAB 7-5. 장애 훈련 2: 깊은 경로식

지역이 n단으로 이어진 사슬에서 경로식 두 가지를 비교합니다.

<!-- lab: expect-fail -->
```bash
for n in 300 900 1200; do
  python3 "$ONT_LAB/gen_big.py" chain $n > "$ONT_STATE/chain.ttl"
  echo "== 사슬 $n단"
  ont query "$ONT_STATE/chain.ttl" --time -q 'ASK { ex:r0 shop:locatedIn+ ?top . ?top shop:name "지구" }'
  ont query "$ONT_STATE/chain.ttl" --time -q 'SELECT (COUNT(*) AS ?n) WHERE { ?a shop:locatedIn+ ?b }'
done
```

| 사슬 | 시작점 고정 ASK | 양끝 열린 COUNT | 결과 행 수 |
| --- | --- | --- | --- |
| 300단 | 약 0.1초 | 약 0.6초 | 45,150 |
| 900단 | 약 0.1초 | 약 8초 | 405,450 |
| 1,200단 | `질의 실패: 경로식이 너무 깊습니다` | 같은 실패 | — |

양끝이 열린 경로식은 결과가 n(n+1)/2개라 단 수의 제곱으로 느려집니다. 1,200단에서는 rdflib가 경로를 재귀로 따라가다 파이썬 재귀 한도(약 1,000)에 걸려 멈춥니다. 이건 엔진 구현의 한계라서 Fuseki(ARQ)는 같은 쿼리를 처리하지만, 제곱으로 느려지는 것은 같습니다.

| 막는 방법 | 예 |
| --- | --- |
| 시작점 고정 | `ex:r0 shop:locatedIn+ ?top` |
| 전이 관계는 미리 추론해 저장 | 02강 TransitiveProperty → `graph/inferred` |
| 에이전트 쿼리에 시간 제한 | Fuseki `arq:queryTimeout` 설정, 06강 도구에 제한 추가 |

### LAB 7-6. 정리

```bash
fz_reset
act reset
```

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| TDB2 공간 | 삭제해도 파일이 줄지 않음 | 관리 API의 compact 또는 내보내기 → 새로 적재 |
| 파일 복사 백업 | 서버 실행 중 TDB2 디렉터리 복사는 일관성 보장 안 됨 | 내보내기(N-Quads) 또는 서버 정지 후 복사 |
| 단일 서버 | Fuseki 자체는 클러스터가 아님 | 읽기 확장은 복제본 여러 대 + 적재 파이프라인으로 동기화, 대규모는 상용 트리플 저장소 검토 |
| 측정값 | 시간은 PC 성능에 따라 다름 | 절대값보다 n에 따른 증가 비율을 봄 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 재시작 후 데이터 없음 | `--mem`으로 실행 | `fz_up tdb2` |
| 메모리 부족·추론이 안 끝남 | sameAs 폭증 | LAB 7-4 진단 순서, 관문 검증 |
| 쿼리가 안 끝남 | 양끝 열린 경로식, OPTIONAL 곱 | 시작점 고정, 쿼리 시간 제한 |
| `git diff`가 매번 큼 | Turtle 직렬화 순서 | 정렬한 N-Triples로 비교 |
| 백업 파일에 그래프 구분 없음 | `text/turtle`로 내보냄 | `application/n-quads` 또는 `application/trig` |

## 8. 확인 문제

1. LAB 7-4에서 트리플이 n²에 가깝게 늘어난 이유를 02강 개념으로 설명하세요.
2. 스키마와 추론 결과를 다른 named graph에 두면 무엇이 쉬워지나요?
3. 에이전트가 쓴 쿼리가 30초 넘게 걸린다면 어디부터 확인하나요?

<details><summary>답</summary>

1. FunctionalProperty에 값이 n개라 모든 쌍이 sameAs(약 n²개)가 되고, sameAs 규칙이 각 개체의 속성을 서로에게 복제합니다. 고유 이름 가정이 없기 때문입니다.
2. 스키마를 바꾸거나 추론 규칙을 바꿨을 때 `graph/inferred`만 지우고 다시 계산할 수 있습니다. 원본 데이터는 건드리지 않습니다.
3. 경로식의 양끝이 열려 있는지(`?a p+ ?b`), OPTIONAL이 여러 개 곱해지는지, 결과 제한(LIMIT)이 있는지. 그다음 해당 관계를 미리 추론해 저장할지 결정합니다.

</details>
