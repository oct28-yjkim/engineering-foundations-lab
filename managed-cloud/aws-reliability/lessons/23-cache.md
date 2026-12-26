# AWS 23. 캐시 적중률은 99%인데 DB 조회는 왜 100번과 1번일까요?

[← AWS 기본 과정](../../aws/README.md) · [과정 안내](../README.md) · [24강 →](24-backlog.md)

한 서점에서 5,000원짜리 책의 가격을 만 번 조회했습니다. 그중 9,900번은 캐시에 가격이 있었습니다. 나머지 100명이 **첫 조회가 끝나기 전에** 똑같은 책을 찾았다면, 상품 테이블에서 가격을 몇 번 읽어야 할까요?

먼저 종이에 두 수를 적어 보세요. 캐시에서 값을 못 찾은 횟수와 DB에 실제로 보낸 조회 횟수입니다. 이번에는 모든 손님이 같은 가격을 받았는지도 함께 검사합니다.

[용어 사전](../glossary.md) · [Amazon Builders’ Library의 캐시 설계](https://builder.aws.com/content/3K9TeXp6strMiJ4vhakpRD7BQWO/caching-challenges-and-strategies) · [Valkey와 Redis OSS의 지표](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/CacheMetrics.Redis.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 캐시 | 계산대의 가격 메모 | 최근 조회한 값을 키로 찾아 다시 쓰는 저장소입니다. |
| 적중과 미적중 | 메모에 가격이 있음과 없음 | 찾는 값이 캐시에 있으면 적중, 없으면 미적중입니다. 앱이 처음 캐시를 조회한 시점을 기준으로 구분합니다. |
| 요청 병합 | 한 사람이 물어보고 함께 답 듣기 | 같은 키에 대한 조회가 진행 중이면 새로 조회하지 않고 먼저 시작한 요청의 결과를 함께 사용합니다. |
| 캐시 스탬피드 | 한꺼번에 몰린 문의 | 인기 키가 비거나 만료된 순간 여러 요청이 원본에 몰리는 현상입니다. |

## 2. 구조

**그림 23-1. 물리 구조: 한 프로세스에서 앱별 작업 목록을 분리**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["cache_lab.py"] -->|"가격 조회"| DATA[("메모리 SQLite와 공유 사전")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 23-2. 논리 구조: 서로 다른 두 조회 경로**

```mermaid
flowchart LR
    R["같은 책을 찾는 요청"] -->|"가격 확인"| C["공유 캐시"]
    C -->|"미적중"| P["앱별 진행 중인 조회"]
    P -->|"첫 요청만 조회"| D[("상품 테이블")]
    D -->|"5,000원 저장"| C
    P -->|"결과 공유"| W["기다리던 요청들"]
```

앱 네 곳은 같은 가격 메모를 봅니다. 다만 누가 가격을 물어보러 갔는지는 각자 기록합니다. 이 차이 하나가 세 번째 실험에서 중요합니다.

## 3. 동작 흐름

**그림 23-3. 동작 흐름: 책 한 권을 두 사람이 동시에 조회**

```mermaid
sequenceDiagram
    autonumber
    participant A as 손님 1
    participant B as 손님 2
    participant C as 앱
    participant D as 상품 DB
    A->>C: 책 가격 요청
    C->>D: 가격 조회 시작
    B->>C: 같은 책 가격 요청
    Note over C: 진행 중인 조회가 있어 대기
    D-->>C: 5000원
    C-->>A: 5000원
    C-->>B: 5000원
```

두 번째 손님이 왔을 때 캐시는 여전히 비어 있습니다. 두 사람 모두 미적중으로 세지만, 진행 중인 작업을 공유하면 SQL은 한 번만 실행됩니다. 첫 묶음이 전부 캐시를 확인할 때까지 DB 응답을 보류해 이 순서를 매번 재현합니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `--burst` | 첫 결과보다 먼저 도착하는 요청 수를 바꿉니다. 전체는 10,000건입니다. |
| `asyncio.Event` | 첫 묶음이 모두 도착해야 조회를 진행하도록 합니다. |
| `set_trace_callback` | SQLite가 실행한 SELECT 문을 셉니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 요청이 몰렸을 때 누락된 항목의 조회를 몇 개로 합치느냐가 DB 부하를 결정합니다.

1. **Skydive에 요청** “캐시 적중률이 99%인데 DB 조회는 왜 다를까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 적중 9,900건, 실패 100건을 고정하고 각자 조회, 앱 하나에서 합치기, 앱 네 개에서 합치기를 비교하세요. 아래 Python 예제를 실행하세요.
3. **결과 확인** 세 조건의 적중률은 모두 99%인데 SELECT는 100회, 1회, 4회입니다. 요청을 합치는 범위가 바뀌었습니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 적중률 외에 어떤 수치를 수집해야 DB 부하가 줄었는지 알 수 있을까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/cache_lab.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 23-1. 같은 적중률에서 조회 수 세기

네 앱에 차례로 나눠 보낸 요청 100건 중 각 앱의 첫 요청은 몇 건일지 예상하세요.

```bash
python3 managed-cloud/aws-reliability/labs/cache_lab.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
separate hit=9900 miss=100 rate=99.00% SELECT=100
one-app hit=9900 miss=100 rate=99.00% SELECT=1
four-apps hit=9900 miss=100 rate=99.00% SELECT=4
```

`separate`는 미적중 100건을 각각 읽습니다. `one-app`은 1건, `four-apps`는 앱별 한 건씩 총 4건을 읽습니다. 세 경우 모두 9,900 ÷ 10,000 = 99%입니다. 쿼리 수가 100분의 1이 됐으니 응답 시간도 100분의 1이 됐다고 말할 수 있을까요? 이 실험에서 시간은 재지 않았습니다.

### LAB 23-2. 첫 손님이 둘뿐이라면

앱은 그대로 네 곳입니다. 첫 묶음만 둘로 줄여 보세요.

```bash
python3 managed-cloud/aws-reliability/labs/cache_lab.py --burst 2
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
separate hit=9998 miss=2 rate=99.98% SELECT=2
one-app hit=9998 miss=2 rate=99.98% SELECT=1
four-apps hit=9998 miss=2 rate=99.98% SELECT=2
```

`four-apps`에서 SELECT가 2회입니다. 일감을 받은 앱이 두 곳뿐입니다. 이 조건에서는 첫 묶음의 크기와 앱 수 중 작은 값이 조회 수가 됩니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 가격 하나만 조회 | 지점·화폐에 따라 값이 다를 수 있습니다. | 서로 같은 결과를 받아야 하는 요청끼리만 키를 공유하세요. |
| 빈 캐시로 시작 | 실제 만료 시각과 네트워크는 모형에 없습니다. | 동시에 여러 키가 만료되는 상황과 한 키에 몰리는 상황을 구분하세요. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 적중률이 높은데 DB가 바쁨 | 인기 상품의 미적중이 한순간에 몰림 | 짧은 구간별 미적중 수와 상품 조회 SQL 수를 같이 봅니다. |
| 앱 증설 직후 조회가 늘어남 | 병합 목록은 앱마다 따로 있음 | 같은 상품의 첫 조회를 앱 인스턴스별로 세어 봅니다. |

### AWS에서 확인할 두 기록

[ECS 태스크](../../aws/lessons/14-ecs-fargate.md) 수가 바뀐 구간을 고릅니다. ElastiCache의 `CacheHits`와 `CacheMisses`는 캐시 엔진의 키 조회 수입니다. 앱에서 [RDS](../../aws/lessons/04-rds.md)로 보낸 상품 조회 수를 같은 구간에 붙이세요. 두 지표의 집계 대상이 같은지 먼저 확인해야 합니다.

## 확인 문제

<details>
<summary>가격을 기다린 99명도 적중일까요?</summary>
<p>처음 확인했을 때 값이 없으므로 미적중입니다.</p>
</details>

<details>
<summary>이미 값이 채워진 뒤 100명이 왔다면요?</summary>
<p>값이 유효한 동안 추가 DB 조회는 0회입니다.</p>
</details>

<details>
<summary>100명이 서로 다른 책을 찾는다면요?</summary>
<p>각각 다른 키이므로 한 조회로 합칠 수 없습니다.</p>
</details>

이제 가격을 알아낸 손님들이 주문을 넣습니다. 배송 프로그램을 1분만 멈추면 언제 평소로 돌아올까요?

[← AWS 기본 과정](../../aws/README.md) · [과정 안내](../README.md) · [24강 →](24-backlog.md)
