# RAG 06. 웹 공지와 PDF에 같은 규정이 있으면 두 번 저장할까요?

[← 05편](05-choices.md) · [RAG 60편 목차](../README.md) · [07편 →](07-pdf.md)

서점이 웹 공지를 PDF로도 배포했습니다. 두 곳에서 같은 조항을 수집한 뒤 담당자가 웹페이지만 고쳤습니다. PDF를 중복이라며 지웠다면 어느 경로가 아직 낡은지 알아낼 수 있을까요?

**2부 · 문서 수집과 분할　|　수집과 중복 제거** · [실습 결과 바로 보기](#rag-results)

## 1. 주소와 내용은 서로 다른 단서입니다 { #1-쉬운-말로-먼저 }

원본 ID는 문서가 어디에서 왔는지를, 내용 해시는 읽어 낸 바이트가 같은지를 알려 줍니다. 주소가 달라도 내용이 같을 수 있고 같은 주소에서도 본문이 바뀔 수 있습니다. 그래서 출처 목록과 검색할 본문을 나눠 관리합니다.

## 2. 구조

**그림 06-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["수집 작업자"] --- Y["원문 보관소"]
    Y --- Z["본문 인덱스"]
    end
```

**그림 06-2. 논리 구조: 갱신 대상**

```mermaid
flowchart LR
    A["원본 두 경로"] --> B["주소별 최신 해시"]
    A --> C["해시별 공통 본문"]
    B --> D["갱신 대상"]
    C --> D
```

## 3. 동작 흐름

수집할 때 제목과 본문을 추출하고, 여기서는 공백만 정리한 뒤 UTF-8로 바꿔 SHA-256을 계산합니다. 이전 값과 같으면 기존 본문을 참조합니다. 다르면 새 본문을 저장하고 해당 출처의 참조만 갱신합니다. 아직 다른 출처가 참조하는 예전 본문은 남겨 둡니다.

**그림 06-3. 동작 흐름: 원본별 참조 갱신**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 수집과 중복 제거
    participant C as 결과
    A->>B: 경로별 본문 수집
    B->>B: 정규화 후 해시 비교
    B->>C: 원본별 참조 갱신
```

## 4. LAB

아래 마지막 줄의 입력은 같은 수집 이벤트가 다시 들어온 상황입니다. 저장되는 본문 수를 예상해 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from hashlib import sha256

sources, bodies = {}, {}
for url, raw in [("web", "행사  7일"), ("pdf", "행사 7일"),
                 ("web", "행사 3일"), ("web", "행사 3일")]:
    body = " ".join(raw.split())
    h = sha256(body.encode()).hexdigest()
    bodies[h] = body
    sources[url] = h
    print(url, len(bodies), bodies[sources[url]])
print({url: bodies[h] for url, h in sources.items()})
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
web 1 행사 7일
pdf 1 행사 7일
web 2 행사 3일
web 2 행사 3일
{'web': '행사 3일', 'pdf': '행사 7일'}
```

두 번째 입력에서는 출처만 하나 늘어납니다. 웹 문구가 바뀌면 본문은 두 개가 됩니다. 마지막 이벤트를 재처리해도 본문 수가 늘지 않습니다. 이 성질을 멱등성이라고 합니다.

</details>

## 5. 제약과 점검 방법

공백을 없애면 표의 열 경계가 사라질 수 있습니다. 파일 원본, 추출기 버전과 정규화 규칙을 보관하세요. 같은 본문을 공유해도 각 출처의 공개 범위와 효력은 따로 확인해야 합니다.

## 확인 문제

<details>
<summary>예전 본문을 언제 검색 대상에서 뺄까요?</summary>
<p>다른 유효한 출처나 과거 주문이 참조하는지 확인한 뒤 적용 범위를 조정합니다. 조회 대상에서 빼는 일과 원본 삭제도 구분합니다.</p>
</details>

## 더 읽기

[문서 분할 실습](../../ai-engineering/lessons/03-chunking.md) · [버전별 규정 검색](../../rag-evaluation/lessons/01-metadata.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>같은 공지를 두 번 읽은 뒤의 문서 수</summary>

웹 공지와 PDF에서 공백을 정리하고, 본문이 같으면 한 번만 저장합니다. 각 줄의 숫자는 지금까지 보관한 서로 다른 본문 수입니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| 웹 첫 수집 | `web 1 행사 7일` | 7일 규정을 처음 저장합니다. |
| PDF 첫 수집 | `pdf 1 행사 7일` | 공백 차이를 없애면 웹 공지와 같은 내용입니다. |
| 웹 개정 | `web 2 행사 3일` | 3일 규정이 새로 생깁니다. PDF가 참조하는 예전 본문은 남습니다. |
| 웹 재수집 | `web 2 행사 3일` | 같은 3일 규정을 다시 읽어도 저장 수는 늘지 않습니다. |
| 출처별 최종값 | `{'web': '행사 3일', 'pdf': '행사 7일'}` | 웹만 3일로 바뀌었습니다. 어느 경로가 아직 7일을 보여 주는지 알 수 있습니다. |

PDF까지 3일로 바꿔 보세요. 현재 두 출처의 값이 같아져도 저장소에 보관된 이전 본문은 자동으로 사라지지 않습니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 05편](05-choices.md) · [RAG 60편 목차](../README.md) · [07편 →](07-pdf.md)
