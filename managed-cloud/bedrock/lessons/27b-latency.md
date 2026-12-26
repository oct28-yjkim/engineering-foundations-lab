# Bedrock 27b. 최적화를 요청하면 모든 호출이 빨라질까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**지연 최적화 추론 · 미리보기** · 최적화 모드를 지정했는데 일부 상담의 지연은 그대로입니다. 요청한 모드와 실제 응답에 기록된 모드를 나눕니다.

## 1. 쉬운 말로 먼저

- **요청 모드** — 클라이언트가 지정한 지연 설정
- **적용 모드** — 실제 응답에서 확인한 처리 설정

## 2. 구조

**그림 27b-1. 물리 구조: 호출 앱에서 응답 측정기까지**

```mermaid
flowchart TB
    A["호출 앱"] --> B["지연 최적화 추론"]
    B --> C["응답 측정기"]
```

**그림 27b-2. 논리 구조: 최적화가 실제 적용됐나?**

```mermaid
flowchart LR
    R{"최적화가 실제 적용됐나?"} -->|예| Y["최적화 표본으로 집계"]
    R -->|아니요| N["기본 표본으로 분리"]
```

## 3. 동작 흐름

**그림 27b-3. 동작 흐름: 실험 조건 고정 · 두 설정 호출 · 지연 집계**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 지연 최적화 추론
    A->>A: 실험 조건 고정
    A->>B: 두 설정 호출
    B-->>A: 처리 결과
    A->>A: 지연 집계
```

1. **실험 조건 고정** — 미리보기 지원 모델과 리전을 확인합니다. 입력과 최대 출력, 스트리밍 여부를 동일하게 두고 준비 호출을 구분합니다.
2. **두 설정 호출** — Converse의 performanceConfig.latency에 standard와 optimized를 각각 지정합니다. 응답의 같은 필드에서 실제 모드를 확인합니다.
3. **지연 집계** — 실제 모드별로 전체 시간과 첫 글자 시간을 분리하고 상위 지연과 비용도 비교합니다. 필드 누락은 미확인으로 둡니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Converse` |
| 판단 기준 | 최적화가 실제 적용됐나? |
| 조건을 충족하면 | 최적화 표본으로 집계 |
| 조건을 충족하지 않으면 | 기본 표본으로 분리 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　실제로 최적화된 호출 → 그룹별 지연 시간

1. **Skydive에 요청** “이 실습에서 ‘실제로 최적화된 호출’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 27b-1. 지연 집계’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `2 450.0`인지 확인하세요. “**그룹별 지연 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 세 건으로 p99를 판단할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 27b-1. 지연 집계

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
rows = [("optimized",420), ("standard",950), ("optimized",480)]
fast = [ms for mode, ms in rows if mode == "optimized"]
print(len(fast), sum(fast) / len(fast))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
2 450.0
```

세 건 중 두 건만 최적화 표본입니다. 450ms는 이 두 건의 가상 평균으로 실제 개선율을 뜻하지 않습니다.

</details>

### LAB 27b-2. 요청과 설정 읽기

입력의 performanceConfig.latency를 응답의 같은 항목과 대조하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 27b
```

<details markdown="1">
<summary>예시 펼치기 · Converse</summary>

**1. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "performanceConfig": {
    "latency": "standard"
  }
}
```

**2. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "performanceConfig": {
    "latency": "optimized"
  }
}
```

</details>

## 6. 제약사항과 주의점

미리보기 기능이고 모델별 조건이 있습니다. 입력 길이나 할당량에 따라 실제 적용 모드가 달라질 수 있습니다.

## 7. 문제 해결

**요청은 optimized인데 결과는 standard입니다.** 지원 길이와 사용 한도를 확인하고 표준 처리된 횟수를 따로 기록합니다.

## 확인 문제

<details markdown="1">
<summary>세 건으로 p99를 판단할까요?</summary>

실제 트래픽 분포를 반영한 충분한 표본이 필요합니다.

</details>

[AWS 공식 문서 · 지연 최적화 추론 · 미리보기](https://docs.aws.amazon.com/bedrock/latest/userguide/latency-optimized-inference.html) · [전체 지도](../README.md)

이전 글 [27a Provisioned Throughput](27a-throughput.md) · 다음 글 [28a 애플리케이션 추론 프로필](28a-profile.md)
