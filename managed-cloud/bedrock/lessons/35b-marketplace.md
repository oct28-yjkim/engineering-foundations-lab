# Bedrock 35b. 모델 시험을 마쳤는데 왜 인스턴스가 남았을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock Marketplace** · 모델을 10분만 비교하고 상담 앱을 껐습니다. 배포한 엔드포인트는 여전히 준비 상태입니다. 구독과 배포 수명부터 확인합니다.

## 1. 쉬운 말로 먼저

- **구독** — 판매자의 모델 사용 조건에 동의하는 단계
- **엔드포인트** — SageMaker AI가 모델을 호스팅하는 호출 대상

## 2. 구조

**그림 35b-1. 물리 구조: Marketplace 모델에서 상담 앱까지**

```mermaid
flowchart TB
    A["Marketplace 모델"] --> B["SageMaker AI 엔드포인트"]
    B --> C["상담 앱"]
```

**그림 35b-2. 논리 구조: 시험 종료 후 자원이 남았나?**

```mermaid
flowchart LR
    R{"시험 종료 후 자원이 남았나?"} -->|예| Y["소유자와 정리 확인"]
    R -->|아니요| N["청구 내역 대조"]
```

## 3. 동작 흐름

**그림 35b-3. 동작 흐름: 계약 확인 · 배포 기록 · 정리 검증**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as SageMaker AI 엔드포인트
    A->>A: 계약 확인
    A->>B: 배포 기록
    B-->>A: 처리 결과
    A->>A: 정리 검증
```

1. **계약 확인** — 모델 카드에서 판매자 조건, 지원 인스턴스와 비용 항목을 읽습니다. 승인을 받은 시험이라면 구독과 배포 권한을 각각 준비합니다.
2. **배포 기록** — 엔드포인트 이름, 리전, 인스턴스 종류와 수량, 역할을 기록합니다. 준비 상태를 확인하고 ARN으로 지원하는 추론 경로를 시험합니다.
3. **정리 검증** — 테스트 전용 자원인지 확인하고 소유자가 승인한 종료 절차를 수행합니다. 실제 호스팅 엔드포인트 잔존과 구독 상태를 따로 조회합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListMarketplaceModelEndpoints` · `GetMarketplaceModelEndpoint` |
| 판단 기준 | 시험 종료 후 자원이 남았나? |
| 조건을 충족하면 | 소유자와 정리 확인 |
| 조건을 충족하지 않으면 | 청구 내역 대조 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　시험 종료와 인스턴스 종료 시각 → 추가 사용 시간

1. **Skydive에 요청** “이 실습에서 ‘시험 종료와 인스턴스 종료 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 35b-1. 정리 검증’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `20 instance-min`인지 확인하세요. “**추가 사용 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 구독만으로 추론 주소가 준비될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 35b-1. 정리 검증

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for instances, minutes in [(2,10),(2,90)]:
    print(instances * minutes, "instance-min")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
20 instance-min
180 instance-min
```

같은 두 인스턴스를 90분 유지하면 180 인스턴스·분입니다. 호출 횟수와 별개인 사용 시간을 보여 주며 실제 청구액은 계약에 따라 달라집니다.

</details>

### LAB 35b-2. 요청과 설정 읽기

목록에서 찾은 엔드포인트 ARN의 리전과 계정을 확인하세요. SageMaker 리소스라는 점에 주목합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 35b
```

<details markdown="1">
<summary>예시 펼치기 · ListMarketplaceModelEndpoints, GetMarketplaceModelEndpoint</summary>

**1. bedrock · ListMarketplaceModelEndpoints**

```json
{
  "maxResults": 10
}
```

**2. bedrock · GetMarketplaceModelEndpoint**

```json
{
  "endpointArn": "arn:aws:sagemaker:us-west-2:123456789012:endpoint/shop-eval"
}
```

</details>

## 6. 제약사항과 주의점

공유 중인 엔드포인트를 지우지 마세요. 등록 해제와 호스팅 자원 삭제, 구독 종료를 구분합니다.

## 7. 문제 해결

**앱을 껐는데 비용이 발생합니다.** 리전별 엔드포인트 목록과 실제 실행 시간, 판매자 요금 항목을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>구독만으로 추론 주소가 준비될까요?</summary>

호스팅할 엔드포인트를 배포하고 준비 상태를 확인합니다.

</details>

[AWS 공식 문서 · Bedrock Marketplace](https://docs.aws.amazon.com/bedrock/latest/userguide/bedrock-marketplace-deploy-a-model.html) · [전체 지도](../README.md)

이전 글 [35a Custom Model Import](35a-import.md) · 다음 글 [36b Bedrock Flows](36b-flows.md)
