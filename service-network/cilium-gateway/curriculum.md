# Cilium Gateway API 8주 계획

[시작](README.md) · [심화 과제](labs/README.md) · [운영 진단](../project/operations.md)

주당 12시간(강의 읽기 3h + LAB 6h + 기록 3h) 기준입니다. 각 주는 **강의 하나의 LAB을 끝까지 실행 → 같은 주의 과제로 설정을 직접 바꿈 → 증거를 남김** 순서로 진행합니다. 끝났다는 증거가 나오면 다음 주로 넘어가도 됩니다.

## 주차별 계획

| 주차 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| C01 | [C-01](lessons/01-gateway-api-first-route.md) 1~4절 | C-01 LAB 1-1~1-3: kind 클러스터, CRD, `cilium install`, backend 직접 요청 | `cilium status` 모두 OK, `gatewayclass cilium` ACCEPTED True |
| C02 | [C-01](lessons/01-gateway-api-first-route.md) 5~7절 | C-01 LAB 1-4~1-7: 첫 Gateway·HTTPRoute, 사건 A·B | 밖에서 20건 `echo-v1`, route 미연결 404와 backend 없음 503의 status 차이 |
| C03 | [C-02](lessons/02-routing-tls.md) 1~4절 | C-02 LAB 2-1~2-2: 경로·header·가중치 | 100건 중 v2 건수, header 분기 결과 |
| C04 | [C-02](lessons/02-routing-tls.md) 5~7절 | C-02 LAB 2-3~2-6: HTTPS, 리다이렉트, ReferenceGrant | curl exit 0/60 비교, `ResolvedRefs` False → True |
| C05 | [C-01·C-02 복습](lessons/01-gateway-api-first-route.md#5-lab) | [C-L1](labs/README.md#c-l1--설치와-정상-경로) + [C-L2](labs/README.md#c-l2--라우팅과-tls) | 두 번째 listener 20건, 카나리 비율 변경 표, 인증서 교체 후 만료일 |
| C06 | [C-03](lessons/03-policy-hubble-troubleshooting.md) 1~4절 | C-03 LAB 3-1~3-4: Hubble, L3/L4·L7 정책 | `hubble observe`의 FORWARDED·DROPPED, L7 403 |
| C07 | [C-03](lessons/03-policy-hubble-troubleshooting.md) 5~7절 | C-03 LAB 3-5 + [C-L3](labs/README.md#c-l3--경계와-진단) | 사건 두 개의 4단계 추적 기록(선언 → Envoy 설정 → 노드 LB → 흐름) |
| C08 | [운영 진단](../project/operations.md) Cilium 행 | 클러스터를 지우고 기록만 보고 다시 만들기 | 새 클러스터에서 C-01~C-03 정상 요청이 같은 결과 |

## 주차마다 남길 기록

| 항목 | 예 |
| --- | --- |
| 버전 | `cilium version`, `kubectl version`, Gateway API CRD 버전 |
| 선언 | 적용한 YAML 파일 |
| status | `kubectl get gateway,httproute -o yaml`의 conditions |
| 요청 결과 | 20건 또는 100건의 응답 집계, curl 종료 코드 |
| 흐름 | `hubble observe` 출력 중 해당 요청 줄 |
| 원복 | 되돌린 명령과 원복 후 같은 요청 결과 |

## 반드시 구분할 것

| 헷갈리는 둘 | 차이 |
| --- | --- |
| Gateway `Programmed` vs 요청 성공 | Programmed는 설정이 만들어졌다는 뜻. 실제 요청 20건으로 따로 확인 |
| Route `Accepted` vs `ResolvedRefs` | Accepted는 부모 Gateway가 받아 줌, ResolvedRefs는 backend 참조가 풀림 |
| 404 vs 503 | 404는 맞는 route 없음, 503은 route는 있는데 갈 Pod가 없음 |
| L7 정책 403 vs L4 정책 DROPPED | 403은 Envoy가 HTTP로 거절, DROPPED는 eBPF가 패킷을 버림(curl timeout) |
| Gateway API Gateway vs Egress Gateway | 이 과정은 들어오는 문. 나가는 고정 IP용 Egress Gateway는 선택 확장 |

## 선택 확장 (8주 밖)

BGP로 주소 광고, Cluster Mesh, Egress Gateway, GAMMA(서비스 사이 HTTPRoute), Istio와 같은 클러스터에 올리기는 기본 8주를 끝낸 뒤 각각 별도 주제로 진행합니다.

---

[← C-03 정책·Hubble](lessons/03-policy-hubble-troubleshooting.md) · [학습 순서](../learning-path.md) · [다음: 심화 과제 →](labs/README.md)
