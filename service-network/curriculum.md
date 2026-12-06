# 28주 통합 커리큘럼

[전체 지도](../STUDY_GUIDE.md) › [서비스 네트워킹](README.md) › 28주 계획

[학습 순서](learning-path.md) · [환경 준비](environment.md) · [운영 진단](project/operations.md) · [평가](project/assessment.md)

**한 줄 요약:** 한 주에 **강의 하나 읽기 → 그 강의 LAB 실행 → 결과 기록**을 반복합니다. 주당 12시간(읽기 3h · 실습 6h · 기록 3h), basics 2주 + Envoy 6주 + Cilium 8주 + Istio 10주 + 프로젝트 2주 = **28주·336시간**입니다. 표의 "끝났다는 증거"를 갖추면 다음 주로 넘어가도 됩니다.

## 1. 전체 흐름

**그림 0-1. 논리 구조: 28주 학습 흐름**

```mermaid
flowchart LR
    B["basics 1~2주"] --> E["Envoy 3~8주"]
    E --> C["Cilium 9~16주"]
    C --> I["Istio 17~26주"]
    I --> P["프로젝트 27~28주"]
```

## 2. 주차 표

### basics (1~2주)

| 주 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| 1 | [00 요청 한 번의 여행](basics/00-request-path.md) | LAB 0-1~0-4: 실습 CA, 단계별 실패 재현, SNI와 Host | curl exit 6·7·60·22·28을 각각 만든 출력과 원인 한 줄씩 |
| 2 | [01 Kubernetes·Gateway API](basics/01-kubernetes-gateway-api.md) · [02 신원·mTLS](basics/02-identity-mtls.md) · [03 Request](basics/03-request-control.md) · [04 Response](basics/04-response-control.md) | GatewayClass → Gateway → HTTPRoute → Service 참조 그림 | 요청 하나에 대해 "누가 받아서 무엇을 보고 어디로 보내나" 표 |

### Envoy (3~8주)

