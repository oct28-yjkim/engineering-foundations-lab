# Amazon Connect 01. 반품 1번을 누르면 어디로 갈까요?

[← 입문](../README.md) · [학습 순서](../README.md) · [2강 →](02-routing.md)

오전 10시, 서점에 전화를 걸었습니다. “반품은 1번, 배송은 2번입니다.” 1번을 누르자 음악이 나옵니다. 저녁 8시에 똑같이 1번을 눌렀더니 내일 다시 전화해 달라는 안내가 나옵니다. 전화번호는 같은데 무엇이 달라졌을까요?

[가상 서점](../labs/bookshop.html) · [용어 사전](../glossary.md) · [결과와 해설](#result)

## 1. 쉬운 말로 먼저

[Amazon Connect Customer](https://docs.aws.amazon.com/connect/latest/adminguide/what-is-amazon-connect.html)는 전화와 채팅 같은 여러 수단으로 고객을 응대할 수 있는 클라우드 고객센터 서비스입니다. 서점 관리자는 센터의 사용자, 전화번호와 응대 절차를 한곳에서 설정합니다. 이 관리 공간을 **인스턴스**라고 부릅니다. EC2에서 말하는 가상 서버와 구별해 두세요.

‘고객이 들어오는 수단’을 **채널**, ‘이번에 들어온 전화 한 건’을 **문의(Contact)**라고 부릅니다. 같은 사람이 아침과 저녁에 따로 전화를 걸었다면 두 건입니다. 두 전화가 같은 번호에 연결된 **흐름(Flow)**에서 시작해도, 흐름이 시간을 확인하면 다른 안내를 들려줄 수 있습니다.

## 2. 구조

**그림 01-1. 물리 구조: 고객 전화기와 상담원 컴퓨터 사이**

```mermaid
flowchart TB
    C["고객 전화기"] --> P["서점 대표번호"]
    P --> I["AWS의 서점 고객센터"]
    I --> A["지수의 브라우저와 헤드셋"]
```

관리자가 [게시한 흐름을 전화번호에 연결](https://docs.aws.amazon.com/connect/latest/adminguide/associate-claimed-ported-phone-number-to-flow.html)해 두면 그 번호로 걸려 온 전화가 해당 절차를 시작합니다. 안내를 들려주고 고객의 선택을 받는 방식을 **자동 음성 응답(IVR)**이라고 합니다.

**그림 01-2. 논리 구조: 같은 1번에서 갈라지는 두 경로**

```mermaid
flowchart TB
    K["반품 1번"] --> Q["목적지를 반품으로 설정"]
    Q --> H{"반품팀 영업시간인가?"}
    H -->|예| T["대기열로 전송 시도"]
    H -->|아니요| C["다음 영업시간 안내 후 종료"]
    T -->|성공| W["반품 대기열에서 기다림"]
    T -->|정원 초과| F["혼잡 안내"]
```

가상 서점은 반품팀이 오전 9시부터 오후 6시 직전까지 일한다고 정했습니다. **대기열(Queue)**은 아직 연결되지 않은 문의가 기다리는 곳입니다. 영업시간이 끝났을 때 종료하는 것은 서점에서 정한 처리 방법입니다.

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 고객이 대기 음악을 듣기까지**

```mermaid
sequenceDiagram
    participant C as 고객
    participant F as 수신 흐름
    participant Q as 반품 대기열
    F->>C: 반품 1번, 배송 2번
    C->>F: 1번
    F->>F: 목적지와 영업시간 확인
    F->>Q: 문의 전송
    Q-->>C: 대기 중 안내
```

1번을 누르는 순간에는 **어디로 보낼지** 정할 수 있습니다. 실제로 문의가 대기열에 들어가려면 전송이 성공해야 합니다. 여기까지 성공해도 상담원이 받았는지는 아직 모릅니다.

## 4. 기능 한눈에

흐름 편집기의 각 단계를 블록이라고 합니다. 아래 링크에서 AWS가 보여 주는 실제 설정 화면을 볼 수 있습니다.

| 블록 | 서점에서 하는 일 |
| --- | --- |
| [Get customer input](https://docs.aws.amazon.com/connect/latest/adminguide/get-customer-input.html) | 전화 키 입력 신호(DTMF)를 받아 1번과 2번을 나눕니다. |
| [Set working queue](https://docs.aws.amazon.com/connect/latest/adminguide/set-working-queue.html) | 1번이면 목적지를 `returns`로 정합니다. |
| [Check hours of operation](https://docs.aws.amazon.com/connect/latest/adminguide/check-hours-of-operation.html) | 여기서는 별도 일정을 지정하지 않고 선택한 대기열의 영업시간을 확인합니다. |
| [Transfer to queue](https://docs.aws.amazon.com/connect/latest/adminguide/transfer-to-queue.html) | 문의를 보냅니다. 가득 찼을 때와 전송 오류가 났을 때의 경로도 정합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 1번은 담당 팀을 정합니다. 실제로 문의를 전달하려면 영업시간과 대기열 여유를 차례로 확인합니다.

1. **Skydive에 요청** “반품 1번을 누르면 무조건 대기열에 들어갈까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** [가상 서점](../labs/bookshop.html)을 여세요. ‘영업 중’으로 ‘반품 1번’을 누르세요. ‘처음부터’를 누르고 시간만 ‘마감 후’로 바꿔 같은 번호를 누르세요. 두 화면의 03과 04를 비교하세요.
3. **결과 확인** 영업 중에는 ‘반품 · 대기’와 ‘수락 전’이 보입니다. 마감 후에는 ‘진입 안 함’과 ‘알림 없음’이 보입니다. Python 예제의 queued와 closed에 해당합니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 두 번 모두 반품을 선택했습니다. 어느 단계에서 경로가 갈렸고, 마감 후에 상담원을 더 배치하면 달라질까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 01-1. 영업 중과 마감 후를 비교하기

[가상 서점](../labs/bookshop.html)에서 **반품 1번**을 누르고 고객에게 들리는 문장을 읽어 보세요. **처음부터**를 누르고 영업시간을 **마감 후**로 바꿔 같은 동작을 반복합니다. 어느 쪽에 상담 수락 버튼이 나타날까요?

코드로 확인하려면 저장소 최상위에서 Python 3.10 이상으로 실행하세요. 입력은 차례로 반품, 배송, 마감 후 반품, 대기열이 꽉 찬 반품, 잘못 누른 9번입니다.

```bash
python3 -B managed-cloud/connect/labs/desk.py 01
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
1 returns / queued
2 shipping / queued
1 returns / closed
1 returns / at-capacity
9 ask-again
```

첫 줄은 반품 대기열에 들어갔습니다. 셋째 줄은 같은 번호를 눌렀지만 영업시간 확인에서 멈췄습니다. 넷째 줄은 영업 중이지만 전송할 때 자리가 없어 혼잡을 안내합니다. 마지막은 고객에게 다시 묻는 예시입니다.

</details>

## 6. 제약사항과 주의점

- 이 예제는 전화 키로 분기합니다. “반품이요”라는 말을 인식하려면 Amazon Lex 같은 대화 기능을 연결할 수 있습니다. 채팅에서 같은 입력 블록을 쓸 때는 [채널별 지원 조건](https://docs.aws.amazon.com/connect/latest/adminguide/get-customer-input.html)을 확인합니다.
- 영업 여부와 상담원의 자리는 따로 확인해야 합니다. 반품팀이 근무 중이어도 전원이 통화 중일 수 있습니다.

## 7. 문제 해결

| 증상 | 먼저 확인할 곳 |
| --- | --- |
| 새 안내를 만들었는데 예전 메뉴가 들림 | 흐름을 게시했는지, 전화한 번호에 그 흐름이 연결됐는지 확인합니다. |
| 오전인데 마감 안내가 들림 | 시간 확인 블록이 참조하는 일정과 시간대, 휴일 예외를 확인합니다. |
| 대기 음악만 길게 들림 | 문의가 들어간 대기열과 [상담원 배정 조건](02-routing.md)을 대조합니다. |

## 확인 문제

<details markdown="1">
<summary>1번을 눌렀다는 사실만으로 대기열에 들어갔다고 볼 수 있나요?</summary>

영업시간 확인과 전송 결과가 더 필요합니다. 선택과 전송은 별개입니다.

</details>

<details markdown="1">
<summary>새벽에도 영업 중으로 처리해야 한다면요?</summary>

먼저 해당 팀의 운영 정책을 확인합니다. 24시간 상담이 가능한 팀이라면 흐름에서 참조하는 일정과 실제 인력 배치를 맞춥니다.

</details>

<details markdown="1">
<summary>반품과 배송을 같은 번호로 받을 수 있나요?</summary>

가능합니다. 한 수신 흐름에서 두 입력에 서로 다른 대기열을 지정합니다.

</details>

[독립 실행 문제](../labs/basics.md#local-01) · [실습 코드](../labs/desk.py) · [검증 범위](../labs/validation.md) · [2강 →](02-routing.md)
