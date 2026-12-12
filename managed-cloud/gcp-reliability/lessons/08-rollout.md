# GCP 08. 새 버전이 준비되기 전의 503

[← 운영 기초](../../gcp/README.md) · [과정 안내](../README.md) · [09강 →](09-shutdown.md)

주문 42를 세 번 조회합니다. 배포 직전과 직후는 200인데 그 사이 한 번만 503입니다. 새 버전이 시작된 시각과 요청을 받을 수 있는 시각을 분리해 봅니다.

**로컬 HTTP · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://kubernetes.io/docs/concepts/workloads/pods/probes/)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 준비 검사(readiness) | 가게의 영업 표시 | 파드가 새 요청을 받을 준비가 됐는지 확인합니다. 실패하면 일반적인 Service는 그 파드에 새 요청을 보내지 않습니다. |
| 롤링 업데이트 | 한 자리씩 교대 | 새 파드를 늘리면서 기존 파드를 줄입니다. |
| 블루·그린 | 두 환경 사이의 전환 | 새 환경을 따로 검증한 뒤 트래픽을 옮깁니다. |

## 2. 구조

**그림 08-1. 물리 구조: 로컬 실행 환경**

```mermaid
flowchart LR
    L["127.0.0.1 임의 포트"] --> R["HTTP 서버 스레드"]
```

**그림 08-2. 논리 구조: 새 버전이 준비되기 전의 503**

```mermaid
flowchart LR
    A["클라이언트"] --> B["Service의 준비된 대상"] --> C["주문 API v1과 v2"]
```

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 주문 42 조회**

```mermaid
sequenceDiagram
    participant A as 클라이언트
    participant B as Service의 준비된 대상
    participant C as 주문 API v1과 v2
    A->>B: 주문 42 조회
    B->>C: 아직 초기화 중인 v2에 전달
    C-->>A: 503 또는 준비된 v1의 200
```

각 요청 직전에 서버의 버전과 준비 상태를 바꿉니다. 두 번째 요청에서만 경로 선택이 다릅니다. 세 번째 요청은 두 경우 모두 v2에서 처리해야 합니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `readinessProbe` | 새 요청을 받아도 되는지 검사합니다. |
| `maxUnavailable: 0`, `maxSurge: 1` | 기존 가용 수를 유지하며 한 자리씩 더 만듭니다. 여유 자원이 필요합니다. |

## 5. LAB

### LAB 08-1. 주문 42 조회

저장소 루트에서 실행합니다. 먼저 두 번째 응답의 상태와 본문을 예상하세요. 같은 주문이 끝까지 42로 남아야 합니다.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 08
```

`early`의 가운데 응답은 `503, v2:starting`입니다. `gated`는 v1, v1, v2가 차례로 응답하고 세 요청 모두 200과 주문 42를 돌려줍니다. 마지막 버전까지 확인해야 배포가 멈춘 경우를 구별합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 프로세스에서 버전을 전환합니다. | 실제 HTTP를 사용하지만 Kubernetes 스케줄링은 생략합니다. | [선택 실습](../practice.md)에서 Service 경유 요청을 셉니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| v1만 계속 성공 | v2 준비 실패 또는 배치 공간 부족 | `kubectl describe pod`의 Unhealthy와 FailedScheduling 이벤트를 구분합니다. |

## 확인 문제

<details>
<summary>v1도 함께 실패한다면?</summary>
<p>두 버전이 공유하는 DB와 네트워크 상태를 조사합니다.</p>
</details>

<details>
<summary>준비 검사가 성공한 직후의 지연은?</summary>
<p>최초 조회와 후속 조회의 지연 시간을 따로 기록합니다.</p>
</details>

<details>
<summary>v2가 준비되지 않으면?</summary>
<p>진행을 멈추고 기존 버전이 실제로 응답하는지 확인합니다.</p>
</details>
