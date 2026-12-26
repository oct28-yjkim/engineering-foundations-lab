# Bedrock 34. 작은 모델이 큰 모델의 실수까지 배웠다면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**모델 증류** · 큰 모델은 대부분의 주문을 잘 처리하지만 파손 예외 한 건을 틀립니다. 작은 모델의 답이 큰 모델과 같다는 사실만으로는 품질을 판단하기 어렵습니다.

## 1. 쉬운 말로 먼저

- **교사 모델** — 학습용 응답을 생성하는 모델
- **학생 모델** — 생성한 예시로 맞춤화하는 더 작은 모델

## 2. 구조

**그림 34-1. 물리 구조: 업무별 질문에서 학생 모델까지**

```mermaid
flowchart TB
    A["업무별 질문"] --> B["Bedrock 증류 작업"]
    B --> C["학생 모델"]
```

**그림 34-2. 논리 구조: 독립 정답 기준을 통과했나?**

```mermaid
flowchart LR
    R{"독립 정답 기준을 통과했나?"} -->|예| Y["지연과 비용 비교"]
    R -->|아니요| N["오답 유형 보완"]
```

## 3. 동작 흐름

**그림 34-3. 동작 흐름: 질문 준비 · 증류 설정 · 독립 채점**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 증류 작업
    A->>A: 질문 준비
    A->>B: 증류 설정
    B-->>A: 처리 결과
    A->>A: 독립 채점
```

1. **질문 준비** — 일반·행사·파손 질문을 실제 빈도와 위험도에 맞춰 섞습니다. 정답이 있는 시험 세트를 먼저 분리합니다.
2. **증류 설정** — 콘솔에서 지원 교사와 학생 조합을 확인하고 입력 프롬프트의 S3 위치와 역할을 지정합니다. 교사 응답 생성과 학생 학습이 포함된 작업 상태를 추적합니다.
3. **독립 채점** — 같은 시험 문제에서 원래 학생, 증류 후 학생과 교사를 별도로 채점합니다. 정답률과 교사 일치율, 지연 및 예상 비용을 각각 남깁니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListModelCustomizationJobs` · `GetModelCustomizationJob` |
| 판단 기준 | 독립 정답 기준을 통과했나? |
| 조건을 충족하면 | 지연과 비용 비교 |
| 조건을 충족하지 않으면 | 오답 유형 보완 |

작업을 만들기 전 [증류용 데이터 준비](https://docs.aws.amazon.com/bedrock/latest/userguide/distillation-prepare-datasets.html)에서 지원 입력 형식을 대조하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　학습에 사용한 답과 독립 정답 → 학생 모델이 따라 한 오답

1. **Skydive에 요청** “이 실습에서 ‘학습에 사용한 답과 독립 정답’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 34-1. 독립 채점’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `3 / 3`인지 확인하세요. “**학생 모델이 따라 한 오답**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 가장 중요한 대조군은 무엇인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 34-1. 독립 채점

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
gold = [3,7,0]
teacher = [3,7,3]
student = [3,7,3]
for reference in [teacher,gold]:
    print(sum(x == y for x,y in zip(student,reference,strict=True)), "/", len(gold))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
3 / 3
2 / 3
```

마지막 0은 파손으로 별도 처리할 예외입니다. 두 모델이 똑같이 틀려도 일치율은 100%입니다.

</details>

### LAB 34-2. 요청과 설정 읽기

증류 작업의 이름을 검색한 뒤 상세 설정에서 교사와 학생 모델의 조합을 대조합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 34
```

<details markdown="1">
<summary>예시 펼치기 · ListModelCustomizationJobs, GetModelCustomizationJob</summary>

**1. bedrock · ListModelCustomizationJobs**

```json
{
  "nameContains": "distill"
}
```

**2. bedrock · GetModelCustomizationJob**

```json
{
  "jobIdentifier": "arn:aws:bedrock:us-west-2:123456789012:model-customization-job/amazon.example-v1/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

지원 모델 조합과 배포 비용을 확인합니다. 교사 응답 생성 비용을 포함해 손익을 계산하세요.

## 7. 문제 해결

**희귀한 예외에서만 점수가 낮습니다.** 학습 질문의 유형별 비중과 교사의 해당 유형 정답을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>가장 중요한 대조군은 무엇인가요?</summary>

독립 정답과 증류 전 학생 모델을 함께 둡니다.

</details>

[AWS 공식 문서 · 모델 증류](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html) · [전체 지도](../README.md)

이전 글 [33 지도 미세 조정과 강화 미세 조정](33-tuning.md) · 다음 글 [35a Custom Model Import](35a-import.md)
