# RAG 35. Qdrant와 OpenSearch를 같은 조건에서 비교하려면

[← 34편](34-filters.md) · [RAG 60편 목차](../README.md) · [36편 →](36-sql.md)

한 검색 서버는 8ms, 다른 서버는 14ms라고 적혀 있습니다. 첫 번째는 가까운 이웃을 절반만 찾았습니다. 이 두 숫자만으로 어떤 서버를 선택할 수 있을까요?

**7부 · 벡터 검색의 내부 구조　|　벤치마크 설계** · [실습 결과 바로 보기](#rag-results)

## 1. 먼저 목표 품질을 맞춥니다 { #1-쉬운-말로-먼저 }

Qdrant와 OpenSearch에 같은 ID, 같은 벡터와 필터를 넣습니다. 인덱스 구축이 끝나면 같은 질문을 같은 동시 요청 수로 보냅니다. 엔진마다 탐색 폭을 조절해 목표 이웃 재현율을 넘기는 설정을 찾습니다. 각 제품의 기본값을 그대로 비교하면 탐색량 차이까지 섞입니다.

## 2. 구조

**그림 35-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["측정 클라이언트"] --- Y["격리된 검색 서버"]
    X --- Z["측정 결과 저장소"]
    end
```

**그림 35-2. 논리 구조: 재현율 조건을 통과한 실행**

```mermaid
flowchart LR
    A["전수 검색 기준표"] --> B["Qdrant 결과 ID와 시간"]
    A --> C["OpenSearch 결과 ID와 시간"]
    B --> D["재현율 조건을 통과한 실행"]
    C --> D
```

## 3. 동작 흐름

질문별로 전수 검색 상위 k개와 실제 결과의 교집합 비율을 구한 뒤 평균을 냅니다. 응답 시간은 정렬해 95% 지점의 값을 고릅니다. 아래 짧은 기록은 계산 방법을 확인할 합성 자료이며 A와 B는 제품 이름이 아닙니다.

**그림 35-3. 동작 흐름: 목표 품질을 만족한 실행 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 벤치마크 설계
    participant C as 결과
    A->>B: 같은 질문과 필터로 호출
    B->>B: 결과 ID와 시간 기록
    B->>C: 목표 품질을 만족한 실행 비교
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　엔진별로 맞춘 검색 조건 → 같은 정답 집합에 대한 재현율과 지연

1. **Skydive에 요청** “이 실습에서 ‘엔진별로 맞춘 검색 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `A 0.5 8 False`인지 확인하세요. “**같은 정답 집합에 대한 재현율과 지연**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 두 엔진이 모두 목표에 못 미치면요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

평균 재현율 0.9 이상을 예시 조건으로 둡니다. 질문 수가 적어 p95가 최댓값이 되는 점도 확인하세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from math import ceil
from statistics import mean

gold = [{"a", "b"}, {"c", "d"}]
runs = {"A": [({"a", "x"}, 6), ({"c", "z"}, 8)],
        "B": [({"b", "a"}, 10), ({"c", "d"}, 14)]}
for name, rows in runs.items():
    recall = mean(len(hit & ref)/len(ref) for (hit, ms), ref in zip(rows, gold))
    times = sorted(ms for hit, ms in rows)
    print(name, recall, times[ceil(.95*len(times))-1], recall >= .9)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
A 0.5 8 False
B 1.0 14 True
```

빠른 A가 품질 조건을 통과하지 못합니다. 실제 비교에는 각 엔진의 쿼리 ID, 결과 ID 목록, 지연 시간, 필터, 오류 여부를 저장하고 누락된 쿼리가 없는지 먼저 검사합니다.

</details>

### 두 엔진에 같은 질문 보내기

[Qdrant 검색 실습](../../../search/qdrant/lessons/05-query-api.md)과 [OpenSearch 실습](../../../search/opensearch/labs/benchmark.md)을 각 환경의 준비 절차에 맞춰 실행합니다. 자체 예제 데이터가 서로 다르므로 그 수치를 바로 비교하지 않습니다. 비교용으로 동일한 원본 벡터 집합을 두 서버에 넣은 뒤 각 실행에서 아래 내용을 기록하세요.

| 항목 | 고정하거나 기록할 내용 |
| --- | --- |
| 입력 | 데이터 해시, 차원, 정규화, 거리 함수, 필터, k, 질문 ID |
| 환경 | 서버 버전, CPU·메모리 한도, 샤드와 복제본 수, 캐시 예열 |
| 변경 | 엔진별 탐색 폭 한 가지씩, 한 번에 요청하는 질문 수 |
| 수집 | 쿼리별 결과 ID, 오류, 클라이언트 경과 시간, 구축 시간, 메모리 최고치 |

각 질문의 기준 이웃은 [31편의 전수 검색](31-exact.md)으로 구합니다. 한쪽만 실패한 요청을 빼면 평균이 좋아 보일 수 있으므로 오류 건수를 따로 남깁니다. 측정하지 않은 칸은 빈칸으로 둡니다.

## 5. 제약과 점검 방법

두 질문으로 꼬리 지연이나 제품 우열을 추정할 수 없습니다. 예열과 측정 구간을 분리하고 실행 순서를 바꿔 반복합니다. 메모리 한도, 인덱스 구축 시간, 디스크 사용량과 오류율도 함께 보고합니다.

## 확인 문제

<details>
<summary>두 엔진이 모두 목표에 못 미치면요?</summary>
<p>비교표에 미달로 남깁니다. 필터별 재현율과 탐색 폭을 다시 확인하고 품질 목표를 바꾼 실험은 새 실행으로 구분합니다.</p>
</details>

## 더 읽기

[OpenSearch 하이브리드 검색](../../../search/opensearch/lessons/06-vector-hybrid.md) · [검색 평가 지표 정의](https://ir-measur.es/en/latest/measures.html) · [OpenSearch 필터 적용 시점](https://docs.opensearch.org/latest/vector-search/filter-search-knn/index/) · [Qdrant 인덱스 구성](https://qdrant.tech/documentation/manage-data/indexing/) · [검색 품질과 복구 프로젝트](../../../capstones/search-quality-recovery.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>가상 기록으로 계산한 재현율과 응답 시간</summary>

같은 질문 두 개로 만든 가상 기록입니다. 실행 이름 뒤에 평균 이웃 재현율, p95 응답 시간(ms), 목표 재현율 0.9 이상인지가 차례로 나옵니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 실행 A | `A 0.5 8 False` | 응답은 8ms로 짧지만 질문마다 필요한 이웃 둘 중 하나만 찾았습니다. |
| 실행 B | `B 1.0 14 True` | 14ms가 걸렸고 두 질문 모두 기준 이웃을 전부 찾았습니다. |

두 실행은 계산 예제입니다. 실제 검색 엔진을 비교할 때는 A도 목표 재현율에 도달하도록 조정한 다음 응답 시간을 다시 재세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 34편](34-filters.md) · [RAG 60편 목차](../README.md) · [36편 →](36-sql.md)
