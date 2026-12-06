# 10. 분산 학습 — 나누고, 모으고, 덜 보내고, 늦게 받는다

[← 09 ViT와 디퓨전 가속](09-vision-diffusion.md) · [학습 순서](../learning-path.md)

[용어 사전](../glossary.md#10-분산-학습) · 원 강의 [Lecture 19 - Distributed Training I](https://www.youtube.com/watch?v=pU6l6sDQ_SA) (52분), [Distributed Training II](https://www.youtube.com/watch?v=W0acduQHHjY) (60분)

**한 줄 요약:** 175B 모델을 GPU 1장으로 학습하면 355년이 걸립니다. 그래서 **데이터(DP)·층(PP)·텐서(TP)·시퀀스(SP)**로 나누고, all-reduce로 기울기를 모으고, ZeRO·FSDP로 중복 메모리를 없앱니다. 그다음 병목은 네트워크라서 **기울기를 압축(99.9% 희소, 1bit)**하고, 광속이 정한 지연은 **늦게 받아도 되게(지연 기울기 갱신)** 만듭니다.

이 강의를 마치면:

- 병렬화 4종이 각각 무엇을 나누고 언제 쓰는지 설명합니다.
- 파라미터 서버·ring·recursive halving all-reduce의 시간·대역폭을 비교합니다.
- 파라미터당 16바이트에서 ZeRO 단계별 GPU 메모리를 계산하고 LAB으로 확인합니다.
- DGC에서 모멘텀 보정·워밍업이 왜 필요한지, 지연 기울기에 보정 항이 왜 필요한지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 데이터 병렬(DP) | 같은 요리책, 다른 재료 | 모델 복제, 데이터를 나눠 각자 기울기 → 합산 |
| 파이프라인 병렬(PP) | 조립 라인 | 층을 GPU마다 나눔. 마이크로배치로 빈 시간 줄임 |
| 텐서 병렬(TP) | 한 장을 여럿이 나눠 계산 | 한 층의 행렬을 열·행으로 분할 |
| 시퀀스 병렬(SP) | 책을 장별로 나눠 읽기 | 토큰 차원 분할. Ulysses(all-to-all), Ring Attention |
| all-reduce | 모두의 합을 모두에게 | 기울기 동기화의 기본 연산 |
| ZeRO / FSDP | 짐을 나눠 들기 | 옵티마이저 상태·기울기·가중치를 GPU마다 1/N씩 보관 |
| DGC | 큰 것만 보내고 나머지는 적립 | top 0.1% 기울기만 보내고 나머지는 로컬 누적 |
| 지연 기울기 | 숙제 지각 허용 | i번째 기울기를 i+D 스텝에 반영 |

## 2. 구조: 병렬화 4종과 3D 조합

**그림 10-1. 물리 구조: 병렬화 4종에서 GPU마다 갖는 것**

```mermaid
flowchart TB
    subgraph DP["데이터 병렬"]
      d1["GPU1: 전체 모델 + 데이터 1/N"] --- d2["GPU2: 전체 모델 + 데이터 1/N"]
    end
    subgraph PP["파이프라인 병렬"]
      p1["GPU1: 층 1~L/2"] --> p2["GPU2: 층 L/2~L"]
    end
    subgraph TP["텐서 병렬"]
      t1["GPU1: A의 왼쪽 열 / B의 위쪽 행"] --- t2["GPU2: A의 오른쪽 열 / B의 아래쪽 행"]
    end
    subgraph SP["시퀀스 병렬"]
      s1["GPU1: 1장"] --- s2["GPU2: 2장"] --- s3["GPU3: 3장"]
    end
    DP & PP & TP --> H["3D: 예 32 GPU = DP 4 × PP 4 × TP 2<br/>TP는 노드 안(고대역), DP·PP는 노드 간<br/>분할 방식은 Alpa 같은 자동 탐색"]
```

**그림 10-2. 논리 구조: 3D 병렬의 rank 격자와 그룹별 통신**

```mermaid
flowchart LR
    R["rank 32개<br/>DP 4 x PP 4 x TP 2"] --> TPG["TP 그룹 (2 rank)<br/>층 안 행렬 분할<br/>층마다 all-reduce"]
    R --> PPG["PP 그룹 (4 rank)<br/>층 구간 분할<br/>단계 사이 send/recv"]
    R --> DPG["DP 그룹 (4 rank)<br/>같은 모델 조각의 복제본<br/>스텝마다 기울기 all-reduce"]
    TPG -. "통신 가장 잦음 → 노드 안 NVLink" .-> PL["배치 규칙"]
    DPG -. "통신 드묾 → 노드 간" .-> PL
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class TPG,PPG,DPG ctrl
    class R,PL proc
```

## 3. 동작 흐름: Ring all-reduce (4노드)

**그림 10-3. 동작 흐름: Ring all-reduce (4노드)**

```mermaid
sequenceDiagram
    autonumber
    participant N0
    participant N1
    participant N2
    participant N3
    N0->>N1: 조각 전달
    N1->>N2: 조각 전달
    N2->>N3: 조각 전달
    N3->>N0: 조각 전달
    Note over N0,N3: 각자 받은 조각을 더하며 N−1단계 반복(reduce-scatter)
    Note over N0,N3: 완성된 조각을 다시 N−1단계 돌림(all-gather) → 모두가 전체 합을 가짐
    Note over N0,N3: 노드당 대역폭 O(1), 이웃하고만 통신
```

## 4. 기능 한눈에

### 통신 방식 비교

| 방식 | 시간 | 노드당 대역폭 |
| --- | --- | --- |
| 파라미터 서버 | O(1) | 서버가 O(N) — 병목 |
| 순차 all-reduce | O(N) | O(N) |
| Ring all-reduce | O(N) | O(1) |
| 병렬 all-reduce | O(1) | O(N), 전체 O(N²) |
| Recursive halving·doubling | O(log N) | O(1) |

원시 연산: scatter(다른 조각 분배) vs broadcast(같은 것 분배), gather vs reduce(받아서 합), all-gather vs all-reduce(합하느냐).

### ZeRO 메모리 계산

파라미터당 FP16 가중치 2 + 기울기 2 + Adam 상태 12(FP32 마스터·모멘텀·분산) = 16바이트. 80GB GPU에서 단순 DP는 약 5B 모델까지입니다(활성값 제외). N=64일 때:

| 단계 | 파라미터당 바이트 | 80GB에 들어가는 모델 |
| --- | --- | --- |
| DP | 16 | 약 5B |
| ZeRO-1(옵티마이저 분할) | 2 + 2 + 12/N | 약 19B |
| ZeRO-2(+기울기) | 2 + 14/N | 약 36B |
| ZeRO-3 = FSDP(+가중치) | 16/N = 0.25 | 약 320B |

통신량은 DP all-reduce 약 2P, ZeRO-3 약 3P(필요할 때 all-gather 2회 + reduce-scatter)로 메모리를 통신과 바꿉니다.

### 파이프라인·텐서·시퀀스

- PP: 단순 실행은 F0→F3 → B3→B0 순서라 활용률 25%. 마이크로배치(16 → 4×4)로 57%.
- TP(Megatron): MLP 첫 행렬은 열 분할, 둘째는 행 분할 → 중간 통신 없이 마지막 all-reduce 한 번. 어텐션은 헤드 단위로 나눠 같은 구조.
- SP: Ulysses는 all-to-all로 토큰 분할 ↔ 헤드 분할(병렬도 상한 = 헤드 수). Ring Attention은 K·V 청크를 링으로 돌려 어텐션 맵의 대각선을 차례로 채움. 노드 안 900GB/s·노드 간 50GB/s면 노드 안은 all-to-all, 노드 간은 ring으로 2단 구성.

### 대역폭 병목: 기울기 압축

| DGC 구성(99.9% 희소) | 정확도 손실 |
| --- | --- |
| 단순 프루닝 | 수렴 실패 |
| + 로컬 누적 | 1.5% |
| + 모멘텀 보정(기울기가 아니라 속도를 누적) | 0.36% |
| + 워밍업(학습률·희소율 점진 증가), clipping | 0% |

ImageNet 597배, 언어모델 약 400배, 음성 약 600배 압축(1000배가 아닌 이유는 인덱스와 밀집 bias). ring all-reduce에서는 노드마다 희소 패턴이 달라 점점 밀집해지므로 PowerSGD처럼 저랭크로 차원을 맞추기도 합니다. 1bit SGD(부호 + 오차 누적), TernGrad(+τ/0/−τ), 확률적 반올림(기댓값 보존)도 있습니다.

### 지연 병목: 지연 기울기 갱신

랙 안 μs, 데이터센터 ms, 대륙 간 수백 ms(상하이 → 보스턴 광속만 162ms). 대역폭은 돈으로 사지만 지연은 물리 한계입니다. i번째 기울기를 i+D 스텝에 반영하면 통신과 계산이 겹치고, D스텝 전 평균에 이미 들어 있는 내 기울기를 빼는 보정 항이 정확도를 지킵니다(D=10에서 보정 있음 89.3 vs 없음 86.9). 라즈베리파이 8대에서 7.5배(FedAvg는 4.2배).

## 5. LAB (복사해 실행)

```bash
source ai-inference/efficient-ai/labs/env.sh
```

### LAB 10-1. ZeRO 단계별 GPU 메모리

```bash
eff zero
eff zero --params 70 --gpus 64
```

예상 출력:

<!-- lab: expect -->
```text
7B 파라미터, GPU 8장. 활성값 제외
  DP(복제)                        104.3 GB/GPU
  ZeRO-1(옵티마이저 분할)               35.9 GB/GPU
  ZeRO-2(+기울기)                   24.4 GB/GPU
  ZeRO-3/FSDP(+파라미터)             13.0 GB/GPU
통신량(한 스텝, 파라미터 수 기준): DP all-reduce ≈ 2P, ZeRO-3 ≈ 3P (all-gather 2회 + reduce-scatter)
70.0B 파라미터, GPU 64장. 활성값 제외
  DP(복제)                       1043.1 GB/GPU
  ZeRO-1(옵티마이저 분할)              273.0 GB/GPU
  ZeRO-2(+기울기)                  144.6 GB/GPU
  ZeRO-3/FSDP(+파라미터)             16.3 GB/GPU
통신량(한 스텝, 파라미터 수 기준): DP all-reduce ≈ 2P, ZeRO-3 ≈ 3P (all-gather 2회 + reduce-scatter)
```

7B·8장이면 ZeRO-1만으로 80GB GPU에 들어가고, 70B·64장이면 ZeRO-3(FSDP)만 들어갑니다. 여기에 활성값이 더해지므로 실제로는 활성 재계산(checkpointing)이나 TP·PP를 함께 씁니다.

### LAB 10-2. all-reduce 실측

PyTorch gloo 백엔드로 한 대의 CPU 안에서 프로세스 4개가 all-reduce를 합니다. 크기 4KB~16MB, 값이 맞는지(반복할 때마다 4배씩 합해져 4⁶ = 4096)도 확인합니다.

```bash
eff allreduce
```

예상 출력:

<!-- lab: expect -->
```text
gloo all-reduce, 프로세스 4개(한 대의 CPU 안). 값 검증: 각 원소 = 4096 이어야 함
       0.00 MB      1.97 ms  버스 대역폭   0.00 GB/s  값 4096
       0.26 MB      3.90 ms  버스 대역폭   0.10 GB/s  값 4096
       4.19 MB      4.93 ms  버스 대역폭   1.28 GB/s  값 4096
      16.78 MB     20.38 ms  버스 대역폭   1.23 GB/s  값 4096
```

- 작은 메시지는 시간이 거의 일정합니다(지연이 지배). 큰 메시지로 갈수록 대역폭이 포화합니다.
- 버스 대역폭 = 2(N−1)/N × 크기 / 시간. ring all-reduce에서 각 노드가 실제로 주고받는 양 기준입니다.
- 같은 CPU 안 메모리 복사라 1~2GB/s 수준입니다. NVLink(수백 GB/s)·InfiniBand(수십 GB/s)와의 차이가 실제 클러스터에서 TP는 노드 안, DP는 노드 간으로 배치하는 이유입니다.
- `eff allreduce --world 2`로 바꿔 보세요.

실제 여러 노드로 해 보려면 [분산 학습 코스](../../../ai-mlops/distributed-training/README.md)의 Docker Slurm 3노드 LAB으로 이어집니다.

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| DP | 모델 전체가 GPU 하나에 들어가야 함 | 큰 모델은 ZeRO·TP·PP 필요 |
| ZeRO-3·FSDP | 매 층 all-gather 통신 | 통신 약 1.5배, 고대역 네트워크 필요 |
| PP | 파이프라인 버블, 단계 간 불균형 | 마이크로배치·스케줄 조정 |
| TP | 층마다 all-reduce | 노드 안(NVLink)에서만 효율적 |
| Ulysses SP | 병렬도 ≤ 헤드 수 | 더 길면 Ring Attention 결합 |
| DGC | 희소 패턴 불일치로 all-reduce 중 밀집화 | 패턴 공유·재프루닝·저랭크(PowerSGD) |
| 지연 기울기 | 오래된 기울기 사용 | 보정 항 없으면 정확도 하락 |
| LAB 10-2 | 한 대 안의 프로세스 | 네트워크 지연·대역폭은 실제 클러스터와 다름 |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| GPU를 늘려도 속도가 비례하지 않음 | 통신 병목(연산·메모리·네트워크 중 네트워크) | 통신·계산 겹치기, 기울기 압축, 배치 확대 |
| OOM: 옵티마이저 상태 | Adam 12바이트/파라미터 | ZeRO-1 → 2 → 3 순서로 |
| gloo 경고 `Address family not supported` | IPv6 없는 환경의 localhost 해석 | 무해. LAB은 TORCH_CPP_LOG_LEVEL=ERROR로 숨김 |
| allreduce가 멈춤 | 포트 충돌, 방화벽 | 다시 실행(무작위 포트), `--world 2`로 축소 |
| 기울기 압축 후 정확도 하락 | 모멘텀 보정·워밍업 누락 | 속도(velocity) 누적, 학습률·희소율 워밍업 |

## 8. 확인 문제

1. 13B 모델을 GPU 16장에 ZeRO-3로 올리면 파라미터·기울기·옵티마이저만 GPU당 몇 GB인가요?
2. ring all-reduce가 파라미터 서버보다 확장성이 좋은 이유는?
3. Megatron TP에서 첫 행렬을 열로, 둘째를 행으로 나누는 이유는?
4. DGC에서 기울기 대신 속도를 누적해야 하는 이유는?
5. 지연 D=5인 기울기 평균에서 자기 기울기를 빼는 보정 항이 필요한 이유는?

<details><summary>정답 보기</summary>

1. 13 × 10⁹ × 16 / 16 = 13 × 10⁹바이트 ≈ 13GB(12.1GiB).
2. 노드마다 이웃과만 통신해 노드당 대역폭이 노드 수와 무관(O(1)). 서버는 O(N)을 혼자 받음.
3. 첫 행렬 출력 Y1·Y2가 각자 둘째 행렬의 해당 행과만 곱해지므로 중간 통신 없이 마지막 all-reduce 한 번이면 됨.
4. 모멘텀 SGD의 갱신은 속도로 이루어지므로, 기울기를 누적해 나중에 모멘텀을 적용하면 원래 최적화 경로와 달라짐.
5. D스텝 전 평균에는 내 기울기가 이미 포함돼 있어, 로컬 갱신과 합치면 같은 기울기가 두 번 반영됨.

</details>
