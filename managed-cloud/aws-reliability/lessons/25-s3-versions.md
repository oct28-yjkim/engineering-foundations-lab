# AWS 25. 어제 올린 매출 파일을 다시 읽었는데 왜 오늘 금액이 나올까요?

[← 24강](24-backlog.md) · [과정 안내](../README.md) · [26강 →](26-outbox.md)

어제 파일에는 3,000원, 5,000원, 10,000원이 있었습니다. 오늘 마지막 줄을 13,000원으로 고쳐 같은 이름으로 올렸습니다. 그런데 **어제 업로드 알림**이 오늘 도착했습니다. 그 작업의 합계는 18,000원일까요, 21,000원일까요?

우리 서점은 정정 이력까지 보관하므로 업로드마다 보고서가 한 장씩 필요합니다. 먼저 어떤 파일을 읽을지 정하고, 같은 알림이 또 오면 보고서를 어떻게 할지 결정해 봅시다.

[용어 사전](../glossary.md) · [Builder Center의 S3 재처리 사례](https://builder.aws.com/content/3LYK6bYasNwYSqcA50CuWL8UT8Y/process-the-right-file-version-aware-s3-workflows-that-survive-retries) · [객체 버전 조회](https://docs.aws.amazon.com/AmazonS3/latest/userguide/RetrievingObjectVersions.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 객체 키 | 파일에 붙인 이름 | 버킷 안에서 객체를 찾는 문자열입니다. |
| 버전 ID | 같은 책의 판 번호 | 버전 관리가 켜진 버킷에서 특정 객체 버전을 가리킵니다. |
| 재처리 | 같은 주문표를 다시 확인 | 이미 처리한 입력으로 작업을 다시 실행하는 일입니다. 결과를 구분하려면 입력의 버전을 알아야 합니다. |

## 2. 구조

**그림 25-1. 물리 구조: Python 메모리에 원본 두 개 보관**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["versions.py"] -->|"CSV 읽기와 합산"| DATA[("두 버전과 결과를 담은 사전")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 25-2. 논리 구조: 같은 키에서 달라지는 입력**

```mermaid
flowchart LR
    E["늦게 도착한 v1 알림"] -->|"키만 사용"| V2["현재 버전 v2"]
    E -->|"키와 버전 사용"| V1["원래 버전 v1"]
    V1 -->|"합산"| A["18,000원"]
    V2 -->|"합산"| B["21,000원"]
```

`daily/order totals.csv`라는 같은 키 아래에 두 파일이 있습니다. 예제에서는 버전을 `v1`, `v2`로 짧게 표시했습니다. 실제 S3 버전 ID는 정렬해서 순서를 알아낼 수 있는 번호로 취급하지 않습니다.

## 3. 동작 흐름

**그림 25-3. 동작 흐름: 수정본 알림이 먼저 도착할 때**

```mermaid
sequenceDiagram
    autonumber
    participant E as 알림
    participant W as 집계 프로그램
    participant S as 원본
    participant R as 보고서
    E->>W: v2 도착
    W->>S: 키와 v2로 읽기
    W->>R: v2 합계 21000원
    E->>W: 뒤늦은 v1 도착
    W->>S: 키와 v1으로 읽기
    W->>R: v1 합계 18000원
    E->>W: v1 재전송
    W->>R: 같은 보고서 확인 후 재사용
```

읽을 때는 버킷·키·버전을 고정합니다. 쓸 때는 여기에 집계 코드의 버전 `sum-1`도 넣습니다. 계산 규칙이 바뀐 날에는 `sum-2`로 구분해 이전 결과를 보존할 수 있습니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `unquote_plus` | 이벤트의 `daily%2Forder+totals.csv`를 원래 키로 복원합니다. |
| `--pin` | 알림의 버전을 고정합니다. 버전이 빠졌거나 `null`이면 중단합니다. |
| `write` · `reuse` | 처음 저장한 결과와 기존 결과의 재사용을 구분합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　저장한 키와 버전 번호 → 재처리한 파일의 내용

1. **Skydive에 요청** “이 실습에서 ‘저장한 키와 버전 번호’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 25-1. 키만 넘기기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `event=v2 read=v2 won=21000 result=write`인지 확인하세요. “**재처리한 파일의 내용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 최신판 한 장만 필요하다면요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/versions.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 25-1. 키만 넘기기

알림이 v2, v1, v1 순서로 옵니다. 두 번째 줄의 `event`와 `read`를 비교하세요.

```bash
python3 managed-cloud/aws-reliability/labs/versions.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
event=v2 read=v2 won=21000 result=write
event=v1 read=v2 won=21000 result=reuse
event=v1 read=v2 won=21000 result=reuse
reports=1
```

세 번 모두 오늘 파일을 읽어 21,000원이 나옵니다. 보고서는 한 장입니다. 최신 파일을 정확히 읽었어도 어제 정산 요청은 충족하지 못했습니다.

### LAB 25-2. 알림의 버전까지 넘기기

입력과 순서는 그대로 두고 읽기 방식만 바꿉니다.

```bash
python3 managed-cloud/aws-reliability/labs/versions.py --pin
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
event=v2 read=v2 won=21000 result=write
event=v1 read=v1 won=18000 result=write
event=v1 read=v1 won=18000 result=reuse
reports=2
```

두 번째 합계는 18,000원입니다. 세 번째는 같은 결과를 재사용합니다. 보고서가 두 장이어도 오늘 매출로 둘을 더하면 안 됩니다. 같은 매출의 서로 다른 판입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 과거 버전을 유지해야 함 | 버전이 없거나 이미 삭제되면 고정한 입력을 읽을 수 없습니다. | 원본 보존 기간과 재처리 기한을 맞추고 누락된 버전은 별도 처리합니다. |
| 로컬에서는 순차 처리 | 동시 쓰기 경쟁을 재현하지 않습니다. | 저장 시 조건부 쓰기를 사용하고 이미 있는 결과의 입력과 계산 버전을 비교합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 과거 합계가 최신 금액으로 바뀜 | 조회할 때 키만 전달 | 알림과 읽은 객체의 버전 ID를 대조합니다. |
| 파일이 있는데 키를 찾지 못함 | 공백과 더하기 기호를 혼동 | 원본 이벤트 키와 한 번 디코딩한 키를 각각 기록합니다. |

### S3에 연결할 때

[AWS 15의 S3 데이터](../../aws/lessons/15-glue-athena.md)를 버전별로 처리한다면 [S3 알림 형식](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-content-structure.html)에서 `s3.object.versionId`를 확인하고 `GetObject`에 `VersionId`를 전달합니다. [알림은 중복될 수 있으므로](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html) 같은 결과 키에 [조건부 쓰기](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)를 적용합니다. `If-None-Match: *`는 기존 객체를 보호하지만 그 내용까지 확인해 주지는 않습니다.

## 확인 문제

<details>
<summary>최신판 한 장만 필요하다면요?</summary>
<p>현재 버전을 처리하는 방식도 맞을 수 있습니다. 늦은 작업이 최신 결과를 덮지 않도록 발행 조건도 정해야 합니다.</p>
</details>

<details>
<summary>알림 세 번이 매출 세 건을 뜻하나요?</summary>
<p>여기서는 원본 두 판과 중복 알림 한 건입니다.</p>
</details>

<details>
<summary>집계 코드 버전을 결과 키에 넣는 이유는요?</summary>
<p>같은 원본을 다른 계산 규칙으로 처리한 결과를 따로 보존하기 위해서입니다.</p>
</details>

이 실습에는 적어도 알림이 도착했습니다. 주문 저장 직후 프로그램이 멈춰 알림 자체가 만들어지지 않았다면 어떻게 찾을까요?

[← 24강](24-backlog.md) · [과정 안내](../README.md) · [26강 →](26-outbox.md)