| 주 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| 3 | [E-01 정적 프록시](envoy/lessons/01-static-proxy.md) | LAB 1-1~1-5 | access log에서 `NR` 404와 앱 404, `UF` 503 구분 |
| 4 | [E-02 라우팅](envoy/lessons/02-routing.md) | LAB 2-1~2-5 + [E-L1](envoy/labs/README.md#e-l1--내-설정으로-정상-경로와-사건-두-개) | 1,000건 가중치 건수, `my-01.yaml` diff와 통과 출력 |
| 5 | [E-03 timeout·retry](envoy/lessons/03-timeout-retry.md) | LAB 3-1~3-4 | 504 `UT` 1초, 요청 20건 → backend 60건 |
| 6 | [E-04 과부하 보호](envoy/lessons/04-protection.md) | LAB 4-1~4-4 + [E-L2](envoy/labs/README.md#e-l2--시간-예산재시도보호) | `UO` 건수와 overflow 통계, `failed_outlier_check` |
| 7 | [E-05 TLS·동적 설정](envoy/lessons/05-tls-xds.md) 1~5-1 | LAB 5-1 + [E-L3](envoy/labs/README.md#e-l3--tls와-xds) TLS | 301 리다이렉트, mTLS 없이 거부·있으면 200 |
| 8 | [E-05](envoy/lessons/05-tls-xds.md) 5-2~7 | LAB 5-2~5-4 + E-L3 xDS | `update_rejected` 증가 후 이전 응답 유지, 회복 |

### Cilium Gateway API (9~16주) — [세부 계획](cilium-gateway/curriculum.md)의 C01~C08

| 주 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| 9 | [C-01](cilium-gateway/lessons/01-gateway-api-first-route.md) 1~4절 | LAB 1-1~1-3 | `cilium status` OK, `gatewayclass cilium` ACCEPTED True |
| 10 | [C-01](cilium-gateway/lessons/01-gateway-api-first-route.md) 5~7절 | LAB 1-4~1-7 | 밖에서 20건, route 미연결 404와 backend 없음 503의 status 차이 |
| 11 | [C-02](cilium-gateway/lessons/02-routing-tls.md) 1~4절 | LAB 2-1~2-2 | 100건 중 v2 건수, header 분기 결과 |
| 12 | [C-02](cilium-gateway/lessons/02-routing-tls.md) 5~7절 | LAB 2-3~2-6 | curl exit 0/60, `ResolvedRefs` False → True |
| 13 | C-01·C-02 복습 | [C-L1](cilium-gateway/labs/README.md#c-l1--설치와-정상-경로) + [C-L2](cilium-gateway/labs/README.md#c-l2--라우팅과-tls) | 두 번째 listener, 카나리 비율 변경, 인증서 교체 |
| 14 | [C-03](cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) 1~4절 | LAB 3-1~3-4 | `hubble observe`의 FORWARDED·DROPPED, L7 403 |
| 15 | [C-03](cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) 5~7절 | LAB 3-5 + [C-L3](cilium-gateway/labs/README.md#c-l3--경계와-진단) | 사건 두 개의 4단계 추적 기록 |
| 16 | [운영 진단](project/operations.md#2-cilium-gateway-api) Cilium 행 | 클러스터를 지우고 기록만 보고 다시 만들기 | 새 클러스터에서 같은 정상 결과 |

### Istio (17~26주) — [세부 계획](istio/curriculum.md)의 I01~I10

| 주 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| 17 | [I-01](istio/lessons/01-sidecar-traffic.md) 1~4절 | LAB 1-0~1-2 | 파드 `1/1` → `2/2` |
| 18 | [I-01](istio/lessons/01-sidecar-traffic.md) 5~7절 | LAB 1-3~1-6 | `proxy-status` SYNCED, 밖에서 20건 |
| 19 | [I-02](istio/lessons/02-traffic-policy.md) 1~4절 | LAB 2-1~2-2 | v1/v2 건수, `istioctl analyze` IST0101 |
| 20 | [I-02](istio/lessons/02-traffic-policy.md) 5~7절 | LAB 2-3~2-6 | client 1건당 upstream 시도 수, 장애 주입 비율 |
| 21 | I-01·I-02 복습 | [I-L1](istio/labs/README.md#i-l1--mesh-전후와-진입) + [I-L2](istio/labs/README.md#i-l2--분배와-실패-처리) | mesh 전후 비교 표, retry 예측과 실측 |
| 22 | [I-03](istio/lessons/03-security-mtls-authz.md) 1~4절 | LAB 3-1~3-2 | SPIFFE ID, STRICT 후 mesh 밖 요청 실패 |
| 23 | [I-03](istio/lessons/03-security-mtls-authz.md) 5~7절 | LAB 3-3~3-5 + [I-L3](istio/labs/README.md#i-l3--보안) | 허용/거부 행렬, principal 오타 복구 |
| 24 | [I-04](istio/lessons/04-ambient-ztunnel-waypoint.md) 1~4절 | LAB 4-1~4-3 | 파드 재시작 0, L4 거부 시 reset |
| 25 | [I-04](istio/lessons/04-ambient-ztunnel-waypoint.md) 5~7절 | LAB 4-4~4-6 + [I-L4](istio/labs/README.md#i-l4--ambient) | waypoint 전후 L7 정책 결과 |
| 26 | [운영 진단](project/operations.md#3-istio) Istio 행 | 클러스터 재생성, 버전 올리기 연습 | 새 클러스터에서 정상·거부 결과가 같음 |

### 프로젝트 (27~28주)

| 주 | 읽을 문서 | 할 일 | 끝났다는 증거 |
| --- | --- | --- | --- |
| 27 | [비교 프로젝트](project/capstone.md) | 같은 요구(카나리 90:10, timeout 1초, /private 거부)를 Envoy·Cilium·Istio로 구현 | 제품별 설정 파일과 같은 입력의 결과 표 |
| 28 | [평가](project/assessment.md) · [운영 진단](project/operations.md) | 제품마다 사건 두 개 복구, 선택 이유 발표 | 사건 기록 6개, 채택·포기 이유 한 장 |

선택 과정: [프록시 확장 X00~X06](extensions/README.md)은 Envoy 8주 뒤 또는 Istio 26주 뒤에 12~24시간 추가로 합니다.

## 3. 다음 단계로 넘어가도 되는지 확인

| 넘어갈 단계 | 확인 명령 | 이렇게 나오면 통과 |
| --- | --- | --- |
| basics → Envoy | `curl -sS --resolve shop.local:18443:127.0.0.1 https://shop.local:18443/; echo $?` (LAB 0-2 서버 실행 중) | exit 60이 나오고, 왜 60인지와 고치는 옵션(`--cacert`)을 말할 수 있음 |
| Envoy → Cilium | `cd ~/netlab && source env.sh && envoy_up 01-static.yaml && curl -s -o /dev/null -H 'Host: x' localhost:10000/; access_log 1` | `flags=NR`이 무슨 뜻이고 어디를 고칠지 말할 수 있음 |
| Envoy → Cilium | `stat 'cluster.app_v1.upstream_rq_retry$'` (E-03 LAB 후) | retry 수와 backend 로그 건수의 관계를 설명 |
| Cilium → Istio | `kubectl get gateway,httproute -A -o wide` (C-01 LAB 후) | `PROGRAMMED True`, route의 부모 연결 상태를 읽음 |
| Istio → 프로젝트 | `istioctl proxy-status` · `istioctl analyze -A` (I-03 LAB 후) | 모두 `SYNCED`, 경고 없음. STRICT·AuthorizationPolicy의 허용/거부 행렬 설명 |

Cilium을 건너뛰고 Istio로 가도 됩니다. 그때도 Envoy → Cilium 줄의 확인은 통과한 상태여야 합니다.

---

[← 학습 순서](learning-path.md) · [서비스 네트워킹](README.md) · [다음: 환경 준비 →](environment.md)
