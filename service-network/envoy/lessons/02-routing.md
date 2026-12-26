# E-02. 라우팅 딥다이브 — 가중치 · header 분기 · 경로 바꾸기 · 직접 응답

[← E-01 정적 프록시](01-static-proxy.md) · [학습 순서](../../learning-path.md) · [다음: E-03 timeout·retry →](03-timeout-retry.md)

[Route 설정 API](https://www.envoyproxy.io/docs/envoy/v1.40.2/api-v3/config/route/v3/route_components.proto) · [traffic shifting](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/http/http_conn_man/traffic_splitting) · [header 조작](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/http/http_conn_man/headers)

새 버전으로 요청의 10%만 보내면서 테스트 요청은 항상 새 버전에서 처리하려고 합니다. Envoy가 요청의 헤더를 먼저 확인하고 나머지 요청을 비율에 따라 나누도록 규칙을 정합니다.

이 강의를 마치면:

- `match`(prefix·path·header)와 `action`(cluster·weighted_clusters·direct_response)을 조합합니다.
- 90:10 가중치를 1,000건으로 확인하고, 건수가 정확히 900:100이 아닌 이유를 설명합니다.
- 요청 header 추가는 backend가, 응답 header 추가는 client가 본다는 것을 실제 값으로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| match | 안내판의 조건 | 요청의 경로와 헤더 등을 확인해 이 규칙을 적용할지 결정하는 조건 |
| weighted_clusters | 추첨 상자 | 여러 서버 그룹 중 하나를 요청마다 정해 둔 가중치에 따라 고르는 설정 |
| header 분기 | VIP 전용 통로 | 예를 들어 `x-canary: true`가 붙은 요청만 새 버전으로 보내는 규칙 |
| prefix_rewrite | 주소 고쳐 쓰기 | `/api/headers` → `/headers`로 바꿔 backend에 전달 |
| direct_response | 문 앞 안내문 | backend에 안 보내고 Envoy가 바로 응답 |
| request_headers_to_add | 들어가는 편지에 메모 붙이기 | backend가 받는 요청에 header 추가 |
| response_headers_to_add | 나가는 답장에 메모 붙이기 | client가 받는 응답에 header 추가 |

## 2. 구조

**그림 2-1. 논리 구조: route 일치 순서**

```mermaid
flowchart TB
    R["요청 Host: shop.local"] --> M1{"x-canary: true?"}
    M1 -->|예| V2["app_v2<br/>+ 응답 x-route: canary-header"]
    M1 -->|아니오| M2{"prefix /api/?"}
    M2 -->|예| V1R["app_v1, 경로 /api/ → /<br/>+ 요청 x-from-envoy: yes"]
    M2 -->|아니오| M3{"path /maintenance?"}
    M3 -->|예| D["Envoy가 503 '점검 중입니다'"]
    M3 -->|아니오| W["weighted: app_v1 90 / app_v2 10<br/>+ 응답 x-route: weighted"]
```

**그림 2-2. 물리 구조: 같은 호스트에서 v1·v2로 나뉘는 연결**

```mermaid
flowchart TB
    CURL["curl (같은 호스트)"]
    subgraph HOST["LAB 호스트 (Ubuntu · Amazon Linux)"]
        subgraph CT["Docker 컨테이너 envoy-lab (--network host)"]
            ENV["envoy 프로세스<br/>listener :10000 · route 표"]
            ADMIN["admin :9901"]
        end
        CFG[("02-routing.yaml<br/>-v $PWD:/lab")]
        V1["backend.py v1<br/>:18081"]
        V2["backend.py v2<br/>:18082"]
    end
    CURL -->|"HTTP :10000"| ENV
    ENV -->|"읽기"| CFG
    ENV -->|"HTTP 127.0.0.1:18081"| V1
    ENV -->|"HTTP 127.0.0.1:18082"| V2
    CURL -.->|"stats · clusters 조회"| ADMIN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ENV,ADMIN,V1,V2 proc
    class CFG store
    class CURL ext
```

`02-routing.yaml`의 route 순서가 위 그림 순서와 같습니다.

```yaml
routes:
- match: { prefix: "/", headers: [ { name: x-canary, string_match: { exact: "true" } } ] }
  route: { cluster: app_v2 }
  response_headers_to_add: [ { header: { key: x-route, value: canary-header } } ]
- match: { prefix: "/api/" }
  route: { cluster: app_v1, prefix_rewrite: "/" }
  request_headers_to_add: [ { header: { key: x-from-envoy, value: "yes" } } ]
- match: { path: "/maintenance" }
  direct_response: { status: 503, body: { inline_string: "점검 중입니다\n" } }
- match: { prefix: "/" }
  route:
    weighted_clusters:
      clusters:
      - { name: app_v1, weight: 90 }
      - { name: app_v2, weight: 10 }
  response_headers_to_add: [ { header: { key: x-route, value: weighted } } ]
```

## 3. 동작 흐름

**그림 2-3. 동작 흐름: route 일치, 경로 바꾸기, 가중치 선택**

```mermaid
sequenceDiagram
    autonumber
    participant C as client
    participant H as HCM
    participant B1 as v1
    participant B2 as v2
    C->>H: GET /api/headers
    H->>H: route 2 매치 → 경로를 /headers로, x-from-envoy 추가
    H->>B1: GET /headers (x-envoy-original-path: /api/headers)
    B1-->>C: 200 (받은 header 목록)
    C->>H: GET /version
    H->>H: route 4 매치 → 난수로 v1(90) / v2(10) 선택
    H->>B2: GET /version (10% 확률)
    B2-->>H: 200
    H-->>C: 200 + x-route: weighted
```

- 가중치 선택은 **요청마다 독립적인 추첨**입니다. 1,000건이면 v2가 대략 100건 안팎, 정확히 100건은 아닙니다.
- rewrite 후 backend는 바뀐 경로만 봅니다. 원래 경로는 `x-envoy-original-path` header로 전달됩니다.

## 4. 기능 한눈에

| 기능 | 설정 |
| --- | --- |
| 경로 앞부분 / 정확히 / 정규식 | `prefix`, `path`, `safe_regex` |
| header·query 조건 | `headers: [{name, string_match}]`, `query_parameters` |
| 카나리 | `weighted_clusters` |
| 경로 바꾸기 | `prefix_rewrite`, `regex_rewrite` |
| Host 바꾸기 | `host_rewrite_literal`, `auto_host_rewrite` |
| 리다이렉트 | `redirect: { https_redirect: true }` |
| 직접 응답 | `direct_response: { status, body }` |
| header 추가·삭제 | `request_headers_to_add/remove`, `response_headers_to_add/remove` (route·virtual host·route_config 단위) |
| 트래픽 복제 | `request_mirror_policies` (응답은 버림) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　호스트와 경로 조건 → 선택된 라우트와 백엔드

1. **Skydive에 요청** “이 실습에서 ‘호스트와 경로 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 90:10 가중치를 1,000건으로 세기’입니다.
3. **결과 확인** **선택된 라우트와 백엔드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 90:10으로 설정하고 100건 보냈더니 v2가 6건입니다. 설정이 잘못됐나요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[E-01](01-static-proxy.md#5-lab)의 준비가 끝난 상태에서 시작합니다.

```bash
cd ~/netlab && source env.sh && backends_up
envoy_check 02-routing.yaml && envoy_up 02-routing.yaml
```

### LAB 2-1. 90:10 가중치를 1,000건으로 세기

```bash
for i in $(seq 1000); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
```

출력 예시(약 30초, 실행마다 숫자가 바뀜):

```text
    892 v1
    108 v2
```

다시 돌리면 숫자가 조금씩 바뀝니다. 1,000번 동전 던지기와 같아서 v2가 80~120건 사이면 정상 범위입니다. 20건만 보내면 v2가 0건일 수도 있으니 카나리 판단에 너무 적은 표본을 쓰지 않습니다.

### LAB 2-2. header로 v2만 고르기

```bash
for i in $(seq 5); do curl -s -H 'Host: shop.local' -H 'x-canary: true' localhost:10000/version | jq -r .version; done | sort | uniq -c
curl -si -H 'Host: shop.local' -H 'x-canary: true' localhost:10000/version | grep -i -E '^(x-route|x-backend)'
curl -si -H 'Host: shop.local' localhost:10000/version | grep -i '^x-route'
```

예상 출력:

<!-- lab: expect -->
```text
      5 v2
x-backend: v2
x-route: canary-header
x-route: weighted
```

`x-backend`는 앱이 붙인 header, `x-route`는 Envoy가 응답에 붙인 header입니다. 어느 route를 탔는지 client 쪽에서 바로 보입니다.

### LAB 2-3. 경로 rewrite와 요청 header 추가

```bash
curl -s -H 'Host: shop.local' localhost:10000/api/headers | jq -c '.headers'
tail -1 v1.log
```

예상 출력:

<!-- lab: expect -->
```text
{"host":"shop.local","user-agent":"curl/8.5.0","accept":"*/*","x-forwarded-proto":"http","x-request-id":"fc5bf700-b353-405b-a1b7-5098b66e2030","x-envoy-expected-rq-timeout-ms":"15000","x-from-envoy":"yes","x-envoy-original-path":"/api/headers"}
08:25:50 v1 /headers rid=fc5bf700-b353-405b-a1b7-5098b66e2030
```

- backend 로그의 경로는 `/headers`입니다. client가 보낸 `/api/headers`는 `x-envoy-original-path`에만 남았습니다.
- `x-from-envoy: yes`는 backend만 봅니다. client 응답 header에는 없습니다.
- `x-envoy-expected-rq-timeout-ms: 15000`은 route timeout 기본값(15초)입니다. E-03에서 바꿉니다.

### LAB 2-4. 점검 응답

```bash
curl -si -H 'Host: shop.local' localhost:10000/maintenance | sed -n '1p;$p'
access_log 1
```

예상 출력:

<!-- lab: expect -->
```text
HTTP/1.1 503 Service Unavailable
점검 중입니다
shop.local /maintenance code=503 flags=- details=direct_response upstream=- rid=6b198705-2328-4e94-a90f-3e09e9871dba ms=0
```

`details=direct_response`, `upstream=-`: backend에 가지 않았습니다.

### LAB 2-5. 사건 — route 순서를 바꾸면

`02-routing.yaml`에서 마지막 weighted route 블록(`- match: { prefix: "/" }` 부터 `x-route: weighted`까지 6줄)을 잘라 `routes:` 바로 아래, 맨 위로 옮깁니다.

```bash
cp 02-routing.yaml 02-routing.bak
python3 - <<'EOF'
y = open('02-routing.yaml').read()
start = y.index('              - match: { prefix: "/" }\n                route:\n                  weighted_clusters')
end = y.index('value: weighted } } ]\n', start) + len('value: weighted } } ]\n')
block = y[start:end]; y = y[:start] + y[end:]
y = y.replace('              routes:\n', '              routes:\n' + block, 1)
open('02-routing.yaml', 'w').write(y)
EOF
envoy_up 02-routing.yaml
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/maintenance
for i in $(seq 20); do curl -s -H 'Host: shop.local' -H 'x-canary: true' localhost:10000/version | jq -r .version; done | sort | uniq -c
mv 02-routing.bak 02-routing.yaml && envoy_up 02-routing.yaml
```

예상: `/maintenance`가 503이 아니라 backend의 404가 되고, `x-canary: true`를 줘도 대부분 v1으로 갑니다. 첫 route `prefix: /`가 모든 요청을 가져가서 아래 규칙이 쓰이지 않습니다. 원복 후 다시 LAB 2-2를 실행해 5건 모두 v2인지 확인합니다.

### 정리

```bash
envoy_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 가중치는 요청 단위 추첨 | 같은 사용자가 v1·v2를 오감 | 사용자 고정이 필요하면 header/cookie 분기나 hash 기반 LB |
| 작은 표본 | 20건에서 10%는 0~5건까지 흔들림 | 수백~수천 건으로 판단 |
| 첫 매치만 사용 | 넓은 규칙이 위에 있으면 아래가 무시됨 | 좁은 규칙 위로, 변경 후 route별 요청 확인 |
| `prefix_rewrite` 경계 | `prefix: /api` + rewrite `/`는 `/apiv2`도 걸림 | prefix 끝에 `/`를 붙이거나 `path_separated_prefix` 사용 |
| client가 보낸 `x-canary`를 그대로 믿음 | 외부 사용자가 v2를 고를 수 있음 | 외부 진입점에서 해당 header 제거 후 내부에서만 부여 |
| 미러링 | 복제 요청의 응답은 버리지만 쓰기 요청은 실제로 실행됨 | GET이나 테스트 환경에서만 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 카나리 비율이 0% | weighted route보다 위에 다른 `prefix: /` route가 있나 |
| header 분기가 안 됨 | header 이름 대소문자는 무시되지만 값은 정확히 비교, 공백 |
| backend가 404 | rewrite 결과 경로를 backend 로그로 확인 |
| 응답 header가 안 보임 | `response_headers_to_add`를 다른 route에 넣지 않았나 (`curl -si`로 확인) |
| 직접 응답 대신 backend 응답 | route 순서, `path`(정확히)와 `prefix` 혼동 |

## 확인 문제

1. 90:10으로 설정하고 100건 보냈더니 v2가 6건입니다. 설정이 잘못됐나요?
2. `request_headers_to_add`로 넣은 header를 client가 볼 수 있나요?
3. 외부에 열린 Envoy에서 `x-canary` header 분기를 쓸 때 주의할 점은?

<details><summary>답 보기</summary>

1. 아닐 가능성이 큽니다. 100건에서 10%의 자연스러운 흔들림 범위입니다. 1,000건 이상으로 다시 셉니다.
2. 아닙니다. 요청 header는 backend로 가는 방향입니다. client에게 보이려면 `response_headers_to_add`를 씁니다.
3. 외부 사용자가 header를 직접 넣어 v2로 갈 수 있습니다. 진입점에서 `request_headers_to_remove`로 지우고 내부 규칙으로만 붙입니다.

</details>

---

[← E-01 정적 프록시](01-static-proxy.md) · [학습 순서](../../learning-path.md) · [다음: E-03 timeout·retry →](03-timeout-retry.md)
