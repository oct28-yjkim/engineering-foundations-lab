# 07. 병렬화 — 데이터·텐서·파이프라인·ZeRO

[← 이전: 06 커널과 Triton](06-kernels-triton.md) · [학습 순서](../learning-path.md) · [다음: 08 스케일링 법칙 →](08-scaling-laws.md)

[용어 사전](../glossary.md#07-병렬화) · 원 강의 Lecture 7 "Parallelism" (코드) + Lecture 8 "Parallelism basics" (Tatsu Hashimoto) · [Lecture 7 실행형 코드](https://cs336.stanford.edu/lectures/?trace=lecture_07) · [Lecture 8 슬라이드 PDF](https://github.com/stanford-cs336/lectures/blob/main/lecture_08.pdf) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A2 systems](https://github.com/stanford-cs336/assignment2-systems)

학습 데이터만 나누면 각 GPU에는 여전히 모델 전체가 있어야 합니다. 모델 자체가 한 장에 들어가지 않을 때 가중치와 기울기, 행렬, 층을 나누는 방법을 비교합니다. 나눈 뒤 GPU 사이에 어떤 값이 오가는지도 확인합니다.

이 강의를 마치면:

- all-reduce = reduce-scatter + all-gather를 실제 프로세스 4개로 확인합니다.
- DDP를 직접 구현하고 단일 프로세스 학습과 결과가 같음을, 기울기를 한 번에 묶어 보내면 통신이 빨라짐을 봅니다.
- ZeRO-1로 옵티마이저 상태가 1/world로 줄어도 결과는 같음을 확인합니다.
- 7B 모델 학습에 GPU당 메모리가 ZeRO 단계별로 얼마인지 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| rank / world | 팀원 번호 / 팀 인원 | 프로세스 번호와 전체 수. 보통 GPU 1장 = rank 1개 |
| all-reduce | 모두의 숫자를 더해 모두에게 나눠 줌 | 합계를 모든 rank가 가짐. 링 방식이면 데이터량 2(n−1)/n |
| reduce-scatter | 더한 결과를 조각내 각자 한 조각씩 | rank i는 합계의 i번째 조각만 |
| all-gather | 각자의 조각을 모두 모음 | 모든 rank가 전체를 가짐 |
| DDP | 같은 책을 여러 명이 다른 장으로 공부 후 메모 합치기 | 모델 복제, 배치 분할, 역전파 후 기울기 all-reduce |
| ZeRO / FSDP | 메모장을 나눠 들고 다니기 | 상태(1)·기울기(2)·가중치(3)를 rank끼리 분할 |
| 텐서 병렬 | 큰 표를 열 단위로 나눠 계산 | 행렬을 GPU에 쪼개 각자 곱하고 합침. 층마다 통신 |
| 파이프라인 병렬 | 조립 라인 | 층 묶음을 GPU에 배치, 마이크로배치를 흘려 보냄. 버블이 생김 |

## 2. 구조: 큰 학습의 병렬화 배치

**그림 7-1. 물리 구조: 큰 학습의 노드·GPU 배치**

```mermaid
flowchart TB
    subgraph Node1["노드 1 (GPU 8장, NVLink 수백 GB/s)"]
        TP1["텐서 병렬 그룹<br/>(같은 층을 8장이 나눔)"]
    end
    subgraph Node2["노드 2"]
        TP2["텐서 병렬 그룹"]
    end
    subgraph Node3["노드 3"]
        TP3["텐서 병렬 그룹"]
    end
    Node1 -->|"파이프라인: 다음 층 묶음<br/>(InfiniBand, 점대점)"| Node2
    Node2 --> Node3
    DP["데이터 병렬/FSDP 차원<br/>(위 구성 전체를 복제, 기울기 all-reduce)"] -.-> Node1
```

**그림 7-2. 논리 구조: 병렬화가 나누는 대상과 통신**

```mermaid
flowchart LR
    DP["데이터 병렬 · FSDP"] -->|"배치를 나눔"| AR["기울기 all-reduce<br/>FSDP는 all-gather + reduce-scatter"]
    TP["텐서 병렬"] -->|"층 안 행렬을 나눔"| TPC["블록마다 all-reduce"]
    PP["파이프라인 병렬"] -->|"층 묶음을 나눔"| P2P["점대점 활성값 전송<br/>버블 생김"]
    SP["시퀀스·컨텍스트 병렬"] -->|"길이를 나눔"| KV["K·V 교환"]
    AR -->|"함께 설계"| MESH["device mesh"]
    TPC -->|"함께 설계"| MESH
    P2P -->|"함께 설계"| MESH
```

통신량이 많은 텐서 병렬은 가장 빠른 노드 안 연결에, 통신이 드문 데이터 병렬은 바깥에 둡니다.

## 3. 동작 흐름: DDP 한 스텝

**그림 7-3. 동작 흐름: DDP 한 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant R0 as rank 0
    participant R1 as rank 1..n−1
    Note over R0,R1: 시작 시 rank 0의 가중치를 broadcast해 모두 같게
    R0->>R0: 배치의 1/n 조각으로 순전파·역전파
    R1->>R1: 다른 조각으로 순전파·역전파
    R0->>R1: 기울기 all-reduce (합계 ÷ n)
    Note over R0,R1: 개선: 층별 기울기가 준비되는 대로 비동기 전송, 작은 텐서는 묶어서(bucket)
    R0->>R0: 같은 기울기로 옵티마이저 갱신
    R1->>R1: 같은 갱신 → 가중치가 계속 동일
```

## 4. 기능 한눈에

**분할 단위와 통신**

| 방식 | 나누는 것 | 통신 |
| --- | --- | --- |
| DDP | 배치 | 스텝당 기울기 all-reduce |
| ZeRO-1 | + 옵티마이저 상태 | DDP와 같음(reduce-scatter + all-gather) |
| ZeRO-2 | + 기울기 | 같음 |
| ZeRO-3 / FSDP | + 가중치 | 층마다 all-gather(앞·뒤) → 1.5배 |
| 텐서 병렬 | 행렬 | 층마다 all-reduce |
| 파이프라인 | 층 | 단계 사이 활성값 점대점 |
| 시퀀스·문맥 병렬 | 길이 | 어텐션 시 교환 |
| 전문가 병렬 | MoE 전문가 | all-to-all |

**절약하는 메모리와 한계**

| 방식 | 메모리 절감 | 한계 |
| --- | --- | --- |
| DDP | 없음(전부 복제) | 모델이 한 장에 들어가야 |
| ZeRO-1 | 상태 1/n | 기울기·가중치는 복제 |
| ZeRO-2 | 기울기도 1/n |  |
| ZeRO-3 / FSDP | 전부 1/n | 통신을 계산과 겹쳐야 |
| 텐서 병렬 | 가중치·활성값 1/n | 노드 안(8장)까지가 보통 |
| 파이프라인 | 층 1/n | 버블 (s−1)/m |
| 시퀀스·문맥 병렬 | 활성값 1/n | 긴 문맥용 |
| 전문가 병렬 | 전문가 1/n | 04강 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장치에 나눈 텐서 → 통신 전후의 모양과 값

1. **Skydive에 요청** “이 실습에서 ‘장치에 나눈 텐서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 7-1. 집합 통신 세 가지’입니다.
3. **결과 확인** **통신 전후의 모양과 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** all-reduce를 reduce-scatter + all-gather로 나누면 ZeRO에 어떤 이점이 있나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원. GPU 대신 gloo 백엔드로 같은 머신의 프로세스 4개를 띄웁니다. 통신 대상만 NCCL·GPU에서 gloo·CPU로 바뀌고 코드 구조는 A2와 같습니다.

### LAB 7-1. 집합 통신 세 가지

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a2/ddp.py collectives
```

예상 출력:

<!-- lab: expect -->
```text
[rank 0] 입력            [0.0, 1.0, 2.0, 3.0]
[rank 1] 입력            [1.0, 2.0, 3.0, 4.0]
...
[rank 0] all-reduce      [6.0, 10.0, 14.0, 18.0]
[rank 0] reduce-scatter  [6.0]  (자기 몫 한 칸만)
[rank 1] reduce-scatter  [10.0]  (자기 몫 한 칸만)
[rank 0] all-gather 후   [6.0, 10.0, 14.0, 18.0]  (= all-reduce 결과)
```

### LAB 7-2. 대역폭 재기

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a2/ddp.py bandwidth --mb 16
```

예상 출력:

<!-- lab: expect -->
```text
world=4, 16 MiB all-reduce 1회 59.6 ms → 버스 대역폭 0.39 GiB/s (gloo, 같은 머신 프로세스 간)
```

버스 대역폭 = 데이터 크기 x 2(n−1)/n ÷ 시간입니다. GPU NVLink는 수백 GB/s라 여기 숫자의 1000배 정도입니다.

### LAB 7-3. DDP 직접 구현: 텐서별 vs 한 번에

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a2/ddp.py ddp
py ai-models/cs336/labs/a2/ddp.py ddp --flat
```

예상 출력:

<!-- lab: expect -->
```text
world=4, 스텝 20, 전체 배치 64 (텐서별 all-reduce, 통신 1015 ms)
rank 사이 가중치 최대 차이      0.0e+00  (0이어야 함)
단일 프로세스 학습과 최대 차이  1.2e-07  (부동소수 합산 순서 차이 수준)
world=4, 스텝 20, 전체 배치 64 (평탄화 1회 all-reduce, 통신 418 ms)
```

통신 시간은 실행마다 흔들리지만 "평탄화가 2~4배 빠르다"는 구도는 같습니다. 작은 텐서를 하나씩 보내면 호출마다 지연(latency)이 붙기 때문이고, 그래서 PyTorch DDP는 버킷(약 25MB)으로 묶습니다. A2 원판은 여기에 역전파 훅으로 통신을 계산과 겹치는 버전까지 구현합니다.

### LAB 7-4. ZeRO-1(옵티마이저 상태 분할)

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a2/ddp.py zero1
```

예상 출력:

<!-- lab: expect -->
```text
[rank 0] AdamW 상태 12,680 바이트 (전체 복제라면 50,696 바이트, 1/4)
ZeRO-1 결과와 단일 프로세스 학습의 최대 차이 1.1e-07
```

### LAB 7-5. 파이프라인 버블과 ZeRO 메모리 계산

```bash
source ai-models/cs336/labs/env.sh
cs336 parallel
cs336 parallel --params 70
```

예상 출력:

<!-- lab: expect -->
```text
파이프라인 단계 4, 마이크로배치 4: 버블/유효 = (s-1)/m = 0.75
파이프라인 단계 4, 마이크로배치 16: 버블/유효 = (s-1)/m = 0.19
GPU 8장, 파라미터 7.0B, 혼합 정밀도 AdamW(bf16 가중치2 + 기울기2 + fp32 상태 K=12)
  DDP                    파라미터당 16.00바이트 → GPU당   112.0 GB
  ZeRO-1(상태 분할)          파라미터당  5.50바이트 → GPU당    38.5 GB
  ZeRO-2(+기울기)           파라미터당  3.75바이트 → GPU당    26.2 GB
  ZeRO-3/FSDP(+가중치)      파라미터당  2.00바이트 → GPU당    14.0 GB
```

7B는 DDP로는 H100(80GB) 한 장에 안 들어가지만 ZeRO-1부터 들어갑니다. `--params 70`이면 ZeRO-3로도 GPU 8장(140GB/장)이 모자라 텐서·파이프라인 병렬이 필요해집니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 데이터 병렬 | 전체 배치가 커지면 일정 크기(임계 배치) 이후 효율↓ | 배치 키우는 데 한계, 다른 병렬화와 결합 |
| ZeRO-3 | 층마다 가중치 all-gather | 다음 층을 미리 가져오기(prefetch)로 겹치기 |
| 텐서 병렬 | 층마다 통신, 노드 밖은 느림 | 보통 노드 안 8장 이내 |
| 파이프라인 | 버블, 스케줄 복잡(1F1B, 인터리브) | 마이크로배치 m ≫ 단계 s |
| 네트워크 | 노드 안 NVLink ≫ 노드 사이 InfiniBand | 통신 많은 축을 안쪽에 |
| 이 LAB | gloo·CPU, 4프로세스 | 정확성·구조 확인용, 속도 수치는 다름 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| rank마다 가중치가 조금씩 다름 | 시작 broadcast 누락, 기울기 평균 누락 | 초기 broadcast, all-reduce 후 ÷ world |
| 프로세스가 멈춤(hang) | 일부 rank만 집합 통신 호출 | 모든 rank가 같은 순서로 호출 |
| 통신이 너무 느림 | 작은 텐서 여러 번 전송 | 버킷·평탄화 |
| gloo 경고(IPv6 등) | 로컬 주소 해석 | `TORCH_CPP_LOG_LEVEL=ERROR`(LAB에 이미 설정) |

## 8. 확인 문제

1. all-reduce를 reduce-scatter + all-gather로 나누면 ZeRO에 어떤 이점이 있나요?
2. DDP에서 기울기를 합칠 때 합계가 아니라 평균을 쓰는 이유는?
3. ZeRO-3가 ZeRO-1보다 통신량이 약 1.5배인 이유는?
4. 파이프라인 단계 8에서 버블을 10% 근처로 줄이려면 마이크로배치가 몇 개 필요한가요?
5. 텐서 병렬을 노드 밖으로 확장하지 않는 이유는?

<details><summary>정답 보기</summary>

1. reduce-scatter 후 각 rank는 자기 조각의 기울기만 갖고 그 조각의 옵티마이저 상태로 갱신한 뒤, 갱신된 가중치만 all-gather하면 됩니다. 통신량은 DDP와 같고 상태는 1/n입니다.
2. 단일 프로세스에서 전체 배치 평균 손실로 학습한 것과 같은 기울기를 만들기 위해서입니다(학습률 의미 유지).
3. 기울기 reduce-scatter(1)에 더해 순전파·역전파 때 가중치 all-gather를 각각 해야 해서(0.5 + 0.5) 약 1.5배가 됩니다.
4. (s−1)/m ≈ 0.1 → m ≈ 70. LAB 출력처럼 m=64면 0.11입니다.
5. 층마다 all-reduce가 필요해 통신이 잦은데, 노드 사이 대역폭이 노드 안보다 훨씬 낮아 계산보다 통신이 오래 걸립니다.

</details>
