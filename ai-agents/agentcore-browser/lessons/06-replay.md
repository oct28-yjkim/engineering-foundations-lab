# AgentCore Browser 06. 저장 버튼을 누르기 전에 승인이 있었을까요?

[← 5강](05-live-view.md) · [집중 연재 8강](../README.md) · [7강 →](07-cleanup.md)

두 화면 모두 ‘저장 완료’라고 표시됩니다. 한쪽에는 승인 기록이 있고 다른 쪽에는 없습니다. 완료 화면 한 장만 보관했다면 어떻게 구별할 수 있을까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-session-recording.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| 작업 기록 | 업무 단계 목록 | 예제에서 직접 남긴 이벤트 이름 |
| 세션 녹화 | 브라우저의 실행 기록 | 사용자 동작과 화면 변화 등을 S3에 저장 |
| Replay | 지난 실행 다시 보기 | 완료된 세션에서 문제 시점을 찾는다. |

## 2. 구조

**그림 06-1. 물리 구조: 기록을 보관하는 위치**

```mermaid
flowchart TB
    B["서점 탭"] --> U["탭 안의 작업 기록"]
    B -.->|녹화 설정 시| S["사용자 S3 버킷"]
    S --> R["AWS 콘솔 · Replay"]
```

**그림 06-2. 논리 구조: 기록으로 판단할 수 있는 범위**

```mermaid
flowchart LR
    E["이벤트 순서"] --> C["저장 직전 승인 확인"]
    C -->|있음| O["순서 통과"]
    C -->|누락| M["추가 확인"]
```

오른쪽 작업 기록은 가상 서점이 직접 표시합니다. AWS 녹화는 별도 설정을 갖춘 사용자 지정 브라우저에서 수집합니다. 녹화에는 입력값과 네트워크 이벤트가 포함될 수 있으므로 연습용 데이터와 별도 저장 경로를 사용하세요.

## 3. 동작 흐름

**그림 06-3. 동작 흐름: 승인 이벤트 한 건을 제거한 대조 실험**

```mermaid
sequenceDiagram
    autonumber
    participant T as 서점 탭
    participant P as Python
    participant V as 순서 검사기
    T-->>P: 조회, 준비, 승인, 저장
    P->>V: 원래 순서
    V-->>P: 통과
    P->>V: 승인만 제거한 사본
    V-->>P: 재검토
```

원래 실행은 그대로 둡니다. 검사기에 넘기는 두 번째 목록에서만 approved를 제외합니다. 기록이 빠진 경우에는 승인 없이 실제 처리했다고 단정하지 않고 검토 대상으로 남깁니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 단계 수집 | `events(page)` | 입력 원문을 제외한 이름 |
| 대조 | `timeline_ok` | 승인 뒤 저장인지 확인 |
| 과거 화면 확인 | Session Replay | 녹화가 설정된 완료 세션만 대상 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　승인 기록과 저장 기록의 시각 → 실행 전에 승인이 있었는지

1. **Skydive에 요청** “이 실습에서 ‘승인 기록과 저장 기록의 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 06-1. 작업 기록과 S3 세션 재생 비교’입니다.
3. **결과 확인** **실행 전에 승인이 있었는지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 로컬 출력은 S3 녹화인가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 06-1. 작업 기록과 S3 세션 재생 비교

화면은 한 번만 실행합니다. 기록 두 벌의 판정이 달라지는 이유를 찾아보세요. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 6
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
events=lookup>ready>approved>saved
original=pass missing_approval=review
```

원래 기록에서 저장 직전 상태는 approved입니다. 사본에서는 ready 다음에 곧바로 saved가 와서 순서 검사를 통과하지 못합니다.

</details>

### LAB 06-2. 사용자 지정 브라우저의 실제 녹화 확인

[AWS 녹화 설정 절차](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-session-recording.html)를 따라 연습용 S3 경로, 해당 경로에 기록할 수 있는 실행 역할, 녹화를 켠 사용자 지정 브라우저를 준비한 경우에만 진행합니다. **브라우저와 S3 사용료가 발생합니다.**

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 6 --aws --region us-west-2 \
  --browser-id "${BROWSER_ID:?녹화를 켠 사용자 지정 브라우저 ID를 지정하세요}"
```

세션 종료 후 해당 브라우저의 완료 세션에서 Replay를 여세요. 조회, 승인, 저장을 누른 순서와 원래 목록을 대조합니다. 탭 기본 컨텍스트를 유지해야 하는 이유는 [AWS 문제 해결 안내](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool-troubleshooting.html)에 있습니다. 녹화물을 검토한 뒤 실습용 경로의 보존 규칙을 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 브라우저 | 사용자 지정 녹화 구성 없음 | 녹화가 필요한 경우 전용 브라우저 사용 |
| 입력값 노출 가능 | 화면과 이벤트를 보관 | 권한과 보존 기간을 제한한다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| Replay 없음 | 녹화 비활성 또는 업로드 미완료 | 도구 설정·종료 상태·역할과 S3 경로 확인 |
| 일부 동작 누락 | 새 창이나 컨텍스트 사용 | 기본 컨텍스트와 첫 탭을 사용했는지 확인 |

## 확인 문제

<details>
<summary>로컬 출력은 S3 녹화인가요?</summary>
<p>서점 탭에서 추출한 이벤트 목록입니다.</p>
</details>

<details>
<summary>승인 기록 누락은 어떤 판정인가요?</summary>
<p>추가 검토가 필요합니다.</p>
</details>

<details>
<summary>현재 화면을 관찰하는 기능은요?</summary>
<p>Live View입니다.</p>
</details>

녹화가 업로드되기를 기다리다가 세션이 여전히 실행 중임을 발견했다면, 어떤 종료 단계를 빠뜨렸는지 확인합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [7강 →](07-cleanup.md)
