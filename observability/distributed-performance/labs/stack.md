# Docker Compose로 주문 한 건 추적하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 주문의 요청 ID → 각 서비스에서 걸린 시간과 중첩 구간

1. **Skydive에 요청** “이 문서에서 ‘같은 주문의 요청 ID’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **각 서비스에서 걸린 시간과 중첩 구간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[과정 목차](../README.md) · [실측 결과](validation.md) · [종합 장애 분석](../lessons/15-incident.md)

주문 조회가 느려졌을 때 같은 주문의 재고·결제 시간과 DB 연결 대기를 대조합니다. 수량은 3개, 금액은 18,000원입니다. 실제 결제와 재고 차감은 없습니다.

## 1. 준비와 실행

Linux 또는 WSL2의 Bash, 실행 중인 로컬 Docker 엔진과 Compose v2를 사용합니다. 처음에는 이미지와 Python 패키지를 내려받으므로 인터넷과 여유 디스크 공간이 필요합니다. 여러 컨테이너를 띄울 수 없다면 [기본 실습](../README.md#실습-준비)과 [측정 표](validation.md)를 사용하세요.

이 실습은 전용 프로젝트 `efl-dist-orders`를 사용합니다. 같은 이름의 프로젝트가 없는 환경에서 시작하세요. 예제용 비밀번호와 익명 조회를 사용하므로 로컬에서만 실행하고 외부에 포트를 열지 마세요. 저장소 **최상위 폴더**의 같은 터미널에서 다음 명령을 실행합니다.

```bash
docker compose version
source observability/distributed-performance/labs/env.sh
dp_stack up
dp_stack ps
dp_stack ready
```

`up`은 공용 애플리케이션 이미지를 빌드한 뒤 서비스를 시작합니다. 마지막 줄의 `127.0.0.1:포트` 앞에 `http://`를 붙여 Grafana를 엽니다. 포트를 다시 확인하려면 `docker compose -f observability/distributed-performance/labs/compose.yaml port grafana 3000`을 실행하세요. 게이트웨이와 Grafana의 호스트 포트는 매번 달라질 수 있습니다.

`ready` 응답의 `stock`과 `total`을 확인합니다. 시작 직후에는 로그 저장소와 Kafka가 준비될 때까지 잠시 기다리세요. WSL에서 터미널은 열어 두고, 분배와 지연 측정 중에는 다른 요청을 보내지 마세요.

## 2. 요청 경로

**그림 2-1. 물리 구조: 주문 조회와 비동기 처리 경로**

```mermaid
flowchart TB
    G["Nginx"] --> A["주문 API 세 대 중 한 대"]
    A --> S["재고 서비스"]
    A --> P["결제 금액 서비스"]
    S --> R["Redis"]
    P --> D["PostgreSQL"]
    X["실습 도구"] --> G
    X --> K["Kafka에 견적 발행"]
    K --> C["소비 결과 확인"]
```

재고와 결제는 병렬로 호출합니다. Kafka에는 `queue` 실습 때만 실습 도구가 견적을 보냅니다. 주문 API가 응답할 때 소비자의 완료를 기다리지 않습니다.

## 3. 느린 주문 구별하기

```bash
dp_stack incident
```

각 행은 일곱 건을 주문 API의 `elapsed_ms` 순으로 정렬한 뒤 꺼낸 네 번째 주문입니다. 세부 시간과 `trace_id`도 그 주문의 값입니다. [코드](probe.py)에서 선택 과정을 확인하세요.

| 순서 | 조건 | 관찰할 변화 |
| --- | --- | --- |
| normal | 재고 대기 40ms, SQL에 20ms 대기 | 재고가 늦게 도착 |
| pool | 연결 하나를 다른 작업이 약 80ms 점유 | wait_ms 증가 |
| both | 점유 유지, 재고 대기만 10ms로 단축 | 재고가 줄어도 전체 시간은 비슷 |
| sql | 점유 없이 SQL 안에서 100ms 대기 | sql_ms 증가 |
| normal | 최초 조건으로 복귀 | 수량과 합계, 최초 지연과 비교 |

기본 실습 `dp_lab incident`는 **느린 상태에서 출발**해 `pool`에서 대기를 줄입니다. 위 Compose 실습은 **정상 상태에서 출발**해 `pool`에서 대기를 만듭니다. 각각의 첫 행을 기준으로 비교하세요.

## 4. 같은 요청을 세 관점에서 확인하기

```bash
dp_stack signals
```

이 명령은 연결을 점유한 상태에서 **새 주문 한 건**을 보냅니다. 출력된 `trace_id`를 복사하세요. Grafana의 Explore에서 최근 15분을 선택합니다. 별도 대시보드 설치 없이 데이터 소스별로 조회합니다.

1. **Tempo**의 Trace ID 조회에 복사한 ID를 넣습니다. 주문 서버 1개, 두 HTTP 호출과 두 수신 작업, `stock.read`, `pool.acquire`, `db.query`를 확인합니다. Nginx에는 추적을 설정하지 않았습니다.
2. **Loki**에 아래 LogQL을 넣고 `TRACE_ID`를 방금 복사한 값으로 교체합니다. 세 서비스의 로그 본문에 같은 번호가 있어야 합니다.

```logql
{service=~"orders|stock|payment"} |= "TRACE_ID"
```

3. **Prometheus**에 아래 PromQL을 입력합니다. 성공한 주문의 누계가 보입니다. 수집 간격은 2초이고 요청마다 새 시계열을 만들지 않습니다. 다른 시점에 보낸 주문도 포함됩니다.

```promql
sum(shop_request_seconds_count{role="orders",code="200"})
```

`signals`는 세 저장소의 API를 직접 조회합니다. Tempo에서 작업 이름과 개수, Loki에서 서비스 이름, Prometheus에서 양수인 누계를 검사합니다. 특정 주문 한 건을 식별하는 자료는 트레이스와 로그입니다.

## 5. 분배·소비·부하 실험

아래 명령을 한 번에 하나씩 실행합니다.

```bash
dp_stack balance
dp_stack queue
dp_stack load
```

| 명령 | 검사 방법 | 다시 볼 강의 |
| --- | --- | --- |
| balance | 경로별 30건의 응답을 api1·2·3으로 나눠 10·10·10 → 24·3·3 → 10·10·10 확인 | [08 부하 분배](../lessons/08-balancing.md) |
| queue | 전용 토픽 order-probe의 현재 끝에서 시작해 견적 6건 발행. receipt-lab 그룹이 3건씩 순서를 검사하고 위치를 저장 | [10 Kafka 지연](../lessons/10-kafka.md) |
| load | k6에서 초당 5회씩 8초간 시작을 시도. 정답 검사 전부 통과, HTTP 실패 0, 시작 누락 0 확인 | [12 역압](../lessons/12-backpressure.md) |

`queue`는 기존 메시지를 건너뛰고 전용 그룹의 위치를 갱신합니다. 다른 생산자나 소비자와 함께 사용하지 마세요. `load` 직후 [03강의 PromQL](../lessons/03-histograms.md)로 지연 분포를 확인할 수 있습니다.

## 6. 문제 해결과 정리

| 증상 | 확인 방법 |
| --- | --- |
| Docker 연결 실패 | `docker info`로 로컬 엔진과 WSL 연동 상태 확인 |
| 컨테이너가 중단됨 | `dp_stack ps`와 `docker compose -f observability/distributed-performance/labs/compose.yaml logs --tail 30`으로 종료 원인 확인 |
| signals 또는 queue가 시작 직후 실패 | 서비스 준비와 시각 범위를 확인하고 30초 뒤 다시 실행 |
| 배정 건수가 예상과 다름 | 다른 브라우저 요청과 k6 부하를 멈춘 뒤 재측정 |

기록할 결과를 먼저 옮겨 두세요. 다음 명령은 이 실습 프로젝트의 컨테이너, 네트워크, 연결된 임시 볼륨을 정리합니다. 내려받은 이미지는 남습니다.

```bash
dp_stack down
dp_stack ps
```

남은 컨테이너 행이 없어야 합니다. [환경 함수](env.sh) · [Compose 설정](compose.yaml) · [서비스 코드](stack/shop.py) · [부하 검사](stack/check.js)
