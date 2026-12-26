# RAG 52. 답변까지 8초, 검색과 생성 중 어디가 느릴까요?

[← 51편](51-deploy.md) · [RAG 60편 목차](../README.md) · [53편 →](53-cost.md)

사용자는 답변 하나에 8초가 걸렸다고 합니다. 검색 서버의 기록은 120ms입니다. 둘 다 맞을 수 있습니다. 요청 하나의 시작부터 마지막 토큰까지 이어서 읽어 봅시다.

**11부 · 배포와 장애 대응　|　분산 추적과 TTFT** · [실습 결과 바로 보기](#rag-results)

## 1. 전체 시간과 첫 글자가 보이는 시간 { #1-쉬운-말로-먼저 }

하나의 요청에 추적 ID를 붙이고 단계별 시작과 끝을 남깁니다. 한 단계의 시간 기록을 스팬이라고 부릅니다. 사용자가 첫 토큰을 받기까지 걸린 시간(TTFT)과 끝까지 기다린 시간은 다릅니다. 병렬 작업은 구간이 겹치므로 단순 합산하면 중복됩니다.

## 2. 구조

**그림 52-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["요청 서버"] --- Y["검색 및 모델 서버"]
    X --- Z["추적 수집기"]
    end
```

**그림 52-2. 논리 구조: 전체 응답 시간**

```mermaid
flowchart LR
    A["요청 시작"] --> B["첫 토큰까지 대기"]
    A --> C["나머지 토큰 전송"]
    B --> D["전체 응답 시간"]
    C --> D
```

## 3. 동작 흐름

아래는 요청 시작을 0으로 둔 가상 밀리초 기록입니다. 임베딩 뒤 키워드 검색과 벡터 검색을 동시에 시작하고 둘 다 끝나면 재순위를 실행합니다. 이후 생성 대기와 전송 구간을 나눕니다.

**그림 52-3. 동작 흐름: 마지막 토큰까지 구간 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 분산 추적과 TTFT
    participant C as 결과
    A->>B: 한 요청의 시작 시각 기록
    B->>B: 첫 토큰 시각 기록
    B->>C: 마지막 토큰까지 구간 대조
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　구간별 시작과 종료 시각 → 첫 토큰과 전체 응답까지의 시간

1. **Skydive에 요청** “이 실습에서 ‘구간별 시작과 종료 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `TTFT 2000 전체 8000`인지 확인하세요. “**첫 토큰과 전체 응답까지의 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 검색 시간이 절반이 되면 전체 8초도 반이 될까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 검색의 소요 시간을 모두 더하면 몇 ms가 과하게 잡힐까요?

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
spans = {"embed": (0, 80), "keyword": (80, 160), "vector": (80, 200),
         "rerank": (200, 400), "first": (400, 2000), "stream": (2000, 8000)}
total = max(end for start, end in spans.values())
print("TTFT", spans["first"][1], "전체", total)
print("단순 합의 초과분", sum(b-a for a, b in spans.values())-total)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
TTFT 2000 전체 8000
단순 합의 초과분 80
```

두 검색이 80ms 겹칩니다. 첫 토큰은 2초에 도착하고 이후 전송에 6초가 걸립니다. 첫 글자를 빨리 보이는 목표와 완성 시간을 줄이는 목표에서 조사 순서가 달라집니다.

</details>

## 5. 제약과 점검 방법

생성 대기에는 큐와 입력 처리 시간이 섞여 있을 수 있습니다. 서버 측 기록과 연결하고 동시 요청 수별로 p50·p95를 나눠 보세요. 서로 다른 요청의 단계별 p95를 더해 전체 p95로 쓰지 않습니다.

## 확인 문제

<details>
<summary>검색 시간이 절반이 되면 전체 8초도 반이 될까요?</summary>
<p>병목 구간이 그대로라면 절감 폭은 작습니다. 병렬 구간에서는 가장 오래 걸리는 경로가 바뀌는지도 확인합니다.</p>
</details>

## 더 읽기

[OpenTelemetry 분산 추적](https://opentelemetry.io/docs/concepts/signals/traces/) · [모델 서버 부하와 지표](../../../ai-inference/gpu-observability/labs/04-serving.md) · [Google SRE 모니터링](https://sre.google/sre-book/monitoring-distributed-systems/)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>첫 토큰 대기 시간과 전체 응답 시간</summary>

요청 시작을 0ms로 둔 가상 시간표입니다. 첫 토큰 시각과 마지막 토큰 시각을 읽고, 동시에 진행된 검색 시간을 단순 합산하면 얼마나 더 길게 나오는지 계산합니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| 사용자가 기다린 시간 | `TTFT 2000 전체 8000` | 첫 글자는 2초 뒤에 도착합니다. 나머지 답변을 전송하는 데 6초가 더 걸립니다. |
| 중복해서 센 시간 | `단순 합의 초과분 80` | 키워드 검색과 벡터 검색이 80~160ms 구간에 함께 실행돼 80ms가 두 번 더해졌습니다. |

전체 8,000ms에 중복분 80ms를 더한 8,080ms가 각 단계의 시간을 단순히 합한 값과 같은지 확인하세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 51편](51-deploy.md) · [RAG 60편 목차](../README.md) · [53편 →](53-cost.md)
