# 05. 엉뚱한 서버에 도착한 요청은 어디서 돌려보낼까

[← 04 네트워크 카드](04-nic.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [06 DPDK →](06-dpdk.md)

백업 파일을 받는 서비스가 Kubernetes에 올라갔습니다. 클라이언트가 접속한 곳은 노드 A인데 오늘 파일을 받을 파드는 노드 B에만 떠 있습니다. 요청 자체는 정상입니다. 어느 노드로 들어오든 서비스가 준비된 곳으로 보내 주도록 구성했으니까요.

문제는 A도 바빠졌다는 점입니다. 파일을 저장하지도 않는 A에서 어떤 일이 일어날까요? 이번에는 **A가 패킷을 어디까지 처리한 뒤 B로 보내는지** 알아봅니다. [실습 환경](../environment.md)에서 클러스터를 준비하지 않았다면 5-1의 결과 해석과 5-2의 Linux 관찰까지만 진행해도 됩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| NodePort | 어느 지점에서든 받는 접수 번호 | 노드의 지정된 포트로 들어온 요청을 해당 서비스에 연결된 파드로 전달하는 Kubernetes 기능 |
| XDP | 입구에서 바로 갈 곳 결정 | 네트워크 수신 초기에 eBPF 프로그램을 실행해 패킷을 통과시키거나 다른 경로로 보내는 기능 |
| AF_XDP | 특정 담당자가 쓰는 전용 접수함 | XDP가 선택한 패킷을 사용자 공간 프로그램과 주고받는 Linux 소켓 종류 |
| p99 | 100건 중 느린 쪽 경계 | 관측값을 작은 순서로 나열했을 때 99%가 이 값 이하가 되는 지점 |

## 2. 구조

**그림 5-1. 물리 구조: 접속한 노드와 파일을 받는 노드**

```mermaid
flowchart TB
    C["클러스터 밖 실습 클라이언트"] -->|"HTTP 요청"| A["노드 A의 NIC<br/>198.18.0.5:30080"]
    A -->|"원격 백엔드로 전달"| B["노드 B의 NIC"]
    B -->|"서비스 요청"| P["노드 B의 파드"]
```

A에도 준비된 파드가 있으면 일부 요청은 A에서 끝날 수 있습니다. 이번 비교에서는 B에만 백엔드를 두고 요청이 다니는 길부터 고정합니다. [Kubernetes EndpointSlice](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)

**그림 5-2. 논리 구조: XDP 프로그램의 처리 선택지**

```mermaid
flowchart LR
    X["XDP 프로그램"] -->|"통과"| L["일반 Linux 패킷 처리"]
    X -->|"다른 장치로 전달"| N["원격 백엔드 방향"]
    X -->|"소켓으로 전달"| S["AF_XDP 소켓"]
    S -->|"버퍼 읽기"| U["사용자 공간 프로그램"]
```

가운데와 아래쪽은 서로 다른 활용 예입니다. Cilium은 원격 노드로 가는 요청을 드라이버 단계에서 전달할 수 있습니다. [Knot DNS](https://www.knot-dns.cz/docs/latest/singlehtml/index.html)는 선택한 DNS 패킷을 AF_XDP 소켓을 통해 DNS 작업자에게 전달합니다. XDP가 붙었다는 증거만으로 프로그램이 AF_XDP를 사용한다고 결론 낼 수 있을까요? 어느 곳으로 전달하는지도 확인해야 합니다.

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 노드 A에서 원격 백엔드로 전달하는 두 경로**

```mermaid
sequenceDiagram
    autonumber
    participant C as 실습 클라이언트
    participant D as 노드 A 드라이버
    participant K as 노드 A 상위 네트워크 처리
    participant B as 노드 B의 백엔드
    C->>D: NodePort 요청
    alt XDP 전달 경로 사용
        D->>B: 드라이버 단계에서 전달
    else 일반 경로
        D->>K: 수신 처리 계속
        K->>B: 백엔드로 전달
    end
    Note over C,B: 비교 범위는 요청이 도착한 뒤의 전달 경로
```

XDP로 일찍 전달된 패킷은 노드 A에서 `tcpdump`로 보이지 않을 수 있습니다. 이때 캡처가 비었다는 사실로 요청이 사라졌다고 판단하면 안 됩니다. 클라이언트의 응답과 B의 로그, A의 Cilium 계측을 함께 대조합니다. [Cilium NodePort XDP 가속](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/)

## 4. 기능 한눈에

| 확인할 질문 | 근거 |
| --- | --- |
| 수신 장치에 XDP 프로그램이 붙어 있나 | `ip -details link show`에서 대상 장치의 프로그램 ID와 연결 모드 |
| Cilium이 이 기능을 켰나 | 노드 A의 `cilium-dbg status --verbose`에서 `XDP Acceleration` |
| 실제로 어느 노드가 받았나 | EndpointSlice의 `nodeName`과 B의 요청 로그 |
| AF_XDP 소켓이 복사 없이 동작하나 | 애플리케이션에서 `getsockopt(XDP_OPTIONS)`의 `XDP_OPTIONS_ZEROCOPY` 플래그 확인 |

AF_XDP는 드라이버 지원 여부에 따라 복사 모드로 돌아갈 수 있습니다. `XDP_ZEROCOPY`를 명시하면 복사 없이 동작할 수 없을 때 바인딩이 실패합니다. [Linux AF_XDP 문서](https://docs.kernel.org/networking/af_xdp.html)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청을 전달하는 경로 → 실제로 응답한 서버와 경유 지점

1. **Skydive에 요청** “이 실습에서 ‘요청을 전달하는 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 5-1. 가장 느린 요청을 빼고 계산해도 될까’입니다.
3. **결과 확인** **실제로 응답한 서버와 경유 지점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 노드 A에도 백엔드가 있다면 왜 비교하기 어려울까요?

실행기 계획 · 출력 대조 1 / 기본 제외 6 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 5-1. 가장 느린 요청을 빼고 계산해도 될까

저장소 루트에서 [분석기](../labs/network/report.py)를 실행합니다. CSV가 없으므로 조건마다 200건의 **가상 요청 기록**을 사용합니다.

```bash
python3 foundations/acceleration/labs/network/report.py xdp
```

**예상 출력**

<!-- lab: expect match=contains -->
```text
disabled n=200 errors=0
p99_ms=20.00
native n=200 errors=0
p99_ms=12.00
```

각 조건에서 197건은 4ms에 끝났고, 나머지 세 건은 각각 20ms와 12ms가 걸렸습니다. 작은 값부터 정렬하면 198번째 값이 p99입니다. 두 조건의 중앙값이 같아도 이 차이는 남습니다. 타임아웃 세 건을 아예 삭제하면 p99가 더 좋아 보일 수도 있습니다. 그래서 분석기는 실패한 요청이 있으면 비교를 멈춥니다.

### LAB 5-2. Linux와 Kubernetes에서 요청 경로 찾기

Linux에서는 `ip -details link show`를 읽고 대상 장치에 XDP 정보가 있는지 찾습니다. XDP 프로그램이 없다면 현재 인터페이스에 연결된 프로그램이 보이지 않는다는 뜻입니다. NIC의 지원 여부는 드라이버 사양에서 따로 확인합니다.

클러스터가 있다면 **별도 실습 클러스터**에서 다음 구성으로 진행합니다. 노드 A는 `worker-a`, 네임스페이스는 `accel-lab`, 서비스는 `backup`입니다. NodePort `30080`을 열어 둔 서비스가 고정된 `/healthz` 응답을 반환하고, 준비된 파드는 B에만 있어야 합니다. `externalTrafficPolicy`는 `Cluster`로 둡니다. 아래 값은 자신의 실습 환경과 맞춰 확인하세요.

<!-- lab: skip reason="지정한 실습 클러스터에서 노드 A와 서비스 선택" -->
```bash
kubectl config current-context
kubectl -n accel-lab get svc backup -o wide
kubectl -n accel-lab get svc backup -o jsonpath='{.spec.externalTrafficPolicy}{"\n"}'
kubectl -n accel-lab get endpointslices -l kubernetes.io/service-name=backup \
  -o jsonpath='{range .items[*].endpoints[*]}{.nodeName}{" ready="}{.conditions.ready}{"\n"}{end}'
kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName=worker-a
```

표시된 노드 A의 Cilium 파드 이름을 사용합니다. `ds/cilium`만 지정하면 다른 노드의 상태를 읽을 수 있습니다. 변경 후에는 파드 이름이 바뀔 수 있으니 다시 조회합니다.

<!-- lab: skip reason="노드 A에서 실행 중인 Cilium 파드 이름으로 교체" -->
```bash
agent=cilium-xxxxx
kubectl -n kube-system exec "$agent" -- cilium-dbg status --verbose
kubectl -n kube-system exec "$agent" -- cilium-dbg service list
```

### LAB 5-3. Cilium에서 설정 하나만 바꿔 비교하기

기존 클러스터의 Cilium이 kube-proxy 대체 모드이고, XDP를 쓸 모든 NIC에 네이티브 드라이버 지원이 있어야 합니다. 예시는 Helm 3으로 설치한 Cilium `1.20.5`와 격리된 전용 클러스터를 사용합니다. **클러스터 네트워크가 잠시 끊길 수 있으므로** 독립 관리 콘솔과 복구 가능한 스냅샷이 있을 때만 진행하세요. 운영 클러스터에는 적용하지 않습니다.

1. `helm -n kube-system history cilium`에서 현재 배포된 리비전 번호와 차트 버전을 기록합니다. `1.20.5`와 다르면 아래 예시를 그대로 적용하지 마세요. 노드 A에서 `Disabled`를 확인한 다음 아래 측정 블록을 `mode=disabled`로 실행합니다.
2. 같은 차트의 `loadBalancer.acceleration`만 `native`로 바꿉니다. [Helm 3 변경](https://helm.sh/docs/v3/helm/helm_upgrade/) · [Cilium 가속 조건](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/)
3. 5-2를 다시 실행해 A의 상태가 `Native`이고 백엔드가 그대로인지 확인합니다. Cilium 계측과 B의 로그에서 요청이 전달됐는지 점검합니다. 측정 블록을 `mode=native`로 반복합니다.

<!-- lab: skip reason="전용 실습 클러스터에서 기준 측정 후에만 Cilium 설정 변경" -->
```bash
helm -n kube-system upgrade cilium oci://quay.io/cilium/charts/cilium \
  --version 1.20.5 --reuse-values --set loadBalancer.acceleration=native --atomic
kubectl -n kube-system rollout status ds/cilium --timeout=3m
```

**측정 블록**은 클러스터 밖의 같은 실습 클라이언트에서 두 번 실행합니다. 처음에만 `out=$(mktemp -d)`를 실행하고 해당 터미널을 유지합니다. 매 요청에 새 TCP 연결을 만들므로 연결 비용까지 포함한 시간입니다. `/healthz`가 외부 서비스를 호출하지 않는 고정 응답인지 먼저 확인합니다.

<!-- lab: skip reason="격리된 네트워크에서 두 상태를 확인한 뒤 각각 200건 측정" -->
```bash
(
    set -eu
    mode=disabled
    : "${out:?먼저 결과 폴더를 준비하세요}"
    log="$out/$mode.csv"
    for i in $(seq 1 200); do
        curl --noproxy '*' -sS --max-time 2 -o /dev/null \
          -w "$mode,%{http_code},%{time_total}\n" http://198.18.0.5:30080/healthz
    done > "$log"
    wc -l "$log"
)
```

전송 오류가 나거나 200행이 채워지지 않으면 부분 결과를 보관하고 비교를 중단합니다. 두 결과가 모두 모였으면 각 파일이 200행인지 확인한 후 합칩니다. 각 조건에 대해 5회 이상 짝을 만들어 반복할 때에는 매 쌍마다 별도 폴더에 보관하고 회차별 p99를 비교합니다.

<!-- lab: skip reason="실제 측정 결과가 있는 클라이언트에서 실행" -->
```bash
(
    set -eu
    : "${out:?결과 폴더가 필요합니다}"
    test "$(wc -l < "$out/disabled.csv")" -eq 200
    test "$(wc -l < "$out/native.csv")" -eq 200
    printf 'mode,status,seconds\n' > "$out/all.csv"
    cat "$out/disabled.csv" "$out/native.csv" >> "$out/all.csv"
    python3 foundations/acceleration/labs/network/report.py xdp "$out/all.csv"
)
```

**복구**는 측정을 마치거나 중간에 실패한 즉시 관리 콘솔에서 수행합니다. 다른 배포가 개입하지 않은 전용 환경에서만 변경 전 번호를 사용합니다. 이미 자동 복구됐으면 상태만 확인합니다. [Helm 3 복구](https://helm.sh/docs/v3/helm/helm_rollback/)

<!-- lab: skip reason="실습 직전 기록한 Cilium 리비전으로 복구" -->
```bash
helm -n kube-system history cilium
helm -n kube-system rollback cilium "${OLD_REVISION:?실험 직전 리비전 번호를 지정하세요}" --wait
kubectl -n kube-system rollout status ds/cilium --timeout=3m
```

5-2에서 원래 상태와 같은지 확인하고 같은 주소에 한 번 요청해 성공 응답을 확인합니다. `Native`가 표시돼도 요청이 실제로 이 경로를 탔는지 계측할 수 없다면 설정 전후의 관측값으로만 보고합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 200건의 p99 | 느린 몇 건에 민감 | 각 회차의 표본 수, 오류율과 편차까지 보관 |
| 백엔드 위치 변경 | 로컬 처리와 원격 전달이 섞임 | 측정 전후 EndpointSlice 확인 |
| AF_XDP 복사 모드 | NIC와 드라이버 지원이 다름 | 소켓의 실제 모드를 확인 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| A에는 패킷이 보이지 않는데 응답이 옴 | 캡처 지점보다 앞에서 전달 | Cilium 계측과 B의 애플리케이션 로그를 대조 |
| 변경 후에도 `Disabled` | 새 설정이 반영되지 않았거나 장치 미지원 | 리비전과 A의 에이전트 로그를 확인하고 복구 |
| p99는 낮아졌는데 오류가 늘어남 | 실패한 요청이 계산에서 빠짐 | 원본 CSV에서 `000`과 비정상 응답 수부터 확인 |

## 확인 문제

1. 노드 A에도 백엔드가 있다면 왜 비교하기 어려울까요?
2. XDP가 켜지면 AF_XDP의 복사도 사라질까요?
3. 200건의 요청에서 어떤 값이 이 분석기의 p99인가요?

<details>
<summary>해설 보기</summary>

1. A에서 바로 끝나는 요청과 B로 건너가는 요청의 비율에 따라 결과가 달라집니다.
2. 프로그램의 전달 대상과 소켓의 동작 모드를 각각 확인해야 합니다.
3. 성공한 200건을 오름차순으로 정렬한 198번째 값입니다. 실패가 있으면 이 실습에서는 비교를 중단합니다.

</details>

[다음 주](06-dpdk.md)에는 서버가 패킷 전달을 전담하는 상황을 다룹니다. 전용 CPU까지 배정했다면 어느 정도의 부하를 손실 없이 처리해야 비용을 설명할 수 있을까요?
