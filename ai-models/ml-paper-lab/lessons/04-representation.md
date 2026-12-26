# 04. 표현 학습 딥다이브 — PCA, k-means, 그리고 DL로 넘어가는 이유

[← 03 트리와 앙상블](03-ensembles.md) · [학습 순서](../learning-path.md) · [다음 코스: DL 논문 실험 →](../../dl-paper-lab/README.md)

[용어 사전](../glossary.md#04-표현-학습) · 논문 [ML08 k-means](../papers.md#ml08--k-means의-원전) · [ML09 PCA](../papers.md#ml09--pca의-기하학)

정답이 없는 데이터에서 전체 모양을 간단히 보고 싶다면 어떻게 할까요? PCA는 데이터가 넓게 퍼진 방향을 찾아 좌표 수를 줄입니다. k-means는 가까운 점들을 묶고 각 묶음의 중심을 다시 계산하는 과정을 반복합니다.

이 강의를 마치면:

- PCA 고윳값·방향을 손으로 계산하고, 부호가 반대여도 같은 답인 것을 확인합니다.
- 분산이 작은 방향에 클래스 정보가 있어 PCA가 정보를 지우는 반례를 실행합니다.
- k-means 군집 번호가 시드마다 바뀌어도 같은 분할인 것을 확인합니다.
- 단위(스케일)와 초기값이 k-means 결과를 바꾸는 것을 실측합니다.
- XOR 네 점을 직선 하나로 나눌 수 없음을 확인하고 DL로 넘어갑니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 표현(representation) | 같은 물건을 다른 각도에서 찍은 사진 | 데이터를 나타내는 좌표·특성의 집합 |
| 비지도 학습 | 정답지 없이 정리하기 | 레이블 없이 데이터 구조를 찾는 학습 |
| 주성분 분석(PCA) | 사진을 가장 길쭉하게 보이는 각도로 돌리기 | 데이터가 가장 넓게 퍼진 방향부터 순서대로 골라 더 적은 좌표로 나타냅니다. |
| 중심화(centering) | 원점을 무게 중심으로 옮기기 | 각 특성에서 평균을 뺌 |
| 공분산 행렬 | 특성끼리 같이 움직이는 정도 표 | 2차원이면 `[[a, b], [b, c]]`. 분모 `n`(모집단)과 `n−1`(표본)을 구분 |
| 고유 벡터·고윳값 | 행렬이 늘이기만 하는 방향과 그 배율 | PCA에서 방향 = 주성분, 고윳값 = 그 방향의 분산 |
| 투영(projection) | 그림자 | 점을 주성분 축 위의 숫자 하나로 바꿈 |
| 재구성 오차 | 그림자로 원래 모양을 되살렸을 때의 차이 | 버린 차원의 분산만큼 생김 |
| 군집화(clustering) | 비슷한 것끼리 상자에 담기 | 레이블 없이 점을 묶음 |
| k-means | 상자 k개의 중심을 옮겨 가며 담기 | 할당(가까운 중심) ↔ 갱신(평균) 반복으로 군집 내 제곱거리 합을 줄임 |
| 로이드(Lloyd) 반복 | 모두 담은 뒤 중심 옮기기 | 배치 방식 k-means. MacQueen 원전의 점 하나씩 갱신(온라인)과 다름 |
| inertia | 상자 안이 얼마나 흩어졌나 | 각 점과 소속 중심 사이 제곱거리의 합 |
| 국소 최적해(local optimum) | 근처에서는 가장 낮은 골짜기 | 더 나은 해가 있어도 반복이 멈추는 지점. 초기값에 따라 다름 |
| 비식별성(non-identifiability) | 이름표만 다른 같은 답 | 고유 벡터 부호, 군집 번호처럼 바꿔도 같은 해 |
| 상호작용 특성 | 두 단서를 곱한 새 단서 | `x₁·x₂` 같은 사람이 만든 비선형 특성 |

## 2. 구조

**그림 4-1. 논리 구조: PCA와 k-means의 계산 단계**

```mermaid
flowchart LR
    subgraph PCA["PCA (pca2)"]
        X[("점 n개 · 2차원")] -->|"평균 빼기"| C["중심화"]
        C -->|"/n로 평균"| COV["공분산 a, b, c"]
        COV -->|"고유분해"| EIG["고윳값 2개<br/>첫 방향"]
        EIG -->|"내적"| PRJ["투영값 n개"]
        PRJ -->|"중심 + 투영·방향"| REC["재구성"]
    end
    subgraph KM["k-means (kmeans)"]
        X2[("점 n개")] -->|"시드 + 가장 먼 점"| INIT["초기 중심 k개"]
        INIT -->|"가까운 중심"| ASG["할당(레이블)"]
        ASG -->|"군집 평균"| UPD["중심 갱신"]
        UPD -.->|"레이블이 바뀌면 반복"| ASG
        UPD -->|"멈춤"| OUT["중심·레이블·inertia"]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class C,COV,EIG,PRJ,REC,ASG,UPD,OUT proc
    class X,X2 store
    class INIT ctrl
```

**물리 구조: 해당 없음** — 모든 계산이 [00강 그림 0-1](00-overview.md#2-구조)의 python3 프로세스 하나 안에서 끝납니다.

| 구성 요소 | 하는 일 | 답이 하나가 아닌 부분 | 비교하는 방법 |
| --- | --- | --- | --- |
| 공분산(모집단 `/n`) | 분산·공분산 계산 | `/n` vs `/(n−1)`로 고윳값 숫자가 달라짐 | 분모를 기록 |
| 첫 주성분 방향 | 분산 최대 방향 | 부호(±), 고윳값이 같으면 방향 자체 | 기준 방향과 내적의 **절댓값** |
| 투영·재구성 | 차원 축소와 복원 | 투영값 부호는 방향 부호를 따라감 | 재구성 결과로 비교 |
| 초기 중심 | 시드로 첫 점, 이후 가장 먼 점 | k-means++의 확률적 초기화가 아님 | 시드 여러 개 + inertia 최소 선택 |
| 레이블 | 군집 번호 | 0과 1을 바꿔도 같은 분할 | `canonical_partition()`으로 묶음만 비교 |

## 3. 동작 흐름

### 3-1. PCA

1. 각 특성에서 평균을 뺍니다. 이 평균도 학습된 상태이므로 학습 세트로만 fit합니다(01강).
2. 2×2 공분산 `a = mean(x²)`, `b = mean(x·y)`, `c = mean(y²)`를 구합니다.
3. 고윳값은 `(a + c ± √((a − c)² + 4b²)) / 2`, 첫 방향 각도는 `½·atan2(2b, a − c)`입니다. 비슷한 두 고윳값을 빼서 방향을 구하지 않아 수치적으로 안정합니다.
4. 각 점을 첫 방향에 내적해 투영값을 얻고, `중심 + 투영값 × 방향`으로 재구성합니다.

### 3-2. k-means (로이드 반복)

**그림 4-2. 동작 흐름: k-means 로이드 반복**

```mermaid
sequenceDiagram
    autonumber
    participant R as 난수 생성기 (seed)
    participant K as kmeans()
    participant P as 점 n개
    R->>K: 첫 중심이 될 점 번호
    K->>K: 나머지 중심 = 기존 중심들에서 가장 먼 점
    loop 최대 iterations번
        K->>P: 각 점을 가장 가까운 중심에 할당
        P-->>K: 레이블 목록
        alt 빈 군집이 생김
            K-->>K: LabError("empty_cluster") (자동 수리 안 함)
        end
        K->>K: 중심 = 군집 평균, inertia 계산
        K->>K: inertia가 이전보다 커지면 오라클 실패
        alt 레이블이 직전과 같음
            K-->>K: converged = true, 멈춤
        end
    end
```

**그림 4-3. 상태 변화: k-means 한 번 실행**

```mermaid
stateDiagram-v2
    state "초기 중심 선택" as INIT
    state "할당" as ASSIGN
    state "중심 갱신" as UPDATE
    state "수렴" as CONVERGED
    state "반복 상한 도달" as CAPPED
    state "실패(빈 군집)" as FAILED
    [*] --> INIT
    INIT --> ASSIGN
    ASSIGN --> FAILED: 점이 없는 군집
    ASSIGN --> UPDATE
    UPDATE --> CONVERGED: 레이블 변화 없음
    UPDATE --> ASSIGN: 레이블 바뀜
    UPDATE --> CAPPED: iterations 소진
    CONVERGED --> [*]
    CAPPED --> [*]: converged=false
    FAILED --> [*]
```

로이드 반복은 inertia를 늘리지 않지만 **전역 최적해를 보장하지 않습니다**. 시작점이 다르면 다른 골짜기에 멈춥니다(LAB 4-6).

## 4. 기능 한눈에

| 기능 | 함수(labs/lab.py) | 확인 명령 |
| --- | --- | --- |
| 2차원 PCA | `pca2(points)` → center·eigenvalues·direction·projections·reconstruction | `ml --lab representation` |
| k-means | `kmeans(points, k, seed, iterations)` → centers·labels·inertia·history·converged | `ml --lab representation --iterations N` |
| 군집 번호 무시 비교 | `canonical_partition(labels)` | `observed.canonical_partition` |
| 제곱거리 | `distance2(a, b)` | `mlpy`로 직접 |
| 표준화 후 군집 | `fit_scaler()` + `transform()` + `kmeans()` | LAB 4-6 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　입력을 표현하는 방식 → 비슷한 표본 사이의 거리

1. **Skydive에 요청** “이 실습에서 ‘입력을 표현하는 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 4-1. 한 직선 위의 점으로 PCA 손계산’입니다.
3. **결과 확인** **비슷한 표본 사이의 거리**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 4-1에서 첫 방향이 (−1,−2)/√5로 나와도 정답인 이유는?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-models/ml-paper-lab/labs/env.sh
```

### LAB 4-1. 한 직선 위의 점으로 PCA 손계산

점 `(1,2),(2,4),(3,6),(4,8)`은 모두 직선 `y = 2x` 위에 있습니다.

```bash
ml --lab representation | mlv observed.pca_center observed.pca_eigenvalues observed.absolute_direction_alignment
```

예상 출력:

<!-- lab: expect -->
```text
observed.pca_center = [2.5, 5]
observed.pca_eigenvalues = [6.25, 0]
observed.absolute_direction_alignment = 1
```

손계산: 중심화하면 x는 `[-1.5,-0.5,0.5,1.5]`, y는 그 두 배입니다. `a = 1.25`, `b = 2.5`, `c = 5`, 고윳값은 `a + c = 6.25`와 0입니다. 첫 방향은 `(1,2)/√5`이고 코드가 `(−1,−2)/√5`를 내도 내적의 절댓값이 1이면 같은 답입니다. 둘째 고윳값이 0이므로 1차원으로 줄여도 재구성 오차가 없습니다.

### LAB 4-2. PCA가 클래스 정보를 지우는 반례

x축으로는 넓게 퍼지고(분산 5), y축으로는 ±0.1만 다른데 **클래스는 y의 부호로 정해지는** 점 8개입니다.

```bash
mlpy - <<'PY'
import lab
pts = [[-3, 0.1], [-1, 0.1], [1, 0.1], [3, 0.1], [-3, -0.1], [-1, -0.1], [1, -0.1], [3, -0.1]]
cls = [1, 1, 1, 1, 0, 0, 0, 0]
p = lab.pca2(pts)
print("고윳값:", [round(v, 4) for v in p["eigenvalues"]], "첫 방향(절댓값):", [round(abs(v), 4) for v in p["direction"]])
for c in (1, 0):
    print(f"클래스 {c}의 1차원 투영값:", sorted(round(z, 3) for z, k in zip(p["projections"], cls) if k == c))
print("버린 y축의 부호만으로 클래스 구분:", all((y > 0) == bool(k) for (_, y), k in zip(pts, cls)))
PY
```

예상 출력:

<!-- lab: expect -->
```text
고윳값: [5.0, 0.01] 첫 방향(절댓값): [1.0, 0.0]
클래스 1의 1차원 투영값: [-3.0, -1.0, 1.0, 3.0]
클래스 0의 1차원 투영값: [-3.0, -1.0, 1.0, 3.0]
버린 y축의 부호만으로 클래스 구분: True
```

PCA로 1차원으로 줄이면 두 클래스의 투영값이 완전히 같아집니다. 분산의 99.8%를 보존했지만 예측에 필요한 정보는 버린 0.2%에 있었습니다. PCA는 레이블을 보지 않으므로 재구성 오차가 작다는 것과 분류가 잘 된다는 것은 다른 질문입니다([ML09](../papers.md#ml09--pca의-기하학)의 한계).

### LAB 4-3. k-means 손계산과 inertia 기록

`(0,0),(0,1),(1,0),(1,1)`과 `(8,8),(8,9),(9,8),(9,9)` 두 덩어리입니다.

```bash
ml --lab representation | mlv observed.kmeans.centers observed.kmeans.inertia observed.kmeans.history observed.canonical_partition
```

예상 출력:

<!-- lab: expect -->
```text
observed.kmeans.centers = [[8.5, 8.5], [0.5, 0.5]]
observed.kmeans.inertia = 4
observed.kmeans.history = [4, 4]
observed.canonical_partition = [[0, 1, 2, 3], [4, 5, 6, 7]]
```

손계산: 각 덩어리 중심은 `(0.5,0.5)`·`(8.5,8.5)`이고 모든 점이 중심에서 `0.5² + 0.5² = 0.5` 떨어져 있어 inertia는 `8 × 0.5 = 4`입니다. 1회차에 이미 정답이고, 2회차에서 레이블이 안 바뀐 것을 확인하고 멈춥니다.

### LAB 4-4. 반복 상한 1이면 "수렴 확인"을 못 한다

```bash
for i in 1 2; do printf 'iterations=%s ' "$i"; ml --lab representation --iterations "$i" | mlv observed.kmeans.inertia observed.kmeans.converged | paste -sd' '; done
```

예상 출력:

<!-- lab: expect -->
```text
iterations=1 observed.kmeans.inertia = 4 observed.kmeans.converged = false
iterations=2 observed.kmeans.inertia = 4 observed.kmeans.converged = true
```

중심은 1회차에 이미 정답이지만, 레이블이 그대로인지 확인하는 반복을 하지 않았으므로 `converged=false`입니다. "답이 맞다"와 "수렴을 확인했다"는 다른 상태입니다(그림 4-3의 반복 상한 도달).

### LAB 4-5. 군집 번호는 바뀌어도 분할은 같다

```bash
for s in 4 5; do echo "seed=$s"; ml --lab representation --seed "$s" | mlv observed.kmeans.labels observed.canonical_partition; done
```

예상 출력:

<!-- lab: expect -->
```text
seed=4
observed.kmeans.labels = [0, 0, 0, 0, 1, 1, 1, 1]
observed.canonical_partition = [[0, 1, 2, 3], [4, 5, 6, 7]]
seed=5
observed.kmeans.labels = [1, 1, 1, 1, 0, 0, 0, 0]
observed.canonical_partition = [[0, 1, 2, 3], [4, 5, 6, 7]]
```

레이블 목록을 그대로 비교하면 다르다고 판정하는 버그가 생깁니다. 함께 묶인 점의 집합으로 비교합니다.

### LAB 4-6. 단위와 초기값이 군집을 바꾼다

나이(년)는 20대·60대로 뚜렷이 갈리고 월급(만 원)은 고르게 퍼진 8명입니다. 원 단위와 표준화 후 각각 시드 8개로 돌려 inertia가 가장 작은 결과를 고릅니다.

```bash
mlpy - <<'PY'
import lab
pts = [[20, 300], [21, 420], [22, 360], [23, 440], [60, 320], [61, 400], [62, 340], [63, 380]]
cols = [list(c) for c in zip(*pts)]
std = [list(p) for p in zip(*(lab.transform(c, lab.fit_scaler(c)) for c in cols))]
for name, data in (("원 단위", pts), ("표준화", std)):
    runs = [lab.kmeans(data, 2, s) for s in range(8)]
    print(name, "시드별 inertia:", [round(r["inertia"], 2) for r in runs])
    best = min(runs, key=lambda r: r["inertia"])
    print(name, "최소 inertia 묶음:", lab.canonical_partition(best["labels"]))
PY
```

예상 출력:

<!-- lab: expect -->
```text
원 단위 시드별 inertia: [7807.2, 7807.2, 7208.0, 7208.0, 7208.0, 7807.2, 7846.67, 7846.67]
원 단위 최소 inertia 묶음: [(0, 2, 4, 6), (1, 3, 5, 7)]
표준화 시드별 inertia: [8.38, 7.64, 9.9, 8.38, 8.38, 8.38, 8.38, 11.18]
표준화 최소 inertia 묶음: [(0, 1, 2, 3), (4, 5, 6, 7)]
```

- 원 단위에서는 월급 차이(수십~백)가 나이 차이(40)보다 커서 **월급이 낮은 쪽·높은 쪽**으로 묶입니다. 나이 구분은 사라집니다.
- 표준화하면 두 특성의 무게가 같아지고, 뚜렷한 간격이 있는 **나이**로 묶입니다(0~3번=20대, 4~7번=60대).
- 표준화 후에도 시드 8개 중 1개(seed=1)만 그 해를 찾았습니다. 나머지는 국소 최적해입니다. 실무 구현이 초기값을 여러 번 바꿔 inertia가 가장 작은 결과를 고르는 이유입니다.
- 어느 쪽이 "맞는" 군집인지는 inertia가 아니라 업무 목적이 정합니다. inertia는 단위가 바뀌면 비교할 수도 없습니다.

### LAB 4-7. XOR: 직선 하나로는 안 된다

`(0,0),(1,1)`은 클래스 0, `(0,1),(1,0)`은 클래스 1입니다. 직선 후보 4,913개를 모두 시도하고, 상호작용 특성 `x·y`를 추가해 봅니다.

```bash
mlpy - <<'PY'
import itertools
pts = [((0, 0), 0), ((1, 1), 0), ((0, 1), 1), ((1, 0), 1)]
grid = [i / 4 for i in range(-8, 9)]
best = max(sum(int((w1 * x + w2 * y + b > 0) == bool(t)) for (x, y), t in pts)
           for w1, w2, b in itertools.product(grid, grid, grid))
print("직선 후보", len(grid) ** 3, "개 중 최고 정답 수:", best, "/ 4")
ok = all(int(x + y - 2 * x * y - 0.5 > 0) == t for (x, y), t in pts)
print("특성 x*y를 추가하면 w=(1,1,-2), b=-0.5로 4/4:", ok)
PY
```

예상 출력:

<!-- lab: expect -->
```text
직선 후보 4913 개 중 최고 정답 수: 3 / 4
특성 x*y를 추가하면 w=(1,1,-2), b=-0.5로 4/4: True
```

선형 모델은 **주어진 특성**의 조합만 학습합니다. 사람이 `x·y`를 만들어 주면 풀리지만, 어떤 특성을 만들지는 사람이 알아야 합니다. PCA도 레이블 없이 좌표를 돌릴 뿐입니다. DL의 은닉층은 손실의 기울기로 **특성 자체를 학습**합니다. 다음 [DL 역전파 LAB](../../dl-paper-lab/lessons/01-backprop-optimization.md)은 이 XOR 네 점(입력·레이블을 −1/+1로 인코딩)을 실제로 학습합니다. 네 점을 맞혔다는 것이 일반화의 증명은 아닙니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| PCA는 2차원, 모집단 공분산(`/n`)만 | 닫힌 식으로 정확한 정답을 내기 위해 | 고차원은 SVD(무작위 SVD 포함)로. 표본 공분산과 고윳값 숫자를 혼동하지 않음 |
| k-means 초기화는 시드 + 가장 먼 점 | 결정적 재현을 위해 | k-means++가 아님. 실무는 초기값 여러 번 + inertia 최소 선택(LAB 4-6) |
| 빈 군집은 자동 수리하지 않고 실패 | 숨은 수정이 결과를 바꾸지 않게 | 서로 다른 점 수보다 큰 k는 거부됨. k를 줄이거나 초기화 변경 |
| 반복 상한 100, 군집 수 상한 8 | 실행 시간·입력 크기 제한 | `converged`를 함께 기록 |
| inertia는 k가 커지면 줄어듦 | 점마다 중심이 있으면 0 | inertia만으로 k를 고르지 않음. 업무 의미·안정성(시드·표본 바꿔 재실행)으로 판단 |
| 밀도 기반·비구형 군집 없음 | 제공 범위 밖 | 초승달·고리 모양 데이터에서 k-means가 실패하는 반례를 직접 구현(E) |

## 7. 문제 해결

| 증상 | 원인 | 확인 방법 |
| --- | --- | --- |
| 실행마다 PCA 방향 부호가 반대 | 고유 벡터 부호는 정해지지 않음 | 내적의 절댓값·재구성 결과로 비교 |
| 시드마다 군집 레이블이 다름 | 번호 비식별성 | `canonical_partition()`으로 비교(LAB 4-5) |
| 시드마다 묶음 자체가 다름 | 국소 최적해 | 시드 여러 개의 inertia 비교, 최소 선택(LAB 4-6) |
| 한 특성이 군집을 독차지 | 단위(스케일) 차이 | 표준화 전후 비교 |
| PCA 후 분류 성능 하락 | 버린 저분산 방향에 클래스 정보 | 원 특성 기준선과 같은 분할에서 비교(LAB 4-2) |
| `invalid_2d_points`·`too_few_distinct_points` | 입력 형식·중복 점 | 점이 `[x, y]` 쌍인지, 서로 다른 점 수가 k 이상인지 |

## 확인 문제

1. LAB 4-1에서 첫 방향이 `(−1,−2)/√5`로 나와도 정답인 이유는?
2. LAB 4-2의 데이터에서 PCA 대신 무엇을 기준선으로 비교해야 하나요?
3. LAB 4-4에서 중심이 정답인데 `converged=false`인 이유는?
4. LAB 4-6에서 원 단위의 최소 inertia(7208)와 표준화 후의 최소 inertia(7.64)를 비교하면 안 되는 이유는?
5. XOR을 선형 모델로 풀 수 있게 만든 것은 무엇이고, DL은 그것을 어떻게 대신하나요?

<details>
<summary>답</summary>

1. 같은 직선(부분공간)을 반대 방향으로 가리킬 뿐입니다. 투영값 부호도 같이 뒤집혀 재구성 결과가 같습니다.
2. 원 특성 그대로(y 포함) 학습한 모델입니다. 같은 분할에서 PCA 전후를 비교해야 PCA가 정보를 지웠는지 알 수 있습니다.
3. 레이블이 직전 반복과 같은지 확인하는 두 번째 반복을 하지 않았기 때문입니다.
4. inertia는 좌표 단위의 제곱이라 단위가 다르면 숫자 크기가 다른 양입니다. 같은 데이터·같은 전처리 안에서만 비교합니다.
5. 사람이 만든 상호작용 특성 `x·y`입니다. DL은 은닉층의 비선형 변환을 손실의 기울기로 학습해 필요한 특성을 스스로 만듭니다.

</details>

---

[← 03 트리와 앙상블](03-ensembles.md) · [학습 순서](../learning-path.md) · [다음 코스: DL 논문 실험 →](../../dl-paper-lab/README.md)
