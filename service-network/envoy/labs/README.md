# Envoy 심화 과제 — 강의 설정을 내 손으로 바꿔 보기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 요청이 프록시를 거쳐 어느 서버까지 도달했는지 응답과 로그로 확인합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 요청의 상태 코드, 프록시 접근 로그와 대상 서버 기록을 연결합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[전체 지도](../../../STUDY_GUIDE.md) › [서비스 네트워킹](../../README.md) › [Envoy](../README.md) › 심화 과제

[주차 계획](../curriculum.md) · [환경](../README.md#4-실습-환경-준비) · [운영 진단](../../project/operations.md)

강의 LAB은 준비된 설정으로 결과를 확인했습니다. 여기서는 **설정을 직접 고치고, 고친 결과를 명령으로 증명**합니다. 모든 과제는 `~/netlab`에서 `source env.sh && backends_up` 상태로 시작합니다. 강의 LAB을 먼저 끝냅니다: [E-01](../lessons/01-static-proxy.md#5-lab) · [E-02](../lessons/02-routing.md#5-lab) · [E-03](../lessons/03-timeout-retry.md#5-lab) · [E-04](../lessons/04-protection.md#5-lab) · [E-05](../lessons/05-tls-xds.md#5-lab).

| 과제 | 시작 설정 | 만드는 것 | 시간 |
| --- | --- | --- | --- |
| E-L1 | `01-static.yaml` | 두 번째 사이트, `/v2/` 경로, 카나리 | 1~2주 |
| E-L2 | `03-timeout-retry.yaml`, `04-protection.yaml` | 서비스별 시간 예산, retry 제한, 3대 풀 | 2주 |
| E-L3 | `05-tls.yaml`, `05-xds-bootstrap.yaml` | HTTPS 리다이렉트, mTLS, xDS로 endpoint 교체 | 2주 |

## E-L1 — 내 설정으로 정상 경로와 사건 두 개

**목표:** `01-static.yaml`을 복사해 `my-01.yaml`을 만들고 아래 4가지를 넣습니다.

| 번호 | 바꿀 것 | 힌트 |
| --- | --- | --- |
| 1 | virtual host `admin.local` 추가: 모든 요청을 `app_v2`로 | `virtual_hosts`에 항목 추가, cluster `app_v2` 정의([02-routing.yaml](02-routing.yaml) 참고) |
| 2 | `shop.local`에서 `/v2/`로 시작하면 `app_v2`로, 경로 앞 `/v2`는 떼고 | `prefix: "/v2/"` + `prefix_rewrite: "/"`, `/` route보다 위에 |
| 3 | `shop.local` 나머지는 v1 80 : v2 20 | `weighted_clusters` |
| 4 | 응답 header `x-served-by: <cluster 이름>` | `response_headers_to_add` 값에 `%UPSTREAM_CLUSTER%` |

```bash
cp 01-static.yaml my-01.yaml   # 편집기로 위 4가지 추가
envoy_check my-01.yaml && envoy_up my-01.yaml
curl -s -H 'Host: admin.local' localhost:10000/version | jq -r .version
curl -s -H 'Host: shop.local' localhost:10000/v2/version | jq -r .version
curl -si -H 'Host: shop.local' localhost:10000/version | grep -i x-served-by
for i in $(seq 500); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
```

**통과 기준:**

```text
v2
v2
x-served-by: app_v1        (또는 app_v2)
    400 v1                 (대략 370~430)
    100 v2
```

**사건 A (route):** `/v2/` route를 `/` route 아래로 옮기고 다시 실행합니다. `/v2/version`이 v1의 404가 되는 것을 `access_log`의 `details=via_upstream`, `upstream=127.0.0.1:18081`로 증명합니다. 원래 순서로 되돌리고 통과 기준을 다시 확인합니다.

**사건 B (endpoint):** `pkill -f 'backend.py --name v2'` 후 `admin.local` 요청이 503 `UF`인지, `shop.local` 카나리에서 20%만 실패하는지 셉니다. `backends_up`으로 복구합니다.

```bash
pkill -f 'backend.py --name v2'
for i in $(seq 100); do curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/version; done | sort | uniq -c
access_log 3 | grep -c 'flags=UF'
backends_up
```

**기록:** 설정 diff(`diff 01-static.yaml my-01.yaml`), 통과 출력, 사건 두 개의 flag와 원인 한 줄씩.

## E-L2 — 시간 예산·재시도·보호

**목표:** "결제 API는 2초 안에 답하거나 실패, 조회 API는 retry 허용, 동시 요청은 5개까지"를 설정으로 표현합니다.

| 번호 | 바꿀 것 | 통과 기준 |
| --- | --- | --- |
| 1 | `/pay/` → `app_v1`, `timeout: 2s`, retry 없음, 경로 앞 `/pay` 제거 | `/pay/delay/3000` → 약 2초에 504 `UT`, backend 로그 1건 |
| 2 | `/read/` → `app_pool`, `retry_on: 5xx,reset`, `num_retries: 2`, `retry_host_predicate: previous_hosts` | v2만 `sick`일 때 `/read/version` 20건 모두 200 |
| 3 | `app_pool` endpoint 3개(18081·18082·18083) | 18083에 `python3 backend.py --name v3 --port 18083 &` |
| 4 | `app_pool` circuit breaker `max_requests: 5`, `max_pending_requests: 0` | 동시 20개 중 200이 5개 근처, 나머지 503 `UO` |
| 5 | outlier `consecutive_5xx: 2`, `max_ejection_percent: 34` | 한 대 sick → 그 한 대만 `failed_outlier_check` |

```bash
cp 04-protection.yaml my-02.yaml   # 위 1~5를 추가
python3 backend.py --name v3 --port 18083 > v3.log 2>&1 &
envoy_check my-02.yaml && envoy_up my-02.yaml

curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' -H 'Host: shop.local' -H 'x-request-id: pay-1' localhost:10000/pay/delay/3000
grep -c 'rid=pay-1' v1.log                                   # 1

curl -s localhost:18082/admin/sick >/dev/null
for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/read/version; done | sort | uniq -c
curl -s localhost:9901/clusters | grep -E 'app_pool::.*health_flags'
stat 'cluster.app_pool.upstream_rq_retry(_success)?$'
curl -s localhost:18082/admin/heal >/dev/null

seq 20 | xargs -P 20 -I{} curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/read/delay/1000 | sort | uniq -c
```

**통과 기준:**

```text
504 2.00...s
1
     20 200
app_pool::127.0.0.1:18081::health_flags::healthy
app_pool::127.0.0.1:18082::health_flags::/failed_outlier_check
app_pool::127.0.0.1:18083::health_flags::healthy
cluster.app_pool.upstream_rq_retry: 2        (값은 제외 전 실패 수에 따라 1~3)
cluster.app_pool.upstream_rq_retry_success: 2
      5 200                                  (4~6)
     15 503
```

**설명할 것:** retry 덕분에 client는 20건 모두 성공했지만 backend 호출은 몇 건이었나(`stat cluster.app_pool.upstream_rq_total`)? `previous_hosts`가 없으면 같은 아픈 서버로 다시 갈 확률은?

**원복:** `pkill -f 'backend.py --name v3'`, `envoy_down`.

## E-L3 — TLS와 xDS

**목표 1 (TLS):** `05-tls.yaml`을 복사해 `my-03.yaml`을 만듭니다.

| 번호 | 바꿀 것 | 통과 기준 |
| --- | --- | --- |
| 1 | 평문 listener :10000 추가, 모든 요청을 `https`로 301 리다이렉트 | `curl -sI -H 'Host: shop.local' localhost:10000/version` → `301`, `location: https://shop.local/version` |
| 2 | TLS listener에 client 인증서 요구(mTLS) | 인증서 없이 → curl exit 56 또는 35, client 인증서로 → 200 |

```bash
cd ~/netlab/tls
openssl req -newkey rsa:2048 -nodes -keyout client.key -out client.csr -subj "/CN=allow-client"
openssl x509 -req -in client.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client.crt -days 30
chmod 644 client.key && cd ..
# my-03.yaml: DownstreamTlsContext에
#   require_client_certificate: true
#   common_tls_context.validation_context.trusted_ca.filename: /lab/tls/ca.crt
envoy_check my-03.yaml && envoy_up my-03.yaml
curl -sI -H 'Host: shop.local' localhost:10000/version | sed -n '1p;/^location/Ip'
curl -sS --cacert tls/ca.crt --resolve shop.local:10443:127.0.0.1 https://shop.local:10443/version; echo "exit=$?"
curl -sS --cacert tls/ca.crt --cert tls/client.crt --key tls/client.key \
  --resolve shop.local:10443:127.0.0.1 https://shop.local:10443/version | jq -r .version
```

**통과 기준:**

```text
HTTP/1.1 301 Moved Permanently
location: https://shop.local/version
curl: (56) ... alert certificate required      (OpenSSL 버전에 따라 exit 35)
exit=56
v1
```

**목표 2 (xDS):** `05-xds-bootstrap.yaml`에 EDS를 더해 endpoint만 파일로 바꿉니다.

| 번호 | 바꿀 것 | 통과 기준 |
| --- | --- | --- |
| 1 | `xds/cds.yaml`의 `app_v1`을 `type: EDS` + `eds_cluster_config.eds_config.path_config_source: /lab/xds/eds.yaml`로 | `stat cluster_manager.cds.update_success` 증가 |
| 2 | `xds/eds.yaml`에 `ClusterLoadAssignment` (endpoint 18081) | `/version` → v1 |
| 3 | `eds.yaml`의 포트를 18082로 바꿔 `mv`로 교체 | 재시작 없이 `/version` → v2, `/clusters`의 주소 변경 |
| 4 | 존재하지 않는 필드를 넣어 교체 | `cluster.app_v1.update_rejected` 증가, 응답은 이전 endpoint |

```bash
stat 'cluster_manager.cds.update_(success|rejected)$'
stat 'cluster.app_v1.update_(success|rejected)$'
curl -s localhost:9901/clusters | grep -E '^app_v1::.*::cx_active'
curl -s localhost:10000/version | jq -r .version
```

**기록:** 각 단계의 통계 전후 값, 거절 때 `docker logs envoy-lab | grep rejected` 한 줄, 회복 확인.

---

[← E-05 TLS·동적 설정](../lessons/05-tls-xds.md) · [학습 순서](../../learning-path.md) · [다음: Cilium Gateway API →](../../cilium-gateway/README.md)
