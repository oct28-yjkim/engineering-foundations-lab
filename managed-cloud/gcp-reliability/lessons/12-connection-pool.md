# GCP 12. 배포 순간의 DB 연결 고갈

[← 11강](11-draining.md) · [과정 안내](../README.md) · [13강 →](13-schema.md)

평소 네 파드에서 연결 풀이 10개씩이면 DB 한도 50개 안에 들어옵니다. 운영 도구용 다섯 개를 남기고 배포를 시작하면 언제부터 부족할까요?

**용량 계산 · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://docs.cloud.google.com/sql/docs/postgres/manage-connections)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 커넥션 풀 | 공유 좌석 | 앱이 재사용하는 DB 연결 묶음입니다. |
| 연결 여유 | 빈 좌석 | 앱에 허용한 연결 수에서 최대 수요를 뺀 값입니다. 음수라면 그만큼 연결이 부족합니다. |

## 2. 구조

**물리 구조: 해당 없음** — 한 프로세스에서 용량 계산을 사용합니다. 아래는 분석할 서비스의 논리적 관계입니다.

**그림 12-2. 논리 구조: 배포 순간의 DB 연결 고갈**

```mermaid
flowchart LR
    A["주문 API 파드"] --> B["각 프로세스의 연결 풀"] --> C["Cloud SQL 연결 슬롯"]
```

## 3. 동작 흐름

**그림 12-3. 동작 흐름: 새 버전 하나 추가**

```mermaid
sequenceDiagram
    participant A as 주문 API 파드
    participant B as 각 프로세스의 연결 풀
    participant C as Cloud SQL 연결 슬롯
    A->>B: 새 버전 하나 추가
    B->>C: 기존 풀과 신규 풀이 공존
    C-->>A: 한도 초과 시 획득 대기
```

앱에 배정한 한도는 45개입니다. 기존 4개, 전환 중 5개, 종료 지연까지 겹친 6개 프로세스가 각각 풀을 채우는 경우를 계산합니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `SHOW max_connections` | 실습 DB의 실제 연결 한도를 봅니다. |
| `SELECT state, count(*) FROM pg_stat_activity GROUP BY state` | 사용 중과 대기 중 연결을 나눕니다. |

## 5. LAB

### LAB 12-1. 새 버전 하나 추가

저장소 루트에서 실행합니다. 기본 크기 10과 축소한 크기 7에서 headroom의 부호를 비교하세요.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 12
```

### LAB 12-2. 조건 하나 바꾸기

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 12 --pool 7
```

최대 수요 40, 50, 60개에 여유가 5, −5, −15개입니다. 풀을 7로 낮추면 여섯 프로세스에서도 여유가 3개입니다. 연결 대기 시간과 오류가 함께 줄었는지는 부하를 걸어 확인해야 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 50과 5는 가정입니다. | 계층별 예약 수와 다른 앱이 다릅니다. | 배치 작업과 다중 워커의 풀도 포함합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| 여유가 있는데 타임아웃 | 긴 트랜잭션 또는 잠금 대기 | 풀 획득 시간과 DB의 wait_event를 함께 확인합니다. |

## 확인 문제

<details>
<summary>풀 크기 8로 충분한가요?</summary>
<p>여섯 프로세스면 48개로 초과합니다.</p>
</details>

<details>
<summary>종료 중 파드도 셀까요?</summary>
<p>연결을 반환할 때까지 포함합니다.</p>
</details>

<details>
<summary>풀을 너무 줄이면?</summary>
<p>요청이 앱 내부에서 대기할 수 있습니다.</p>
</details>
