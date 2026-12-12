# GCP 16. 자동 확장이 DB에 주는 부하

[← 15강](15-retry.md) · [과정 안내](../README.md) · [17강 →](17-canary.md)

앱 CPU가 높아 파드를 늘렸더니 DB 연결 오류가 급증합니다. CPU를 낮추기 위해 필요한 파드 수와 DB가 감당할 수 있는 파드 수를 함께 계산합니다.

**용량 계산 · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| HPA | 수요에 맞춘 증원 | 실제 CPU 사용률 같은 지표를 목표값과 비교해 필요한 파드 수를 조절합니다. |
| 목표 사용률 | 증원 기준 | CPU 요청량에 대한 사용 비율의 목표입니다. |

## 2. 구조

**물리 구조: 해당 없음** — 한 프로세스에서 용량 계산을 사용합니다. 아래는 분석할 서비스의 논리적 관계입니다.

**그림 16-2. 논리 구조: 자동 확장이 DB에 주는 부하**

```mermaid
flowchart LR
    A["CPU 지표"] --> B["HPA와 Deployment"] --> C["복제본별 DB 연결 풀"]
```

## 3. 동작 흐름

**그림 16-3. 동작 흐름: 평균 사용률 90% 관찰**

```mermaid
sequenceDiagram
    participant A as CPU 지표
    participant B as HPA와 Deployment
    participant C as 복제본별 DB 연결 풀
    A->>B: 평균 사용률 90% 관찰
    B->>C: 목표 60%에 맞춰 네 개를 여섯 개로 증원
    C-->>A: DB 연결 한도와 비교
```

현재 수에 현재 사용률을 곱하고 목표 사용률로 나눠 올림합니다. 모든 파드에 지표가 있다는 단순 모형입니다. 이후 배포로 한 개가 더 늘어날 때를 계산합니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `kubectl describe hpa` | 목표값과 마지막 확장 이유를 확인합니다. |
| `maxReplicas` | 자동 확장의 상한입니다. 배포 중의 추가 파드는 별도로 고려합니다. |

## 5. LAB

### LAB 16-1. 평균 사용률 90% 관찰

저장소 루트에서 실행합니다. 연결 예산 45개를 두고 풀 크기만 바꿔 봅니다. 목표 복제본 수가 바뀔지도 예측하세요.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 16
```

### LAB 16-2. 조건 하나 바꾸기

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 16 --pool 6
```

`desired`는 6으로 같습니다. 기본 풀은 최대 70개를 요구합니다. 한 파드당 6개로 줄이면 일곱 파드가 42개를 사용하며 여유가 3개입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 실제 HPA에는 허용 오차와 안정화 정책이 있습니다. | 미수집 지표와 준비 상태도 영향을 줍니다. | 확장 이벤트와 DB 대기를 같은 시간축에서 봅니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| CPU가 낮아졌는데 지연 증가 | DB 연결 획득 대기 또는 잠금 | DB 풀 대기 시간과 잠금 보유 세션을 대조합니다. |

## 확인 문제

<details>
<summary>풀 7이면 어떤가요?</summary>
<p>여섯 개에는 충분하지만 추가 파드가 있으면 49개입니다.</p>
</details>

<details>
<summary>최대치를 낮추면 끝날까요?</summary>
<p>거부율과 대기열도 점검합니다.</p>
</details>

<details>
<summary>CPU 요청량이 비어 있다면?</summary>
<p>사용률을 산출할 수 있는지 확인합니다.</p>
</details>
