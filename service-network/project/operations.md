# 운영 진단 — 증상에서 원인까지

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › 운영 진단

[28주 계획](../curriculum.md) · [환경 준비](../environment.md) · [평가](assessment.md) · [비교 프로젝트](capstone.md)

**한 줄 요약:** 증상을 보면 **바로 칠 명령 하나**로 어느 층의 문제인지 가릅니다. 표의 명령은 각 제품의 `~/netlab/env.sh`를 `source`한 상태 기준입니다. 상태 코드만 보지 말고 Envoy의 response flag, Kubernetes 자원의 condition, 프록시 동기화 상태를 함께 봅니다.

## 1. Envoy

| 증상 | 바로 칠 명령 | 정상이면 | 이상이면 원인 | 고치는 법 | 강의 |
| --- | --- | --- | --- | --- | --- |
| 404 | `access_log 3` | `flags=- details=via_upstream` → 앱이 만든 404 | `flags=NR details=route_not_found`: Host가 `domains`에 없거나 맞는 route 없음 | `domains`에 Host(`:포트` 포함) 추가, route 순서 확인 | [E-01](../envoy/lessons/01-static-proxy.md) |
| 503, 본문 `upstream connect error` | `access_log 3` · `curl -s 'localhost:9901/stats?filter=cx_connect_fail'` | `cx_connect_fail` 0 | `flags=UF`: backend 프로세스 없음·포트 틀림 | backend 기동, endpoint 주소 수정 | [E-01](../envoy/lessons/01-static-proxy.md) |
| 504, 본문 `upstream request timeout` | `access_log 3` · `stat 'upstream_rq_(per_try_)?timeout$'` | 값 변화 없음 | `flags=UT`: route `timeout` 초과 | 예산 조정 또는 backend 속도 개선 | [E-03](../envoy/lessons/03-timeout-retry.md) |
| 503인데 backend 로그에 같은 ID가 여러 번 | `grep -c 'rid=<ID>' v1.log` · `stat 'cluster\..*\.upstream_rq_retry'` | 1건 | `flags=URX`: retry 다 씀 | backend 원인 해결, retry를 한 층에서만 | [E-03](../envoy/lessons/03-timeout-retry.md) |
| 503이 `ms=0`으로 즉시 | `stat '_overflow$'` | 모두 0 | `flags=UO`: circuit breaker 한도 초과 | 실제 동시성에 맞게 `max_*` 조정 | [E-04](../envoy/lessons/04-protection.md) |
| 일부 요청만 계속 실패 | `curl -s localhost:9901/clusters` 의 `health_flags` 줄 | 모두 `healthy` | 고장 endpoint가 제외 안 됨 / `/failed_outlier_check`는 제외 중 | outlier detection 설정, `max_ejection_percent` 확인 | [E-04](../envoy/lessons/04-protection.md) |
| 설정 파일을 바꿨는데 그대로 | `stat 'listener_manager.lds.update_rejected'`, `stat 'lds.version_text'` | `version_text`가 새 버전 | `update_rejected` 증가: 잘못된 설정 거절 | `config_dump?resource=dynamic_listeners`의 `error_state` 보고 수정 | [E-05](../envoy/lessons/05-tls-xds.md) |
| curl exit 60 | `openssl s_client -connect 127.0.0.1:10443 -servername shop.local -CAfile tls/ca.crt -verify_return_error </dev/null` 의 `Verify return code` | `Verify return code: 0 (ok)` | CA 다름(`local issuer`) / 이름 불일치(`subject name`) | 올바른 `--cacert`, 인증서 SAN의 이름으로 접속 | [E-05](../envoy/lessons/05-tls-xds.md) |

## 2. Cilium Gateway API

| 증상 | 바로 칠 명령 | 정상이면 | 이상이면 원인 | 고치는 법 | 강의 |
| --- | --- | --- | --- | --- | --- |
| Gateway 주소가 없음 | `kubectl get gateway -A -o wide` | `PROGRAMMED True`, 주소 있음 | GatewayClass 미수락, Cilium Gateway API 꺼짐 | `kubectl get gatewayclass`, CRD 먼저 설치 후 operator 재시작 | [C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md) |
| 404 (route 없음) | `kubectl get httproute <이름> -o jsonpath='{.status.parents[*].conditions}'` | `Accepted True`, `ResolvedRefs True` | `Accepted False`: parentRef·hostname·allowedRoutes 불일치 | parentRef 이름·namespace, listener hostname 맞추기 | [C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md) |
| 503 (backend 없음) | `kubectl get endpointslice -l kubernetes.io/service-name=<svc>` | 주소와 `ready=true` | Service selector·포트 틀림, Pod 미준비 | selector·targetPort 수정 | [C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md) |
| 다른 namespace backend가 안 됨 | 위 jsonpath 명령 | `ResolvedRefs True` | `RefNotPermitted`: ReferenceGrant 없음 | 대상 namespace에 ReferenceGrant | [C-02](../cilium-gateway/lessons/02-routing-tls.md) |
| HTTPS 실패 | `kubectl get gateway -o jsonpath='{.items[*].status.listeners}'` · `curl -v --cacert ca.crt` | listener `Programmed True` | Secret 이름·namespace·형식 오류, 이름 불일치 | `kubernetes.io/tls` Secret, certificateRefs 수정 | [C-02](../cilium-gateway/lessons/02-routing-tls.md) |
| 요청이 사라짐 | `hubble observe --verdict DROPPED --last 20` | 출력 없음 | 정책이 막음(`policy-verdict`) | CiliumNetworkPolicy의 from/to·포트 수정 | [C-03](../cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) |
| L7 403 | `hubble observe --protocol http --last 20` | `FORWARDED` | L7 규칙에 없는 method/path | `rules.http` 목록 수정 | [C-03](../cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) |
| 전반적 이상 | `cilium status` · `cilium connectivity test` | 모두 OK | agent·operator·envoy DaemonSet 문제 | 해당 Pod 로그, 재설치 | [C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md) |

