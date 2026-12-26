# RAG 54. 검색 서버가 멈춰도 챗봇은 계속 대답해야 할까요?

[← 53편](53-cost.md) · [RAG 60편 목차](../README.md) · [55편 →](55-rollout.md)

고객에게 “해당 규정은 없습니다”라는 안내가 나갔습니다. 실제로는 검색 서버의 응답이 늦어 기다리다 멈춘 상황이었습니다. 빈 결과와 실패를 어떻게 구분할까요?

**11부 · 배포와 장애 대응　|　장애 대응** · [실습 결과 바로 보기](#rag-results)

## 1. 오류를 빈 목록으로 바꾸지 않습니다 { #1-쉬운-말로-먼저 }

정상 응답에 후보가 0개인 경우와 응답 자체를 받지 못한 경우는 다릅니다. 재순위 실패는 이미 검증된 후보가 남아 있을 수 있습니다. 반면 권한을 확인할 수 없을 때는 검색 결과를 제공해서는 안 됩니다.

## 2. 구조

**그림 54-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["접근 제어 서비스"] --- Y["검색 서버"]
    X --- Z["재순위 서버"]
    end
```

**그림 54-2. 논리 구조: 사용자에게 알릴 상태**

```mermaid
flowchart LR
    A["요청 제한 시간"] --> B["검색 응답 없음"]
    A --> C["재순위만 시간 초과"]
    B --> D["사용자에게 알릴 상태"]
    C --> D
```

## 3. 동작 흐름

먼저 접근 권한을 검사합니다. 검색 단계가 실패하면 조회 불가로 끝냅니다. 근거가 없으면 추가 확인을 안내합니다. 재순위만 실패했다면 허용된 원문을 검토할 수 있게 제시하되 자동 결론을 내리지는 않는 정책을 적용해 봅니다.

**그림 54-3. 동작 흐름: 허용할 안내 방식 선택**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 장애 대응
    participant C as 결과
    A->>B: 접근 가능 여부 확인
    B->>B: 검색 응답 상태 판별
    B->>C: 허용할 안내 방식 선택
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 장애와 남은 근거 → 답을 보류해야 하는 상황

1. **Skydive에 요청** “이 실습에서 ‘검색 장애와 남은 근거’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `지금 조회할 수 없음`인지 확인하세요. “**답을 보류해야 하는 상황**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 권한 서비스가 느리면 전체 공개로 돌려도 될까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

None은 응답 실패, 빈 목록은 정상 응답을 뜻합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
def fallback(access, hits, reranked):
    if not access:
        return "열람 중단"
    if hits is None:
        return "지금 조회할 수 없음"
    if not hits:
        return "일치하는 근거 없음"
    return "검증 단계로" if reranked else "허용된 원문만 표시"

for args in [(True, None, False), (True, [], False),
             (True, ["P2"], False), (False, ["P2"], True)]:
    print(fallback(*args))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
지금 조회할 수 없음
일치하는 근거 없음
허용된 원문만 표시
열람 중단
```

첫 두 행은 사용자에게 안내할 내용도 운영 지표도 다릅니다. 세 번째는 읽기 기능만 유지합니다. 마지막은 후보가 있어도 접근이 중단됩니다.

</details>

## 5. 제약과 점검 방법

재시도는 전체 마감 시간 안에서만 수행합니다. 여러 단계가 각각 세 번씩 다시 시도하면 요청이 급증할 수 있습니다. 같은 요청의 총 호출 수와 최종 실패 원인을 기록합니다.

## 확인 문제

<details>
<summary>권한 서비스가 느리면 전체 공개로 돌려도 될까요?</summary>
<p>확인되지 않은 권한으로 자료를 열지 않습니다. 독립적으로 공개가 확인된 별도 경로가 있다면 그 범위에서만 안내합니다.</p>
</details>

## 더 읽기

[근거와 답변 구분](../../rag-evaluation/lessons/00-retrieval-and-answer.md) · [OWASP 접근 권한 확인](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) · [모델 서버 부하와 지표](../../../ai-inference/gpu-observability/labs/04-serving.md) · [Google SRE 모니터링](https://sre.google/sre-book/monitoring-distributed-systems/)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>실패한 단계별로 고객에게 보여 줄 안내</summary>

권한 확인, 검색 응답, 재순위 처리 중 어디에서 멈췄는지에 따라 고객에게 보여 줄 메시지를 선택합니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 검색 응답 실패 | `지금 조회할 수 없음` | 응답을 못 받았으므로 규정이 존재하는지는 아직 모릅니다. |
| 정상 응답, 후보 0건 | `일치하는 근거 없음` | 검색은 끝났지만 해당 조건에 맞는 규정이 없습니다. |
| 재순위만 실패 | `허용된 원문만 표시` | 이미 권한을 확인한 P2를 직접 열어볼 수 있게 합니다. 자동 결론은 보류합니다. |
| 접근 권한 없음 | `열람 중단` | 후보가 있어도 공개하지 않습니다. |

두 번째 입력의 빈 목록을 None으로 바꿔 보세요. ‘근거 없음’이 ‘조회 불가’로 달라져야 합니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 53편](53-cost.md) · [RAG 60편 목차](../README.md) · [55편 →](55-rollout.md)
