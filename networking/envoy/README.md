# Envoy — 요청 처리와 프록시 운영 6주

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Envoy

[통합 과정](../README.md) · [세부 계획](curriculum.md) · [LAB](labs.md) · [진단](../operations.md)

## 딥다이브 강의 (먼저 읽기)

| 강의 | 배우는 것 | LAB 핵심 (Envoy 1.40.2 실측) |
| --- | --- | --- |
| [E-01 정적 프록시](lessons/01-static-proxy.md) | listener·HCM·route·cluster·endpoint, admin, access log | Envoy 404 `NR`과 앱 404 구분, backend 중지 시 503 `UF` |
| [E-02 라우팅](lessons/02-routing.md) | 가중치, header 분기, rewrite, header 추가, 직접 응답 | 1,000건 중 v2 109건, route 순서 바꾸기 사건 |
| [E-03 timeout·retry](lessons/03-timeout-retry.md) | 전체·시도별 예산, retry 조건 | 1초에 504 `UT`, 요청 20건 → backend 60건 |
| [E-04 과부하 보호](lessons/04-protection.md) | circuit breaker, outlier detection | 동시 10개 중 8개 `UO`, v2 `failed_outlier_check` |
| [E-05 TLS·동적 설정](lessons/05-tls-xds.md) | downstream TLS, 파일 xDS, ACK/NACK | curl exit 60 구분, `update_rejected` 후 이전 설정 유지 |

실행 파일은 [`lab/`](lab/backend.py)에 있습니다: `backend.py`(v1/v2 응답 서버), `env.sh`(공용 함수), 강의별 YAML, `xds/`. 리포 루트에서 `mkdir -p ~/netlab && cp -r networking/envoy/lab/* ~/netlab/`로 시작합니다.

Envoy를 독립 프록시로 설정하고 요청 처리·장애·구성 변경을 설명합니다. **6주·72시간**이며 공통 기초 2주는 별도입니다. Docker·HTTP·TLS 기초가 필요하고, xDS 실습은 마지막에 관리 서버 예제를 별도로 준비합니다.

처음에는 E01의 listener/route/cluster 관계를 읽고 E-L1에서 v1/v2 정상 요청을 만듭니다. E02–E04에서 분배와 실패 처리를 배우고 E-L2에서 지연·오류를 관찰합니다. E05–E06과 E-L3에서 TLS·구성 변경을 마칩니다.

기본 수료물은 정상 라우팅, route 불일치·upstream 불능 두 사건의 복구, timeout/retry의 시도 수 기록입니다. xDS ACK/NACK 실습은 6주 전체 과정의 추가 수료 항목입니다. 전체 환경 설치 파일은 제공하지 않으며 [공식 자료](../references.md)의 예제를 고정해 직접 수정합니다. HCM 구조를 익힐 작은 예외로 [독립 Envoy·Lua·echo 실습](../extensions/00-http-connection-manager.md)의 설정·소스를 제공합니다.

Envoy Gateway는 Kubernetes Gateway API를 구현하는 별도 프로젝트입니다. 이 트랙의 독립 Envoy, Cilium 관리 Envoy, Istio 관리 Envoy와 이름을 구분합니다.
