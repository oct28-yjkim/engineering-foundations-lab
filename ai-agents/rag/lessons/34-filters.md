# RAG 34. 조건에 맞는 문서가 있는데 검색 결과가 왜 0건일까요?

[← 33편](33-compression.md) · [RAG 60편 목차](../README.md) · [35편 →](35-bench.md)

행사 규정이 두 건이나 있는데 결과는 0건입니다. 전체 검색에서 앞선 일반 상품 문서를 잘라낸 다음 행사 조건을 검사했기 때문입니다. 순서를 바꿔 보겠습니다.

**7부 · 벡터 검색의 내부 구조　|　필터 적용 순서** · [실습 결과 바로 보기](#rag-results)

## 1. 필터와 상위 k개의 순서 { #1-쉬운-말로-먼저 }

허용 문서에서 가장 가까운 두 건을 고르는 일과 전체에서 가장 가까운 두 건 중 허용 문서만 남기는 일은 다릅니다. 후보를 먼저 잘라 버리면 뒤에 남은 유효한 문서를 다시 볼 수 없습니다. 실제 엔진은 탐색 중 조건을 적용하는 방식도 제공합니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 34-1. 논리 구조: 반환된 개수**

```mermaid
flowchart LR
    A["점수순 문서 네 개"] --> B["먼저 두 개만 자르기"]
    A --> C["행사 문서부터 선택"]
    B --> D["반환된 개수"]
    C --> D
```

## 3. 동작 흐름

전체 문서의 1%만 조건을 통과한다면 무작위로 고른 100개에서 기대하는 통과 수는 한 건입니다. 하지만 실제 순위와 필터는 서로 연관될 수 있습니다. 후보를 무조건 100배로 늘려도 보장은 없습니다.

**그림 34-2. 동작 흐름: 남은 결과 수 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 필터 적용 순서
    participant C as 결과
    A->>B: 허용 조건 확정
    B->>B: 후보 제한과 필터 순서 교환
    B->>C: 남은 결과 수 비교
```

## 4. LAB

필터를 적용하는 위치만 바꿔 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
rows = [("A", "일반"), ("B", "일반"), ("C", "행사"), ("D", "행사")]
def sale(xs):
    return [key for key, kind in xs if kind == "행사"]

print(sale(rows[:2]))
print(sale(rows)[:2])
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
[]
['C', 'D']
```

첫 결과는 빈 목록입니다. 두 번째는 C와 D를 모두 찾습니다. 필터 적용 전후의 후보 수와 허용된 자료 안에서의 전수 검색 결과를 대조하면 원인을 좁힐 수 있습니다.

</details>

## 5. 제약과 점검 방법

여기서 상품 종류는 업무 조건입니다. 사용자 접근 권한은 서버가 모든 조회 경로에서 강제해야 합니다. 권한 밖 자료를 애플리케이션으로 가져와 마지막에 가리는 구조를 이 예제로 정당화할 수 없습니다.

## 확인 문제

<details>
<summary>허용 문서 자체가 하나뿐이라면요?</summary>
<p>k가 2여도 한 건이 정상입니다. 필터를 통과한 전체 문서 수와 실제 반환 수를 구별합니다.</p>
</details>

## 더 읽기

[OpenSearch 필터 적용 시점](https://docs.opensearch.org/latest/vector-search/filter-search-knn/index/) · [Qdrant 인덱스 구성](https://qdrant.tech/documentation/manage-data/indexing/)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>필터를 적용하는 순서에 따른 검색 건수</summary>

점수순으로 일반 상품 A·B와 행사 상품 C·D가 있습니다. 두 건만 남기는 연산과 행사 상품을 고르는 연산의 순서를 맞바꿨습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 상위 두 건을 자른 뒤 필터 | `[]` | A와 B가 모두 빠져 빈 목록이 됩니다. C와 D는 검사할 기회가 없었습니다. |
| 행사부터 고른 뒤 두 건 선택 | `['C', 'D']` | 조건에 맞는 C와 D가 모두 남습니다. |

첫 방식에서 먼저 가져올 후보 수를 3으로 늘려 보세요. C만 남아 결과가 한 건이 됩니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 33편](33-compression.md) · [RAG 60편 목차](../README.md) · [35편 →](35-bench.md)
