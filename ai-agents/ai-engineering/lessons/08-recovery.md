# 08. 재개 버튼을 눌러도 예약이 한 건만 남을까요?

[← 07강](07-approval.md) · [과정 안내](../README.md) · [09강 →](09-receipt.md)

‘예약하기’를 누른 뒤 화면이 멈췄습니다. 직원 화면에는 이미 두 개를 예약한 내역이 보입니다. 고객이 다시 눌렀을 때 **기존 예약 번호를 돌려줄지, 두 개를 더 잡을지** 어떻게 판단할까요?

서울 재고 7개에서 시작합니다. 이번에는 재시도를 두 번 받아도 재고 부족으로 우연히 막히지 않도록 한 번에 2개씩 예약합니다. 고객이 하려는 일은 한 건입니다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 15단계 12강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/12-durable-execution/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 멱등 키 | 같은 접수표의 번호 | 재시도해도 같은 업무 요청임을 식별할 값입니다. |
| 커밋 | 장부 확정 | DB가 변경을 반영하는 시점입니다. 고객이 답을 받은 시점과 다를 수 있습니다. |
| 재개 | 이전 접수표로 이어가기 | 저장한 결과를 확인한 뒤 남은 작업을 결정합니다. |

## 2. 구조

**그림 08-1. 물리 구조: 두 연결로 같은 예약 파일 열기**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["booking.py"]
    M -->|"종료 후 같은 파일 다시 열기"| D[("임시 폴더의 shop.db")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 08-2. 논리 구조: 업무 번호와 저장된 결과 대조**

```mermaid
flowchart LR
    K["요청 번호"] -->|"예약 조회"| D[("booking")]
    D -->|"번호와 내용 일치"| R["기존 번호 반환"]
    D -->|"번호만 일치"| X["내용 충돌"]
    D -->|"새 번호"| N["재고 확인 후 새 예약"]
```

고객 요청 번호 `R42`와 DB가 부여한 예약 번호 `1`은 역할이 다릅니다. 재시도하는 쪽은 응답을 받지 못해도 `R42`를 알고 있어야 합니다. `booking.request_key`의 고유 제약은 한 요청 번호로 여러 행이 생기지 않게 합니다.

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 저장 후 응답을 잃고 같은 키로 다시 요청**

```mermaid
sequenceDiagram
    autonumber
    participant A as 첫 연결
    participant D as SQLite 파일
    participant B as 두 번째 연결
    A->>D: R42 두 개 예약 및 커밋
    Note over A: 응답을 버리고 연결 닫기
    B->>D: R42로 기존 내역 조회
    D-->>B: 예약 1번과 기존 내용
    Note over B: 내용이 같아 차감 생략
```

`BEGIN IMMEDIATE`로 쓰기 트랜잭션을 시작하고 기존 키부터 조회합니다. 같은 키와 내용이면 기존 결과를 반환하고, 키가 같지만 수량 등이 다르면 `conflict`로 멈춥니다. 새 요청일 때만 차감과 삽입을 함께 커밋합니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `resume(path, same_key)` | 첫 연결을 닫고 새 연결을 열어 재시도를 재현합니다. |
| `created-2` | 기존 예약과 별개로 두 번째 예약이 생겼습니다. |
| `reused-1` | 이미 저장된 1번을 찾아 다시 돌려줬습니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 요청의 중단과 재개 → 다시 연 DB의 예약 수와 재고

1. **Skydive에 요청** “이 실습에서 ‘같은 요청의 중단과 재개’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 08-1. 새 요청으로 다시 승인하면’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `reply-lost bookings=1 stock=5`인지 확인하세요. “**다시 연 DB의 예약 수와 재고**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 처음부터 한 번에 다섯 개를 예약하면 어떤 함정이 있나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/booking.py)

### LAB 08-1. 새 요청으로 다시 승인하면

첫 응답을 버립니다. 이번에는 고객이 재개하는 대신 별도 번호 R43으로 새 요청을 승인했다고 가정합니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py new-key
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
reply-lost bookings=1 stock=5
created-2 bookings=2 stock=3
```

R42와 R43은 별개로 접수됩니다. 장부에는 2건이 남고 재고는 7 − 2 − 2 = 3개입니다. 같은 상품과 수량만으로 재시도라고 단정할 수도 없습니다.

### LAB 08-2. 처음 번호를 유지하면

별도 임시 파일에 같은 첫 주문을 넣고 이번에는 R42를 다시 보냅니다. 두 줄에서 예약 건수와 재고를 모두 확인하세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py reopen
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
reply-lost bookings=1 stock=5
reused-1 bookings=1 stock=5
```

새 연결이 예약 1번을 찾아 반환합니다. 재고는 5개, 예약은 한 건입니다. 두 경우 모두 명령이 끝나면 이 실습에서 만든 임시 DB를 정리합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 연결을 닫아 재개를 모형화 | 전원 장애나 네트워크 장비를 시험한 것은 아닙니다. | 커밋 전 실패와 커밋 뒤 응답 유실을 구분합니다. |
| 예약과 재고가 같은 DB에 있음 | 외부 배송이나 결제는 함께 커밋되지 않습니다. | 외부에도 같은 요청 번호와 결과 조회 수단을 설계합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 재개할 때마다 예약이 늘어남 | 재시도에서 새 요청 번호 생성 | 처음과 나중의 업무 번호를 대조합니다. |
| 같은 번호인데 conflict | 수량이나 대상이 달라짐 | 저장된 지점·품목·수량과 현재 요청을 비교합니다. |

## 확인 문제

<details>
<summary>처음부터 한 번에 다섯 개를 예약하면 어떤 함정이 있나요?</summary>
<p>두 번째 예약은 재고 부족으로 막힙니다. 한 건만 남아도 중복 방지 덕분인지 알 수 없습니다.</p>
</details>

<details>
<summary>기존 결과를 조회하기 전에 재고부터 검사하면요?</summary>
<p>이미 성공한 예약도 현재 재고가 적다는 이유로 잘못 거절할 수 있습니다.</p>
</details>

<details>
<summary>이 실험에서 복구를 판단하는 증거는요?</summary>
<p>두 번째 연결이 기존 번호를 반환하고 예약 행 수와 재고가 그대로여야 합니다.</p>
</details>

[AWS 아웃박스 실습](../../../managed-cloud/aws-reliability/lessons/26-outbox.md)으로 이어서 예약한 사실을 다른 시스템에 전달해 보세요. 직접 검증할 범위를 정하고 싶다면 [MCP 권한·복구 프로젝트](../../../capstones/mcp-tool-boundary-recovery.md)가 다음 단계입니다.

---

[← 07강](07-approval.md) · [과정 안내](../README.md) · [09강 →](09-receipt.md)
