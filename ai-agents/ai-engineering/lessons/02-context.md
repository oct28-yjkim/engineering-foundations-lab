# 02. 대화가 길어지면 어떤 규정이 사라질까요?

[← 01강](01-structured-output.md) · [과정 안내](../README.md) · [03강 →](03-chunking.md)

고객이 행사 도서의 반품 기한과 서울 재고를 한꺼번에 물었습니다. 이전 대화에는 어제 재고가 2개라고 적혀 있고 방금 조회한 값은 7개입니다. **가장 최근 메시지만 남기면 두 질문에 모두 답할 수 있을까요?**

종이에 칸 여덟 개를 그려 보세요. 오래된 순서로 행사 규정 3칸, 어제 재고 2칸, 인사와 포장 이야기 4칸, 오늘 재고 2칸, 마지막 질문 2칸입니다. 다섯 묶음은 쪼개지 않습니다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 11단계 05강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/05-context-engineering/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 문맥 | 답할 때 펼쳐 둔 자료 | 이번 요청에 실제로 전달하는 질문과 근거입니다. |
| 입력 예산 | 책상 위 여덟 칸 | 선택한 자료의 비용 합이 넘지 않아야 하는 한도입니다. |
| 최신성 | 수정된 재고표 | 같은 사실을 가리킬 때 어느 시점의 값이 유효한지 판단하는 기준입니다. |

## 2. 구조

**그림 02-1. 물리 구조: 다섯 묶음의 칸 수를 합산**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["policy.py"]
    M -->|"선택"| D[("대화와 자료 목록")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 02-2. 논리 구조: 크기 제한 안에서 두 근거 고르기**

```mermaid
flowchart LR
    A["대화와 기록"] -->|"질문 우선"| B["질문 2칸"]
    B -->|"행사 조건 보존"| C["규정 3칸"]
    C -->|"최신 수량 포함"| D["서울 재고 2칸"]
```

`ask`는 마지막 질문, `live`는 오늘 확인한 재고입니다. `sale`은 행사 도서가 3일 이내라는 규정입니다. `old`는 어제 재고, `chat`은 인사와 포장 이야기입니다. 오늘 조회가 있으므로 우선순위 방식에서는 `old`를 제외합니다.

## 3. 동작 흐름

**그림 02-3. 동작 흐름: 최근순으로 채우면 규정이 빠지는 순간**

```mermaid
sequenceDiagram
    autonumber
    participant S as 선택기
    participant C as 여덟 칸
    S->>C: 질문 두 칸
    S->>C: 오늘 재고 두 칸
    S->>C: 포장 이야기 네 칸
    C-->>S: 남은 공간 없음
    Note over S: 기한을 확인할 규정이 빠짐
```

최근순은 끝에서부터 연속된 메시지를 넣습니다. 질문에 필요한 순서로 담으면 2 + 3 + 2 = 7칸입니다. 한 칸을 비웠는데도 두 근거가 모두 남습니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `NOTES` | 자료별 내용과 이 실습에서 정한 크기를 봅니다. |
| `select_context` | 최근순 또는 중요도순으로 묶음을 고릅니다. |
| `policy=ask` · `stock=check` | 남겨 둔 근거가 부족해 추가 확인이 필요한 항목입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문맥에 넣는 순서와 길이 → 최종 요청에 남은 규정 번호

1. **Skydive에 요청** “이 실습에서 ‘문맥에 넣는 순서와 길이’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 02-1. 여덟 칸을 두 방식으로 채우기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `used=8/8 notes=ask,live,chat`인지 확인하세요. “**최종 요청에 남은 규정 번호**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 두 근거와 질문을 담는 최소 칸 수는요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/policy.py)

### LAB 02-1. 여덟 칸을 두 방식으로 채우기

두 실행에서 가장 먼저 빠지는 자료의 이름을 비교하세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py recent
python3 -B ai-agents/ai-engineering/labs/shop.py priority
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
used=8/8 notes=ask,live,chat
policy=ask stock=live
used=7/8 notes=ask,sale,live
policy=known stock=live
```

최근순은 8칸을 꽉 채워도 규정이 없어 기한을 확인해야 합니다. 중요도순은 7칸에 규정과 오늘 수량을 담습니다. `policy=known`은 규정이 입력에 있다는 표시입니다.

### LAB 02-2. 여섯 칸으로 줄이기

질문과 규정을 먼저 넣고 오늘 재고 두 칸이 들어가는지 계산하세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py tight
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
used=5/6 notes=ask,sale
policy=known stock=check
```

5칸을 사용해 한 칸만 남습니다. 수량을 답하려면 지금 다시 조회하거나 두 질문을 나눠야 합니다. 어제의 2개를 대신 답하면 안 됩니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 비용 단위는 칸 | 실제 모델마다 토큰 분할이 다릅니다. | 운영 시에는 실제 요청을 토큰화하고 답변 공간도 남깁니다. |
| 우선순위 고정 | 다른 질문에서는 중요한 문서도 다릅니다. | 각 질문에 꼭 필요한 근거 목록을 먼저 정합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 기한을 자꾸 되물음 | 규정이 입력에서 잘림 | `notes`에 sale이 남았는지 봅니다. |
| 어제 수량을 말함 | 여러 시점의 값이 섞임 | 상품과 지점이 같은지 확인한 뒤 조회 시각을 비교합니다. |

## 확인 문제

<details>
<summary>두 근거와 질문을 담는 최소 칸 수는요?</summary>
<p>묶음을 쪼개지 않으면 7칸입니다.</p>
</details>

<details>
<summary>더 큰 입력을 쓰면 오래된 수량도 맞게 바뀌나요?</summary>
<p>크기 제한과 자료의 최신성은 따로 확인합니다.</p>
</details>

<details>
<summary>규정이 들어가면 답이 맞을까요?</summary>
<p>입력에 있어도 잘못 인용할 수 있어 05강에서 답변을 따로 채점합니다.</p>
</details>

이제 필요한 규정만 골라 가져오려 합니다. 긴 문서를 어디에서 잘라야 상품 종류와 반품 기한이 같이 남을까요?

---

[← 01강](01-structured-output.md) · [과정 안내](../README.md) · [03강 →](03-chunking.md)
