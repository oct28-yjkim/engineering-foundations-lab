# 확장 예제 파일 사용 안내

[HCM부터 시작](../00-http-connection-manager.md) · [확장 전체 과정](../README.md)

이 디렉터리를 통째로 kubectl apply하지 않습니다. Envoy 설정, Python/Lua 소스, Kubernetes 리소스, 설치 values 조각이 함께 있으며 각 예제의 환경도 다릅니다.

| 파일 | 사용 위치·전제 | 연결 설명 |
| --- | --- | --- |
| [standalone/envoy.yaml](standalone/envoy.yaml) | 같은 호스트의 native Envoy; HCM→Lua→router, loopback 10000/9901 | [X00](../00-http-connection-manager.md) |
| [standalone/handler.lua](standalone/handler.lua) | 위 Envoy가 읽는 request/response hook, /blocked local reply | [X00](../00-http-connection-manager.md) |
| [standalone/echo.py](standalone/echo.py) | Python 3, loopback 18080; /inspect·/blocked GET fixture | [X00](../00-http-connection-manager.md) |
| [lua-sidecar-envoyfilter.yaml](lua-sidecar-envoyfilter.yaml) | netlab/app=echo sidecar inbound HTTP 8080, 별도 앱/client 필요 | [X02](../02-lua-handlers.md) |
| [lua-waypoint-trafficextension.yaml](lua-waypoint-trafficextension.yaml) | 지원 CRD/릴리스, echo Service의 waypoint 경유 필요 | [X03](../03-wasm-waypoint.md) |
| [ext-authz-provider-values.yaml](ext-authz-provider-values.yaml) | 기존 istiod 설치 values에 병합할 조각; kubectl 리소스 아님 | [X04](../04-external-handlers.md) |
| [ext-authz-custom-policy.yaml](ext-authz-custom-policy.yaml) | sidecar, 등록한 provider와 실제 gRPC Check 서버 필요 | [X04](../04-external-handlers.md) |

독립 Envoy용 loopback echo.py는 Kubernetes에서 바로 사용할 완성 Deployment가 아닙니다. sidecar 실습 앱은 Pod에서 Service를 통해 접근할 주소/포트로 listen하도록 따로 준비합니다. 전체 mesh·인증 서버·Wasm artifact·processor·xDS 서버 설치 패키지는 포함하지 않습니다.

각 문서에 **예상값과 원복 절차**가 있습니다. [검증 기록](../../reference/validation.md)에서 실제 수행 범위를 확인합니다.
