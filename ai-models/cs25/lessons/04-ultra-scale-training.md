# 04. 수천 GPU로 학습 확장하기 — 5가지 병렬화와 통신을 숨기는 기술

[← 03 SSM과 트랜스포머](03-ssm-vs-transformers.md) · [학습 순서](../learning-path.md) · [다음: 05 사전학습의 미래 →](05-future-of-pretraining.md)

[용어 사전](../glossary.md#04-수천-gpu-학습) · 원 강연 [V6 I The Ultra-Scale Talk: Scaling Training to Thousands of GPUs](https://www.youtube.com/watch?v=I5BKi32IEa8) (62분, 2026-04-23) · 강연자: Nouamane Tazi (Hugging Face, Ultra-Scale Playbook 주저자·Nanotron 개발자)

GPU 수천 장이 서로의 계산 결과를 기다리느라 멈춰 있다면 장비를 늘려도 효과가 작습니다. 학습 작업을 어떻게 나눠야 한쪽에서 결과를 전송하는 동안 다른 계산을 계속할 수 있는지 살펴봅니다.

이 강연을 마치면:

- DP → ZeRO-1/2/3(FSDP)이 각각 무엇을 나누고 어떤 통신으로 바꾸는지 설명합니다.
- 텐서 병렬에서 열 분할 → 행 분할 순서와 AllReduce 위치, 어텐션을 헤드 축으로 나누는 이유를 말합니다.
- PP·CP·EP를 언제 쓰는지, 각각의 병목(버블, KV 교환, all-to-all과 CPU-GPU 동기화)을 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 기울기 누적 | 나눠 풀고 점수 합산 | 데이터를 작은 묶음으로 나눠 기울기를 여러 번 계산해 더한 뒤 가중치를 한 번 갱신합니다. |
| AllReduce | 모두가 합계를 받음 | 여러 GPU 값의 분산 합 = Reduce-Scatter + All-Gather |
| Reduce-Scatter | 합계를 조각내 나눠 가짐 | 합을 구하되 각 GPU는 자기 조각만 받음 |
| All-Gather | 조각을 모아 전체 복원 | 각 GPU의 조각을 모두에게 모음 |
| ZeRO-1/2/3 | 짐을 점점 더 나눠 들기 | 옵티마이저 상태 / + 기울기 / + 파라미터까지 분할 |
| FSDP | 필요할 때만 빌려 쓰기 | ZeRO-3. 층마다 파라미터를 모아(all-gather) 계산 후 바로 해제, 다음 층은 미리 가져옴 |
| 텐서 병렬(TP) | 한 행렬을 여럿이 나눠 곱함 | 같은 입력, 가중치를 열·행으로 분할 |
| 파이프라인 병렬(PP) | 공장 컨베이어 | 층 묶음을 GPU마다, 마이크로배치를 흘림 |
| 컨텍스트 병렬(CP) | 긴 책을 장별로 | 시퀀스를 나누고 ring attention으로 K·V 교환 |
| 전문가 병렬(EP) | 전문가마다 사무실 | MoE 전문가를 GPU별로, all-to-all로 토큰 배달 |

## 2. 구조: 무엇을 어느 축으로 나누나

**그림 4-1. 논리 구조: 무엇을 어느 축으로 나누나**

```mermaid
flowchart TB
    M["1조 파라미터 모델 + 15조 토큰 + 백만 토큰 문맥"]
    M --> DP["DP(+ZeRO)<br/>배치를 나눔<br/>기울기 AllReduce"]
    M --> TP["TP(+SP)<br/>행렬 내부·헤드를 나눔<br/>블록마다 AllReduce"]
    M --> PP["PP<br/>층을 나눔<br/>활성값·기울기만 주고받음"]
    M --> CP["CP<br/>시퀀스를 나눔<br/>어텐션 안에서 K·V 교환"]
    M --> EP["EP<br/>MoE 전문가를 나눔<br/>all-to-all 배달·회수"]
```

**그림 4-2. 물리 구조: 노드 2대 × GPU 8개에 축을 놓는 예**

```mermaid
flowchart TB
    subgraph N1["노드 1 (GPU 8개)"]
        G1["GPU 0~7<br/>TP 그룹 1개"]
        NV1["NVLink · NVSwitch<br/>노드 안 수백 GB/s"]
    end
    subgraph N2["노드 2 (GPU 8개)"]
        G2["GPU 8~15<br/>TP 그룹 1개"]
        NV2["NVLink · NVSwitch"]
    end
    IB["InfiniBand · RoCE<br/>노드 사이, 노드 안보다 느림"]
    STORE[("공유 스토리지<br/>데이터 · 체크포인트")]
    G1 -->|"TP AllReduce (블록마다)"| NV1
    G2 -->|"TP AllReduce"| NV2
    G1 -->|"DP 기울기 AllReduce · PP 활성값"| IB
    G2 -->|"DP 기울기 AllReduce · PP 활성값"| IB
    G1 -->|"읽기·저장"| STORE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class G1,G2,NV1,NV2,IB proc
    class STORE store
```

다섯 축은 서로 **직교**합니다. 배치는 DP 축에선 나뉘고 TP 축에선 복제되며, 모델은 그 반대입니다. 그래서 GPU를 DP×TP×PP… 격자(device mesh)로 놓고 축마다 통신 그룹을 만듭니다(TorchTitan·Megatron·Nanotron 공통).

## 3. 동작 흐름: FSDP 한 스텝

**그림 4-3. 동작 흐름: FSDP 한 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant G as GPU i(파라미터 조각만 보관)
    participant N as 다른 GPU들
    G->>N: 1층 파라미터 all-gather
    G->>G: 1층 forward (동시에 2층 all-gather 시작 = 프리페치)
    G->>G: 1층 전체 파라미터 해제
    Note over G: 메모리에 FSDP 단위가 2개 넘게 있는 순간이 없음
    G->>G: 마지막 층부터 backward, 층마다 다시 all-gather
    G->>N: 기울기 reduce-scatter(자기 조각만 남김)
    G->>G: 자기 조각만 옵티마이저 스텝
```

## 4. 기능 한눈에

### 데이터 병렬 계열

| 단계 | 나누는 것 | 통신 | 주의 |
| --- | --- | --- | --- |
| DP | 배치 | 기울기 AllReduce. 마지막 층 기울기가 나오는 즉시 버킷 단위로 시작해 backward와 겹침 | 옵티마이저 스텝 중복, 모델이 GPU 하나에 들어가야 함 |
| ZeRO-1 | + 옵티마이저 상태 | AllReduce → reduce-scatter + all-gather(통신량 동일) | 중복 작업 제거 |
| ZeRO-2 | + 기울기 | 같음 | 쓰지 않는 기울기 조각 버리기가 구현상 번거로워 실무는 ZeRO-1을 많이 씀 |
| ZeRO-3(FSDP) | + 파라미터 | 층마다 all-gather, 프리페치로 숨김 | 너무 크게 펼치면 숨기지 못함 → HSDP(작은 원은 FSDP, 큰 원은 DP) |

강연자의 경고: **ZeRO-1로 들어가면 ZeRO-3를 쓰지 마세요.** 통신만 늘어 느려집니다. Muon처럼 전체 텐서가 필요한 옵티마이저는 파라미터를 납작하게 펴서 자르면 안 되고 텐서 단위로 나눠야 합니다(FSDP2의 `fully_shard`가 DTensor로 지원, FSDP1은 평탄화).

### 텐서 병렬의 규칙

- 행렬곱 두 개를 이어서: 첫 번째는 **열** 분할, 두 번째는 **행** 분할 → 끝에 AllReduce 한 번(forward), backward도 한 번.
- 어텐션은 **헤드 수** 축으로 나눔. hidden 차원으로 나누면 QK^T softmax 결과가 달라짐. 판별 질문: "TP를 써도 각 GPU가 TP 없이 계산한 것과 같은 활성값을 내는가?"
- TP 영역 밖(LayerNorm 등) 파라미터는 이론상 같아야 하지만 수치 오차로 벌어지므로 실무는 기울기를 AllReduce.
- **시퀀스 병렬(SP):** TP 영역 밖에서 AllReduce를 reduce-scatter(시퀀스 축 분할) + all-gather로 바꿔 활성값도 TP배 줄임. backward에선 둘이 서로 역연산이라 LayerNorm 동기화가 공짜로 해결.
- TP는 통신이 무거우므로 **노드 안(NVLink 8개, 최신은 32·72개)**에서만.

### PP·CP·EP

| 방식 | 핵심 문제 | 해법 | 언제 |
| --- | --- | --- | --- |
| PP | 앞 GPU가 일할 때 뒤 GPU가 노는 버블 | 마이크로배치 + 스케줄(AFAB → 1F1B → DeepSeek DualPipe: 양 끝에서 동시에 흘림) | 노드 간 통신이 느릴 때. 마이크로배치 활성값 저장 → 체크포인팅·CPU 오프로드 |
| CP | 긴 시퀀스 활성값 폭발 | 시퀀스 분할 + ring attention(온라인 softmax로 K·V를 돌려 받으며 갱신) | 긴 문맥 학습일 때만 |
| EP | 라우터 점수가 나와야 배달량을 앎 → CPU가 GPU를 기다림 | DeepEP(DeepSeek)·HybridEP(NVIDIA), InfiniBand GPUDirect·RDMA 필요. PP와 섞어 한 배치의 dispatch를 다른 배치의 backward와 겹침 | MoE 학습. 부하 불균형은 보조 손실 또는 라우터 편향(aux-loss-free)으로 |

병렬화 방식은 forward·backward 수학을 바꾸지 않으므로 제대로 구현했다면 스케일링 법칙·수렴은 GPU 1장과 같습니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　병렬화 방식과 GPU 수 → 장치별 작업량과 통신 비용

1. **Skydive에 요청** “이 실습에서 ‘병렬화 방식과 GPU 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 4-1. ZeRO 단계별 GPU당 메모리’입니다.
3. **결과 확인** **장치별 작업량과 통신 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ZeRO-1이 DP에 비해 통신량을 늘리지 않는 이유는?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-models/cs25/labs/env.sh
```

### LAB 4-1. ZeRO 단계별 GPU당 메모리

```bash
cs25 zero --params 70 --gpus 64
```

예상 출력:

<!-- lab: expect -->
```text
모델 70B 파라미터, GPU 64장, 활성값 제외
단계                   파라미터        기울기       옵티마이저         합계     80GB에 들어감
DP                 140.0G     140.0G      840.0G    1120.0G           아니오
ZeRO-1             140.0G     140.0G       13.1G     293.1G           아니오
ZeRO-2             140.0G       2.2G       13.1G     155.3G           아니오
ZeRO-3(FSDP)         2.2G       2.2G       13.1G      17.5G             예
ZeRO-1로 충분하면 ZeRO-3를 쓰지 마세요. 층마다 all-gather가 늘어 느려집니다.
```

혼합 정밀도 Adam 기준(파라미터 2바이트 + 기울기 2바이트 + 옵티마이저 12바이트 = 파라미터당 16바이트, ZeRO 논문 가정)입니다. 활성값은 빠져 있어 실제 필요량은 더 큽니다. `--gpus 8`로 바꾸면 ZeRO-3로도 GPU당 140GB라 80GB GPU에 들어가지 않습니다. 이때 TP·PP를 섞어야 합니다.

### LAB 4-2. AllReduce = Reduce-Scatter + All-Gather, 그리고 TP 검산

```bash
cs25 collectives
cs25 tp
```

`collectives`는 GPU 4개 흉내로 두 경로의 결과가 같음을, `tp`는 2층 MLP를 "열 분할 → 행 분할 → 합(AllReduce)"으로 나눠도 원래 결과와 차이가 0(부동소수 오차 수준)임을 보여 줍니다.

### LAB 4-3. 파이프라인 버블

```bash
cs25 bubble --pp 4 --micro 8
cs25 bubble --pp 4 --micro 32
```

버블 비율 (p−1)/(m+p−1)과 시간표를 그립니다. 마이크로배치를 늘리면 버블이 줄지만 전역 배치가 PP 크기에 맞춰 커져야 하는 이유가 보입니다.

## 6. 제약사항

| 대상 | 제약 |
| --- | --- |
| DP | 전역 배치 크기 한계(수천만 토큰). GPU를 무한히 늘릴 수 없음 |
| FSDP | 느린 네트워크에선 프리페치로도 통신을 못 숨김 |
| TP | 블록마다 통신, MLA 같은 새 어텐션에 적용하기 번거로움, 노드 밖으로 넘기면 느림 |
| PP | 고급 스케줄 구현이 어렵고 마이크로배치가 많이 필요 |
| CP | 짧은 시퀀스에선 이득 없음 |
| EP | InfiniBand가 없으면(H100 + 일반 네트워크) CPU-GPU 동기화로 학습이 느려짐 |
| LAB 4-1 | 활성값·버퍼·단편화 제외, 이론값 |

## 7. 리포 코스 연결

| 이 강연의 주제 | 이어서 볼 곳 |
| --- | --- |
| 실제 Slurm 3노드로 ring all-reduce 돌려 보기 | [분산 학습 인프라](../../../ai-mlops/distributed-training/README.md) |
| GPU 메모리·대수 계산 | [GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md) |
| 병렬화 5종 개념 정리, 온라인 softmax | [CME295 05 LLM 시스템](../../cme295/lessons/05-llm-systems.md) |
| MoE 라우팅 | [CME295 02 대규모 언어 모델](../../cme295/lessons/02-large-language-models.md) |
| GPU 사용률 관측 | [GPU 관측](../../../ai-inference/gpu-observability/README.md) |

## 8. 확인 문제

1. ZeRO-1이 DP에 비해 통신량을 늘리지 않는 이유는?
2. FSDP에서 층마다 파라미터를 모으는데도 느리지 않은 이유는?
3. 어텐션 TP를 hidden 차원이 아니라 헤드 축으로 나누는 이유는?
4. 시퀀스 병렬이 LayerNorm 기울기 동기화를 따로 하지 않아도 되는 이유는?
5. MoE 학습이 InfiniBand 없는 클러스터에서 특히 느린 이유는?

<details><summary>정답 보기</summary>

1. AllReduce를 reduce-scatter + all-gather로 쪼개 그 사이에 옵티마이저 스텝을 넣었을 뿐, 보내는 양은 같다.
2. 현재 층을 계산하는 동안 다음 층을 미리 가져와(프리페치) 통신을 계산 뒤에 숨긴다.
3. 헤드끼리는 독립이라 결과가 같지만, hidden을 나누면 Q·K 내적이 부분합이 되어 softmax가 달라진다.
4. backward에서 all-gather의 역연산이 reduce-scatter라 그 통신이 기울기를 합쳐 준다.
5. 라우터 점수가 나와야 all-to-all 버퍼 크기를 알 수 있어 CPU가 GPU를 기다린다. 이를 피하는 DeepEP 등이 InfiniBand GPUDirect를 요구한다.

</details>
