# Istio 수동·직접 구현 LAB

[계획](curriculum.md) · [환경](../environment.md) · [공통 fixture](../lab-contract.md) · [책 연결](istio-in-action.md)

> 아래 과제 전에 딥다이브 강의의 LAB을 먼저 실행합니다: [I-01](lessons/01-sidecar-traffic.md#5-lab) · [I-02](lessons/02-traffic-policy.md#5-lab) · [I-03](lessons/03-security-mtls-authz.md#5-lab) · [I-04](lessons/04-ambient-ztunnel-waypoint.md#5-lab)

고정 릴리스의 공식 sample 또는 직접 작성한 v1/v2 앱을 사용합니다. istioctl과 설치 릴리스·sample commit을 맞추고 install profile과 namespace label을 기록합니다. 아래 명령의 netlab은 본인이 만든 실습 namespace입니다.

## I-L1 — mesh 전후와 ingress

1. mesh 밖에서 client→v1 호출을 20건 검산합니다.
2. sidecar 모드의 설치·injection을 구성하고 workload를 필요한 방식으로 다시 생성합니다. Pod container와 proxy 상태를 직접 확인합니다.
3. 같은 요청을 다시 보내 version·request ID가 유지되는지 확인합니다.
4. Kubernetes Gateway API 경로 또는 책의 Istio Gateway+VirtualService 경로 하나를 선택해 외부 진입을 만듭니다. 전체 GVK와 관리 컨트롤러를 적습니다.
5. 잘못된 route host/backend 참조 하나를 넣고 API 분석·proxy 설정·앱 로그로 원인을 가른 뒤 원복합니다.

```bash
istioctl version
istioctl analyze -n netlab
istioctl proxy-status
kubectl -n netlab get pods,services,endpointslices
```

proxy-config의 대상 Pod·namespace는 실제 조회 결과로 선택합니다. 분석 경고가 없다는 사실과 실제 요청 성공을 각각 검증합니다.

**완료:** mesh 전/후와 외부 진입의 동일 정답, 실제 sidecar·route 증거, 원복 후 20건.

## I-L2 — 분배와 실패 처리

sidecar 기본 경로에서 v1/v2 subset·route 또는 분리된 version Service를 구성합니다. header 분기와 90:10 분배를 별도로 시험하고, 잘못된 subset/backend 참조로 endpoint가 없는 경우를 진단·복구합니다.

지연/오류는 공통 backend의 /delay/2000과 /fail에서 먼저 만듭니다. timeout과 retry 설정 전후 client 요청·upstream 시도·지연을 비교합니다. 다음 실험에서만 Istio fault injection을 단독 적용합니다. fault injection과 retry/timeout을 같은 요청에 중첩해 상호작용을 혼동하지 않습니다. connection pool 제한과 outlier 제외도 별도의 입력으로 검산합니다.

**완료:** 분배 표·시간 예산·시도 수, route 불능 사건 회복. 응답 200만 보고 장애가 숨겨졌는지 판단하지 않고 backend 로그까지 셉니다.

## I-L3 — mTLS·신원·인가

1. allow-client와 deny-client를 다른 ServiceAccount로 만들고, 비mesh client도 별도로 준비합니다.
2. 정상 호출을 기록한 뒤 대상 workload에 STRICT mTLS 정책을 적용합니다. mesh client와 비mesh client의 예상 수락 결과를 먼저 표로 씁니다.
3. 인증서/신원 메타데이터·설정·telemetry로 mTLS 경로를 확인합니다. 개인키·토큰은 보고서에 넣지 않습니다.
4. allow-client의 GET /private만 허용하는 최소 AuthorizationPolicy를 구성합니다. allow/deny caller와 허용/비허용 method/path를 교차 시험합니다.
5. 의도적으로 principal 하나를 틀려 정상 사용자가 거부되게 합니다. 인증 실패와 인가 실패를 구분할 증거를 모으고 principal을 복원합니다.
6. 정상 client의 회복과 deny-client의 계속된 거부를 함께 검산합니다.

선택 JWT 실험은 유효/만료/서명 오류/미제공 토큰을 별도 fixture로 준비합니다. RequestAuthentication과 인가 정책 각각의 효과를 비교합니다.

**완료:** mTLS와 인가를 분리한 행렬, 정상 거부와 설정 오류의 차이, 최소 권한 회복. 보안 정책을 모두 제거해 요청이 성공한 상태는 이 과제의 완료가 아닙니다.

## I-L4 — ambient와 waypoint 비교

별도 임시 클러스터에서 현재 공식 ambient 설치 절차를 따릅니다. sidecar가 없는 workload를 등록하고 ztunnel workload 상태·신원·실제 호출을 확인합니다. mesh 밖 client를 포함해 L4 허용 행렬을 다시 만듭니다.

다음으로 waypoint를 배치하고 대상 namespace/Service를 등록합니다. 선택 버전에서 지원하는 L7 정책을 올바른 targetRefs에 연결합니다. 등록 전후 요청 경로와 access log를 비교합니다. waypoint Pod가 존재한다는 사실만으로 요청이 경유했다고 결론내리지 않습니다.

등록 label 또는 policy target 하나를 틀리게 한 뒤 실제 경로/정책 적용 여부를 조사하고 복원합니다. sidecar의 selector 정책을 그대로 복사하지 않습니다. ingress→ambient가 waypoint를 통과하는지도 별도 조사 대상으로 기록합니다.

**완료:** ztunnel-only와 waypoint 추가 상태의 요청·정책·관측 차이, 잘못된 연결의 복구. [공식 waypoint 절차](https://istio.io/latest/docs/ambient/usage/waypoint/)와 [마이그레이션 차이](https://istio.io/latest/docs/ambient/migrate/)를 실행 버전과 대조합니다.

## I-L5 — 선택: HCM과 custom handler

[확장 목차](../extensions/README.md)의 X00–X06을 순서대로 수행합니다. 먼저 독립 Envoy의 HCM→Lua→router에서 정상 요청·local reply를 구분하고, X02의 sidecar EnvoyFilter로 요청·응답 표식을 확인합니다. X03의 waypoint와 X04–X05의 외부 서버·xDS는 별도 환경/구현 과제입니다.

**완료:** 실제 active filter 순서, backend가 받은 request와 client가 받은 response, 적용 범위 밖 요청, 오류·원복 결과. 제공 예시의 예상값과 자신의 실행값을 구분합니다.

---

[이전: Istio 계획](curriculum.md) · [전체 읽기 순서](../learning-path.md) · [다음: 운영 진단](../operations.md)
