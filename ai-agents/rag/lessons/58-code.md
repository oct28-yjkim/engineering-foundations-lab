# RAG 58. 코드베이스에서 반품 기한을 실제로 계산하는 함수 찾기

[← 57편](57-incidents.md) · [RAG 60편 목차](../README.md) · [59편 →](59-receipt.md)

저장소에서 ‘반품’을 검색하니 설명 파일이 먼저 나옵니다. 그런데 실제 마감일을 정하는 함수 이름은 deadline입니다. 어느 파일의 몇 번째 줄이 답인지 어떻게 검증할까요?

**12부 · 분야별 프로젝트　|　코드 검색과 AST** · [실습 결과 바로 보기](#rag-results)

## 1. 코드의 구조를 근거로 씁니다 { #1-쉬운-말로-먼저 }

소스 검색에서는 저장소, 커밋, 파일 경로와 줄 범위가 출처입니다. 설명에 나온 단어와 구현 이름이 다를 수 있으므로 함수 단위로 나누고 호출하는 곳과 호출되는 곳을 연결합니다. 파이썬의 추상 구문 트리(AST)를 이용하면 코드를 실행하지 않고 함수 정의와 호출 위치를 읽을 수 있습니다.

## 2. 구조

**그림 58-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["소스 저장소"] --- Y["구문 분석 작업자"]
    Y --- Z["코드 인덱스"]
    end
```

**그림 58-2. 논리 구조: 근거가 되는 코드 줄**

```mermaid
flowchart LR
    A["반품 함수 위치"] --> B["함수 정의 범위"]
    A --> C["직접 호출 관계"]
    B --> D["근거가 되는 코드 줄"]
    C --> D
```

## 3. 동작 흐름

아래 짧은 파일에서 refund가 deadline을 호출합니다. 함수별 시작과 끝 줄을 보관한 뒤 반환값을 정하는 함수까지 따라갑니다. 실제 저장소에서는 검색한 커밋과 테스트를 실행한 커밋이 같은지도 확인합니다.

**그림 58-3. 동작 흐름: 계산 위치와 테스트 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 코드 검색과 AST
    participant C as 결과
    A->>B: 커밋과 파일 고정
    B->>B: 함수 범위와 호출 관계 추출
    B->>C: 계산 위치와 테스트 대조
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　함수명과 호출 관계 → 실제 기한 계산을 수행하는 위치

1. **Skydive에 요청** “이 실습에서 ‘함수명과 호출 관계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `deadline 1 2 []`인지 확인하세요. “**실제 기한 계산을 수행하는 위치**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 기본 브랜치의 최신 파일만 링크하면요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

가상 파일의 정적 구조만 읽습니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
import ast

source = "def deadline(day):\n    return day + 2\n\ndef refund(day):\n    return deadline(day)"
tree = ast.parse(source)
for node in tree.body:
    calls = [x.func.id for x in ast.walk(node)
             if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)]
    print(node.name, node.lineno, node.end_lineno, calls)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
deadline 1 2 []
refund 4 5 ['deadline']
```

refund는 4–5행에 있고 계산은 1–2행에서 합니다. 답변에는 호출 위치와 실제 계산 위치를 함께 인용합니다. 수령일이 10일일 때 마지막 날이 12일이라는 기대값을 별도 경계 테스트로 둡니다.

</details>

## 5. 제약과 점검 방법

이 분석은 단순 이름 호출만 다룹니다. 별칭, 동적 호출과 메서드 바인딩은 놓칠 수 있습니다. 같은 이름의 함수가 여럿이면 모듈과 가져오기 경로를 확인합니다. 검색된 코드를 자동으로 실행하지 않습니다.

## 확인 문제

<details>
<summary>기본 브랜치의 최신 파일만 링크하면요?</summary>
<p>수정 뒤 줄 번호가 달라질 수 있습니다. 특정 커밋에 고정된 링크와 파일 경로를 남깁니다.</p>
</details>

## 더 읽기

[Python AST](https://docs.python.org/3/library/ast.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>반품 기한을 계산하는 함수의 위치와 호출 관계</summary>

Python 소스를 실행하지 않고 구문 트리에서 함수 이름, 시작 줄과 끝 줄, 직접 호출한 함수 목록을 읽었습니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| 기한 계산 함수 | `deadline 1 2 []` | deadline은 1~2행에 있습니다. 함수 안에서 다른 함수를 부르지 않고 날짜를 계산합니다. |
| 반품 함수 | `refund 4 5 ['deadline']` | refund는 4~5행에서 deadline을 호출합니다. 실제 계산 근거는 호출된 함수에 있습니다. |

계산식의 2를 3으로 고치면 줄 범위와 호출 관계는 같아도 마감일은 달라집니다. 위치 확인에 계산 테스트를 더해야 하는 이유입니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 57편](57-incidents.md) · [RAG 60편 목차](../README.md) · [59편 →](59-receipt.md)
