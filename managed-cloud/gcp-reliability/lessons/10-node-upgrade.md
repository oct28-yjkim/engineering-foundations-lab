# GCP 10. GKE 노드 교체와 파드 분산

[← 09강](09-shutdown.md) · [과정 안내](../README.md) · [11강 →](11-draining.md)

파드 네 개가 모두 Ready입니다. 각각 두 개씩 노드에 나뉘어 있을 때와 한 노드에 네 개가 몰린 경우의 노드 장애를 비교합니다.

**배치 모형 · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-upgrades)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 컨트롤 플레인 | 배치 담당자 | Kubernetes API 요청을 처리하고 파드를 실행할 노드를 정하는 등 클러스터를 관리합니다. |
| 서지 노드 | 교대용 예비 자리 | 기존 노드를 비우기 전에 추가로 확보하는 노드입니다. |
| PDB | 동시 퇴거 제한 | 노드 점검 등으로 퇴거 API를 사용할 때 동시에 중단할 수 있는 파드 수를 제한합니다. |

## 2. 구조

**물리 구조: 해당 없음** — 한 프로세스에서 배치 모형을 사용합니다. 아래는 분석할 서비스의 논리적 관계입니다.

**그림 10-2. 논리 구조: GKE 노드 교체와 파드 분산**

```mermaid
flowchart LR
    A["GKE 노드 풀"] --> B["노드 A와 B"] --> C["주문 파드 네 개"]
```

## 3. 동작 흐름

**그림 10-3. 동작 흐름: 노드 교체 요청**

```mermaid
sequenceDiagram
    participant A as GKE 노드 풀
    participant B as 노드 A와 B
    participant C as 주문 파드 네 개
    A->>B: 노드 교체 요청
    B->>C: 퇴거 허용 수 확인
    C-->>A: 새 위치에서 Ready 확인
```

준비된 네 개 중 최소 세 개를 유지하면 처음 허용되는 퇴거는 하나입니다. 노드가 갑자기 사라지면 그 노드의 모든 파드가 동시에 영향을 받습니다. 남은 개수와 남은 처리 용량도 다릅니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `kubectl get pods -o wide` | 파드가 배치된 노드를 확인합니다. |
| `kubectl get pdb` | 현재 허용된 중단 수를 봅니다. |
| `topologySpreadConstraints` | 호스트나 존 사이의 배치 편차를 제한합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　노드 교체 순서와 파드 분포 → 동시에 서비스할 수 있는 파드 수

1. **Skydive에 요청** “이 실습에서 ‘노드 교체 순서와 파드 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 10-1. 노드 교체 요청’입니다.
3. **결과 확인** **동시에 서비스할 수 있는 파드 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 최소 4개에서 안전한 교체 방법은?

실행기 계획 · 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 10-1. 노드 교체 요청

저장소 루트에서 실행합니다. 첫 실행은 최소 3개를 요구합니다. 다음에는 4개 모두를 유지하겠다고 설정합니다.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 10
```

### LAB 10-2. 조건 하나 바꾸기

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 10 --minimum 4
```

`evictions_allowed`가 1에서 0이 됩니다. 한 노드에 집중했을 때 생존 수는 0, 분산했을 때는 2로 같습니다. 유지보수가 멈추는 조건과 강제 장애의 영향은 서로 다릅니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 존 클러스터는 업그레이드 동안 관리 API가 중단될 수 있습니다. | 기존 워크로드는 대체로 계속 동작합니다. | 요청 성공률과 API 호출을 따로 관찰합니다. |
| PDB가 모든 중단을 막지는 못합니다. | 앱 롤링 업데이트와 노드 소실은 별도입니다. | [중단 유형](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)과 배포 전략을 확인합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| 교체가 멈춤 | 추가 노드 할당량 부족 또는 퇴거 제한 | GKE 작업 상태와 PDB의 ALLOWED DISRUPTIONS를 대조합니다. |

## 확인 문제

<details>
<summary>최소 4개에서 안전한 교체 방법은?</summary>
<p>수용 가능한 여유 용량과 준비된 추가 복제본을 먼저 확보합니다.</p>
</details>

<details>
<summary>두 노드가 한 존에 있으면?</summary>
<p>존 장애는 함께 겪을 수 있습니다.</p>
</details>

<details>
<summary>직접 VM 삭제는 퇴거와 같은가요?</summary>
<p>퇴거 API의 PDB 보장을 전제로 두면 안 됩니다.</p>
</details>
