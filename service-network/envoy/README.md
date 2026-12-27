# Envoy — 요청을 받아 규칙대로 넘겨 주는 프록시

<!-- reading:start -->

<a id="read"></a>

## 응답만 보고 프록시를 통과했는지 알 수 있을까?

**Can the response prove a request went through the proxy?**

**해설 / Reading**　입문 / Intro

같은 서버에 직접 접속해도 대리 서버인 프록시를 거쳐도 같은 상품 목록이 돌아옵니다. 본문만으로는 경로를 구별할 수 없습니다.

A direct request and a proxied request can return identical product lists. The body cannot prove the route.

프록시와 앱 기록에서 같은 요청 번호를 찾아보세요. 재시도가 있었다면 고객 요청 하나에 앱 기록이 두 개일 수도 있습니다.

Match the request ID across proxy and app logs. A retry can produce two backend attempts for one client request.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

시간 제한과 재시도를 바꿔 요청 한 건이 백엔드에 도착한 횟수를 확인한다.

Change timeouts and retries and count backend attempts.

[과제 자료 / Exercise material](lessons/03-timeout-retry.md) · [원리 더 읽기 / Further reading](lessons/01-static-proxy.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Envoy

[강의 E-01](lessons/01-static-proxy.md) · [주차 계획](curriculum.md) · [심화 과제](labs/README.md) · [운영 진단](../project/operations.md)

**한 줄 요약:** Envoy는 **요청을 받아(listener) 규칙표를 보고(route) 서버 묶음(cluster) 중 한 대로 넘기는 중계소**입니다. Cilium Gateway와 Istio도 내부에서 Envoy를 쓰기 때문에, 여기서 배운 읽는 법이 뒤의 두 제품에서 그대로 쓰입니다. **6주·72시간**.

## 1. Envoy가 하는 일

| 하는 일 | 쉬운 말 | 배우는 강의 |
| --- | --- | --- |
| 라우팅 | Host·경로·header를 보고 목적지 고르기 | [E-01](lessons/01-static-proxy.md), [E-02](lessons/02-routing.md) |
| 트래픽 나누기 | v1 90%, v2 10% 같은 카나리 | [E-02](lessons/02-routing.md) |
| 시간·재시도 관리 | 얼마나 기다리고 몇 번 다시 해 볼지 | [E-03](lessons/03-timeout-retry.md) |
| 과부하 보호 | 동시 요청 수 제한, 고장 난 서버 잠시 빼기 | [E-04](lessons/04-protection.md) |
| 암호화 | 인증서로 TLS 종료 | [E-05](lessons/05-tls-xds.md) |
| 실행 중 설정 교체 | 재시작 없이 규칙표 바꾸기(xDS) | [E-05](lessons/05-tls-xds.md) |
| 관측 | 요청마다 로그, 통계, 실제 설정 조회 | 모든 강의의 admin(:9901) |

## 2. 구조

**그림 0-1. 논리 구조: Envoy 안 Listener·route·cluster와 xDS 공급자**

```mermaid
flowchart LR
    C["client"] --> L["Listener :10000"]
    subgraph Envoy
      L --> H["HTTP connection manager"]
      H --> R{"route 표<br/>Host · path · header"}
      R --> CL1["cluster app_v1"]
      R --> CL2["cluster app_v2"]
      A["admin :9901<br/>config_dump · clusters · stats"]
    end
    CL1 --> B1["v1 :18081"]
    CL2 --> B2["v2 :18082"]
    X["xDS 공급자<br/>파일 · istiod · Cilium"] -.설정.-> Envoy
```

## 3. 딥다이브 강의

| 강의 | 배우는 것 | LAB에서 직접 보는 것 (Envoy 1.40.2 실측) |
| --- | --- | --- |
| [E-01 정적 프록시](lessons/01-static-proxy.md) | listener·HCM·route·cluster·endpoint, admin, access log | Envoy 404 `NR`과 앱 404 구분, backend 중지 시 503 `UF` |
| [E-02 라우팅](lessons/02-routing.md) | 가중치, header 분기, rewrite, header 추가, 직접 응답 | 1,000건 중 v2 약 100건, route 순서를 바꾸면 규칙이 사라짐 |
| [E-03 timeout·retry](lessons/03-timeout-retry.md) | 전체·시도별 예산, retry 조건 | 1초에 504 `UT`, 요청 20건이 backend에선 60건 |
| [E-04 과부하 보호](lessons/04-protection.md) | circuit breaker, outlier detection | 동시 10개 중 8개 즉시 503 `UO`, 아픈 서버 `failed_outlier_check` |
| [E-05 TLS·동적 설정](lessons/05-tls-xds.md) | downstream TLS, 파일 xDS, ACK/NACK | curl exit 60 원인 구분, 잘못된 설정은 거절되고 이전 설정 유지 |

이어서 볼 것: [프록시 확장 X00 HCM·Lua](../extensions/00-http-connection-manager.md), [X01 xDS](../extensions/01-xds.md), [X05 직접 xDS 서버](../extensions/05-custom-xds-server.md).

## 4. 실습 환경 준비

필요한 것: Docker, curl, jq, python3, openssl. Ubuntu·Amazon Linux는 그대로, Windows는 WSL2 Ubuntu 안에서 실행합니다.

```bash
# Ubuntu (Amazon Linux 2023은 sudo dnf install -y docker jq python3 openssl)
sudo apt-get update && sudo apt-get install -y docker.io curl jq python3 openssl
sudo usermod -aG docker "$USER"   # 다시 로그인하면 sudo 없이 docker 사용
docker pull envoyproxy/envoy:v1.40.2

# 리포 루트에서: 실습 파일 복사
mkdir -p ~/netlab && cp -r service-network/envoy/labs/* ~/netlab/ && cd ~/netlab
source env.sh && backends_up
envoy_check 01-static.yaml && envoy_up 01-static.yaml
curl -s -H 'Host: shop.local' localhost:10000/version
```

예상 출력:

```text
configuration '/lab/01-static.yaml' OK
LIVE
{"version": "v1", "request_id": "...", "host": "shop.local"}
```

| [`labs/`](labs/backend.py) 파일 | 용도 |
| --- | --- |
| `backend.py` | v1(18081)·v2(18082) 응답 서버. `/version`, `/headers`, `/delay/<ms>`, `/fail`, `/admin/sick` |
| `env.sh` | `lab_up`(파일 복사·이미지·backend), `lab_check`, `lab_down`, `backends_up`, `tls_up`, `envoy_check`, `envoy_up`, `envoy_down`, `access_log`, `stat` |
| `01-static.yaml` ~ `05-tls.yaml` | 강의별 Envoy 설정 |
| `05-xds-bootstrap.yaml`, `xds/` | 파일 기반 동적 설정과 `make-lds.sh` |

강의 LAB을 처음부터 끝까지 한 번에 실행해 예상 출력과 비교하려면 저장소 루트에서 `python3 scripts/lab_run.py service-network/envoy`를 실행합니다. 환경만 확인하려면 `--mode smoke`(`lab_up` → `lab_check` → `lab_down`)를 붙입니다. 형식은 [LAB 표준](../../foundations/lab-standard.md)을 따릅니다.

## 5. 6주 진행

| 주 | 강의 | 과제 |
| --- | --- | --- |
| 1 | E-01 | [E-L1](labs/README.md#e-l1--내-설정으로-정상-경로와-사건-두-개) |
| 2 | E-02 | E-L1 이어서 카나리 |
| 3 | E-03 | [E-L2](labs/README.md#e-l2--시간-예산재시도보호) 1~3 |
| 4 | E-04 | E-L2 4~5 |
| 5 | E-05 TLS | [E-L3](labs/README.md#e-l3--tls와-xds) TLS |
| 6 | E-05 xDS | E-L3 xDS |

자세한 주차별 증거는 [주차 계획](curriculum.md)에 있습니다.

## 6. 다른 제품과의 관계

| 제품 | Envoy를 어떻게 쓰나 | 이 코스에서 이어 볼 곳 |
| --- | --- | --- |
| Cilium Gateway API | 노드마다 Envoy를 두고 Gateway·HTTPRoute를 Envoy 설정으로 바꿔 넣음 | [C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md) |
| Istio sidecar | 파드마다 Envoy를 붙이고 istiod가 xDS로 설정 | [I-01](../istio/lessons/01-sidecar-traffic.md) |
| Istio ambient | waypoint만 Envoy, ztunnel은 별도 L4 프록시 | [I-04](../istio/lessons/04-ambient-ztunnel-waypoint.md) |
| Envoy Gateway | Gateway API를 독립 Envoy로 구현하는 별도 프로젝트 | 이 코스 범위 밖 |

---

[← 공통 기초 03 Response](../basics/04-response-control.md) · [학습 순서](../learning-path.md) · [다음: E-01 정적 프록시 →](lessons/01-static-proxy.md)
