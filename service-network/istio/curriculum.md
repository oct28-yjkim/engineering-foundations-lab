# Istio 10주 계획

[시작](README.md) · [Istio in Action 연결](istio-in-action.md) · [심화 과제](labs/README.md)

주당 12시간(강의·책 읽기 3h + LAB 6h + 기록 3h) 기준입니다. 각 주는 **강의 LAB 실행 → 같은 주 과제로 설정을 바꿔 봄 → 증거 기록** 순서입니다. 책 장 번호는 [Istio in Action 연결](istio-in-action.md)에 있습니다.

## 주차별 계획

| 주차 | 읽을 강의 | 실행할 LAB / 과제 | 끝났다는 증거 |
| --- | --- | --- | --- |
| I01 | [I-01](lessons/01-sidecar-traffic.md) 1~4절 | I-01 LAB 1-0~1-2: kind, `istioctl install`, 주입 전후 | Pod `1/1` → `2/2`, `istio-proxy` 컨테이너 확인 |
| I02 | [I-01](lessons/01-sidecar-traffic.md) 5~7절 | I-01 LAB 1-3~1-6: mesh 안 호출, proxy-config, Gateway API 진입, sidecar 없는 Pod 사건 | `proxy-status` SYNCED, 밖에서 `/hello` 20건 |
| I03 | [I-02](lessons/02-traffic-policy.md) 1~4절 | I-02 LAB 2-1~2-2: 90:10 분배, subset 오타 사건 | 100건 v1/v2 건수, `istioctl analyze` IST0101 |
| I04 | [I-02](lessons/02-traffic-policy.md) 5~7절 | I-02 LAB 2-3~2-6: timeout, retry 시도 수, 장애 주입, Gateway API 분배 | client 1건당 upstream 시도 수, 504·장애 주입 비율 |
| I05 | [I-01·I-02 복습](lessons/02-traffic-policy.md#5-lab) | [I-L1](labs/README.md#i-l1--mesh-전후와-진입) + [I-L2](labs/README.md#i-l2--분배와-실패-처리) | mesh 전후 응답 비교 표, retry 예산 예측과 실측 |
| I06 | [I-03](lessons/03-security-mtls-authz.md) 1~4절 | I-03 LAB 3-1~3-2: 인증서 꺼내 보기, PERMISSIVE → STRICT | SPIFFE ID, STRICT 후 mesh 밖 요청 실패 |
| I07 | [I-03](lessons/03-security-mtls-authz.md) 5~7절 | I-03 LAB 3-3~3-5 + [I-L3](labs/README.md#i-l3--보안) | 허용/거부 행렬, principal 오타 사건 복구 |
| I08 | [I-04](lessons/04-ambient-ztunnel-waypoint.md) 1~4절 | I-04 LAB 4-1~4-3: ambient 설치, 재시작 없는 편입, L4 정책 | Pod 재시작 횟수 0, L4 거부 시 connection reset |
| I09 | [I-04](lessons/04-ambient-ztunnel-waypoint.md) 5~7절 | I-04 LAB 4-4~4-6 + [I-L4](labs/README.md#i-l4--ambient) | waypoint 전후 L7 정책 결과, waypoint 경유 증거 |
| I10 | [운영 진단](../project/operations.md) Istio 행 | 클러스터를 지우고 기록만 보고 다시 만들기, 버전 올리기 연습(`istioctl upgrade`는 새 클러스터에서) | 새 클러스터에서 I-01~I-04 정상 요청과 거부 결과가 같음 |

## 주차마다 남길 기록

| 항목 | 예 |
| --- | --- |
| 버전 | `istioctl version`, `kubectl version`, profile(default·ambient) |
| 선언 | 적용한 YAML, `istioctl analyze -A` 결과 |
| 프록시 상태 | `istioctl proxy-status`, 필요하면 `istioctl pc route/cluster` |
| 요청 결과 | 20건·100건 집계, 상태 코드, access log 줄 |
| 보안 | 허용/거부 행렬(호출자 × 경로 × 결과) |
| 원복 | 되돌린 명령과 원복 후 같은 요청 결과 |

## 반드시 구분할 것

| 헷갈리는 둘 | 차이 |
| --- | --- |
| mTLS vs 인가 | mTLS는 "누구인지 증명 + 암호화", 인가는 "그 사람을 들여보낼지" |
| `analyze` 경고 없음 vs 요청 성공 | 정적 검사와 실제 요청은 따로 확인 |
| sidecar vs ambient | sidecar는 Pod마다 Envoy, ambient는 노드 ztunnel(L4) + 필요한 곳만 waypoint(L7) |
| L4 거부 vs L7 거부 | L4는 연결이 끊김(reset), L7은 HTTP 403 `RBAC: access denied` |
| VirtualService vs HTTPRoute | 같은 분배를 Istio API와 Gateway API로 각각 쓸 수 있음. 한 대상에 둘을 섞지 않음 |

## 선택 확장 (10주 밖)

다중 클러스터, VM 편입, Wasm 플러그인, 외부 인가 서버, Cilium과 한 클러스터에 올리기는 기본 10주를 끝낸 뒤 진행합니다. 확장 경로는 [프록시 확장](../extensions/README.md)입니다.

---

[← I-04 Ambient](lessons/04-ambient-ztunnel-waypoint.md) · [학습 순서](../learning-path.md) · [다음: 심화 과제 →](labs/README.md)
