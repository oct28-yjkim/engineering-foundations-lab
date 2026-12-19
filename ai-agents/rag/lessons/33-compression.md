# RAG 33. 벡터를 압축하면 어떤 문서가 순위에서 밀릴까요?

[← 32편](32-hnsw.md) · [RAG 60편 목차](../README.md) · [34편 →](34-filters.md)

두 번의 최적화 뒤에 정답 문서가 사라졌습니다. 첫 번째는 검색할 구역을 줄였고 두 번째는 벡터를 작은 코드로 바꿨습니다. 어느 쪽의 손실은 원본으로 다시 정렬해 복구할 수 있을까요?

**7부 · 벡터 검색의 내부 구조　|　IVF와 곱 양자화** · [실습 결과 바로 보기](#rag-results)

## 1. 검색 공간과 저장 공간 { #1-쉬운-말로-먼저 }

IVF는 대표점에 가까운 벡터를 같은 목록에 묶고 쿼리와 가까운 목록 일부만 살핍니다. nprobe는 방문할 목록 수입니다. 곱 양자화(PQ)는 벡터를 여러 부분으로 나눠 각 부분을 코드북의 대표 벡터 번호로 저장합니다. 하나는 후보 범위를, 다른 하나는 거리의 정밀도를 바꿉니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 33-1. 논리 구조: 원본 재정렬 가능성**

```mermaid
flowchart LR
    A["질문과 두 구역"] --> B["방문하지 않은 구역"]
    A --> C["남은 후보의 근사 거리"]
    B --> D["원본 재정렬 가능성"]
    C --> D
```

## 3. 동작 흐름

예컨대 128차원을 16부분으로 나누고 부분마다 대표값을 256개 두면 번호 하나에 8비트가 듭니다. 벡터당 코드는 16바이트입니다. 원래 float32 배열은 512바이트였습니다. 아래는 학습된 코드북 대신 원본 거리와 저장된 근사 거리표로 두 손실을 분리합니다.

**그림 33-2. 동작 흐름: 저장한 원본으로 거리 재계산**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as IVF와 곱 양자화
    participant C as 결과
    A->>B: 가까운 구역 선택
    B->>B: 근사 거리로 후보 정리
    B->>C: 저장한 원본으로 거리 재계산
```

## 4. LAB

후보를 만든 뒤에만 원본 거리를 읽을 수 있습니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
exact = {"A": .11, "B": .12, "C": .09}
approx = {"A": .15, "B": .10, "C": .14}
for pool in (["A", "B"], ["A", "B", "C"]):
    first = min(pool, key=approx.get)
    reranked = min(pool, key=exact.get)
    print(first, reranked)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
B A
B C
```

첫 번째에는 B를 A로 바로잡아도 C가 없습니다. 두 번째에는 C가 후보에 남아 원래 순서를 회복합니다. 재정렬 전 후보 깊이도 같은 이유로 중요합니다.

</details>

## 5. 제약과 점검 방법

실제 용량에는 코드북, ID, 구역 목록과 보관한 원본도 포함합니다. 압축률을 말할 때 검색용 코드만 잰 값인지 전체 디스크 사용량인지 표시하세요.

## 확인 문제

<details>
<summary>원본 벡터를 버린 상태에서 정확한 재정렬이 될까요?</summary>
<p>같은 임베딩을 복구하거나 다시 계산할 방법이 있어야 합니다. 압축 코드만으로 잃은 정보가 모두 돌아오지는 않습니다.</p>
</details>

## 더 읽기

[Faiss의 벡터 인덱스와 저장 공간](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes) · [Qdrant의 HNSW와 양자화](../../../search/qdrant/lessons/04-hnsw-quantization.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>압축한 벡터와 원본 벡터로 매긴 순위</summary>

가까울수록 거리가 작습니다. 각 줄의 왼쪽은 압축한 거리로 고른 1위이고 오른쪽은 같은 후보를 원래 거리로 다시 정렬한 1위입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| A와 B만 비교 | `B A` | B를 A로 바로잡지만 실제 최단 거리인 C는 후보에 없어 복구하지 못합니다. |
| A·B·C를 모두 비교 | `B C` | 처음에는 B가 앞서지만 원래 거리가 0.09인 C가 최종 1위가 됩니다. |

두 줄의 첫 글자가 같아도 오른쪽 결과가 다른 이유는 원본으로 다시 비교할 수 있는 후보 범위가 다르기 때문입니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 32편](32-hnsw.md) · [RAG 60편 목차](../README.md) · [34편 →](34-filters.md)