## 3. Istio

| 증상 | 바로 칠 명령 | 정상이면 | 이상이면 원인 | 고치는 법 | 강의 |
| --- | --- | --- | --- | --- | --- |
| 정책이 적용 안 됨 | `istioctl proxy-status` | 모두 `SYNCED` | `STALE`·`NOT SENT`: istiod 전달 실패, NACK | istiod 로그, `istioctl analyze -A` 오류 수정 | [I-01](../istio/lessons/01-sidecar-traffic.md) |
| Pod에 sidecar가 없음 | `kubectl get pod -n netlab -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.containers[*].name}{"\n"}{end}'` | `istio-proxy` 포함 | namespace label 없음, 라벨 전에 만든 Pod | `istio-injection=enabled` 후 `rollout restart` | [I-01](../istio/lessons/01-sidecar-traffic.md) |
| 503 `NR`·`UH` | `istioctl analyze -A` · `istioctl proxy-config endpoints <pod>.netlab` | 경고 없음, endpoint `HEALTHY` | subset 이름 오타(IST0101), label 불일치 | DestinationRule subset과 Pod label 맞추기 | [I-02](../istio/lessons/02-traffic-policy.md) |
| 지연·호출 증가 | `kubectl logs <pod> -c istio-proxy --tail=20` | 시도 1번 | VirtualService retry, 다른 층 retry 중첩 | retry 한 층으로, `perTryTimeout` 계산 | [I-02](../istio/lessons/02-traffic-policy.md) |
| mesh 밖 client가 연결 실패 | `kubectl get peerauthentication -A` | 의도한 모드 | `STRICT`: 평문 거부 | client를 mesh에 넣거나 해당 포트만 PERMISSIVE | [I-03](../istio/lessons/03-security-mtls-authz.md) |
| 정상 사용자가 403 `RBAC: access denied` | `istioctl x authz check <pod>.netlab` · `istioctl proxy-config secret <pod>.netlab` | ALLOW 규칙에 해당 principal | principal 오타, ServiceAccount 다름 | `cluster.local/ns/<ns>/sa/<sa>` 정확히 | [I-03](../istio/lessons/03-security-mtls-authz.md) |
| ambient에서 L7 정책 무시 | `istioctl ztunnel-config workloads` · `kubectl get gateway -n netlab` | workload `HBONE`, waypoint 있음 | waypoint 없음·`use-waypoint` label 없음 | `istioctl waypoint apply -n netlab --enroll-namespace` | [I-04](../istio/lessons/04-ambient-ztunnel-waypoint.md) |
| ambient L4 거부 | `kubectl -n istio-system logs ds/ztunnel --tail=20` | 연결 기록 | AuthorizationPolicy L4 DENY → connection reset | 정책 대상·포트 수정 | [I-04](../istio/lessons/04-ambient-ztunnel-waypoint.md) |

## 4. 공통 순서

| 단계 | 질문 | 증거 |
| --- | --- | --- |
| 1 | 응답을 받았나? | curl exit 코드 0 여부 ([basics 00](../basics/00-request-path.md)) |
| 2 | 누가 응답을 만들었나? | Envoy flag·`details`, 응답 본문 형식 |
| 3 | 선언이 받아들여졌나? | condition(`Accepted`, `Programmed`, `ResolvedRefs`), `update_rejected`, `proxy-status` |
| 4 | 실제 프록시 설정에 들어갔나? | `config_dump`, `istioctl proxy-config`, `cilium-dbg` |
| 5 | 대상이 살아 있나? | `/clusters` health_flags, EndpointSlice `ready` |
| 6 | 고친 뒤 같은 요청으로 회복했나? | 처음과 같은 명령 20건 + 거부되어야 할 요청도 여전히 거부 |

## 5. 사건 기록 양식

```text
날짜 / 제품·버전 / 클러스터·namespace:
증상 (명령과 출력 한 줄):
가설 A / 가설 B:
가른 증거 (명령과 출력):
원인:
고친 diff:
회복 확인 (같은 명령 20건, 거부 조건 유지):
```

---

[← Istio 심화 과제](../istio/labs/README.md) · [서비스 네트워킹](../README.md) · [다음: 평가 →](assessment.md)
