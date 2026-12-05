# 환경과 버전 고정

[시작](README.md) · [공식 자료](references.md) · [검증 상태](validation.md)

## 실행 위치

Windows에서는 WSL2 Linux와 Docker의 Linux container 환경을 출발점으로 삼습니다. 문서의 bash 명령은 Linux 셸 기준입니다. kind 노드는 Docker 컨테이너이며 여러 노드를 만들어도 호스트 장애가 분리된 HA 환경은 아닙니다. WSL2·Docker의 kernel 및 Cilium 요구 기능은 선택한 버전의 공식 요구사항으로 확인합니다.

아래 자원은 **학습용 초기 계획치**이며 제품 최소 사양이나 실행 검증 결과가 아닙니다. 한 번에 클러스터 하나만 사용합니다.

| 환경 | 최초 계획 예산 | 준비할 것 |
| --- | --- | --- |
| 독립 Envoy | 2 CPU·4GiB·10GiB 여유 | Docker, 고정 Envoy 이미지, 작은 backend 2개, curl, 실습 CA |
| Cilium | 4 CPU·8GiB·30GiB 여유 | Kubernetes/kind, Helm·Cilium CLI·Hubble, CRD, 외부 도달 방식 |
| Istio sidecar/ambient | 4 CPU·8GiB·30GiB 여유 | 지원 Kubernetes, 같은 릴리스의 istioctl·배포 파일, Gateway API CRD |
| metrics/tracing 확장 | 별도 측정·증설 | 수집기·저장소·dashboard, 보존 상한 |

## 설치 전에 작성할 버전 기록

| 항목 | 반드시 기록할 값 |
| --- | --- |
| 호스트 | OS·WSL·kernel·Docker 버전, CPU·메모리 제한 |
| Kubernetes | kind/배포 도구 버전, node image tag와 digest, server/client 버전 |
| Gateway API | CRD 릴리스·standard/experimental 채널·설치 파일 해시 |
| Cilium | Helm chart·agent·operator·cilium-envoy 이미지, Cilium CLI·Hubble 버전 |
| Envoy | 독립 이미지 tag/digest, --version 출력, 대응 문서 버전 |
| Istio | istioctl·istiod·proxy·CNI·ztunnel 버전, 설치 profile/revision |
| 예제·출처 | 공식 예제 commit SHA, 수정 diff, 문서 URL·열람일 |
| 실습 | context·namespace·호출자·주소·노출 방식·정리할 리소스 목록 |

2026-12-06 열람 시 Cilium stable 문서는 **1.20.5 / Gateway API 1.6.3**을 안내했습니다. Istio latest는 **1.32** 문서였고, Envoy latest는 **1.41.0-dev**로 표시되었습니다. 이 값은 **문서 조사 기준**이며 함께 실행해 검증한 호환 버전 세트가 아닙니다. Envoy 개발 문서의 설정을 안정판 이미지에 그대로 적용하지 말고 실제 선택한 안정판 문서로 다시 확인합니다. [Cilium](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/), [Istio](https://istio.io/latest/docs/setup/additional-setup/gateway/), [Envoy](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration).

## Cilium 설치 관문

1. 기본 CNI와 kube-proxy를 어떻게 구성할지 선택한 kind/Cilium 설치 문서로 결정합니다. 기존 클러스터의 CNI를 학습 도중 교체하지 않습니다.
2. Gateway API CRD와 Cilium의 지원표를 맞춥니다. 문서 기준의 Gateway API 경로는 kubeProxyReplacement, L7 proxy, Gateway API controller 설정이 필요합니다. TPROXY/kernel 조건도 확인합니다.
3. LoadBalancer, host network 또는 버전에서 지원하는 NodePort 설정 중 하나를 선택하고 실제 클라이언트에서 도달하는 경로를 먼저 검증합니다. 주소 할당과 경로 광고/도달성은 별도 문제입니다.
4. cilium status, 노드·agent 상태, backend 직접 요청을 확인한 뒤 Gateway를 만듭니다. port-forward로만 성공했다면 외부 진입 경로 완료로 표시하지 않습니다.

[공식 설치 조건](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/), [GatewayClass별 NodePort 설정](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/parameterized-gatewayclass/).

## Istio 설치 관문

sidecar 기본 LAB과 ambient LAB은 독립 환경 또는 명시적으로 정리된 namespace에서 수행합니다. sidecar injection label과 ambient enrollment를 무작정 함께 붙이지 않습니다. install profile, Gateway API 구현, CNI 호환성, 실제 proxy 배치를 기록합니다.

Cilium+Istio 결합은 기본 설치 요건이 아닙니다. 선택 확장에서는 socket load balancing, CNI 소유권, tunnel, 정책 집행 위치를 [공식 통합 안내](https://docs.cilium.io/en/stable/network/servicemesh/istio/)에서 확인합니다. 특히 Cilium Gateway에 필요한 kube-proxy replacement와 Istio 통합 설정을 함께 검토합니다. 동작시키기 위해 mTLS를 임의로 끄는 방식은 이 과정의 결합 목표가 아닙니다.

## 실습 범위

임시 로컬 환경·합성 요청·실습 인증서만 사용합니다. admin endpoint는 loopback 또는 제한된 port-forward로 접근합니다. 부하는 60초·동시성 10·총 1,000건 이내에서 시작하며, 증상이 나오지 않으면 미재현으로 기록합니다. 외부 계정이나 실제 클라우드 LB는 기본 과정에 필요하지 않습니다. 끝나면 본인이 만든 namespace·cluster·container와 인증서만 목록에 따라 정리합니다.
