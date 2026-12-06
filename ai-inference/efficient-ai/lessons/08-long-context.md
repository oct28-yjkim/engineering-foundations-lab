# 08. 장문맥 LLM — 다 기억하지 않고 길게 쓰기

[← 07 사후학습과 PEFT](07-post-training.md) · [학습 순서](../learning-path.md) · [다음: 09 ViT와 디퓨전 가속 →](09-vision-diffusion.md)

[용어 사전](../glossary.md#08-장문맥-llm) · 원 강의 [Lecture 15 - Long-Context LLM](https://www.youtube.com/watch?v=q0WQyW1inqk) (65분)

**한 줄 요약:** 긴 문맥의 비용은 어텐션 O(N²)와 길이에 비례하는 KV 캐시입니다. 해법은 네 갈래입니다. **확장**(RoPE 보간, LongLoRA), **평가**(NIAH, LongBench), **골라 보기**(StreamingLLM의 sink + 창, DuoAttention의 헤드 분리, Quest의 쿼리 인지 페이지 선택), **구조 교체**(Mamba·하이브리드). 그리고 "유창하게 말한다"와 "중간의 증거를 찾는다"는 다른 능력입니다.

이 강의를 마치면:

- 창(window) 어텐션이 처음 토큰이 빠지는 순간 무너지는 이유(attention sink)를 설명합니다.
- StreamingLLM에서 위치 ID를 캐시 안 순서로 다시 매기는 이유를 설명합니다.
- DuoAttention·Quest·LServe가 각각 무엇을 버리고 무엇을 지키는지 비교합니다.
- LAB으로 dense·창·sink+창·재계산의 품질과 시간을 비교하고, 작은 모델에서 sink가 생기지 않은 결과를 해석합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 위치 보간(PI) | 눈금을 촘촘하게 | 위치를 r로 나눠 같은 각도 범위에 더 긴 문맥을 넣음 |
| LongLoRA | 문맥 늘리기 연습 | 학습 때만 이동(shifted) 희소 어텐션 + LoRA(+정규화·임베딩) |
| Lost in the middle | 책 가운데를 흘려 읽음 | 정보가 앞·끝이면 잘 찾고 가운데면 못 찾는 U자 곡선 |
| NIAH | 건초 더미 속 바늘 | 문맥 길이 × 삽입 깊이 격자로 검색 성공 여부 표시 |
| attention sink | 남는 관심을 버리는 곳 | 의미와 무관하게 첫 토큰들이 큰 어텐션을 받는 현상 |
| StreamingLLM | 머리말 + 최근 페이지만 | sink 토큰 몇 개 + 최근 창만 KV에 유지 |
| retrieval head | 찾아보기 담당 | 먼 토큰을 정확히 찾는 헤드. 전체 KV 필요 |
| streaming head | 최근 대화 담당 | sink + 최근 창으로 충분한 헤드 |
| SSM(Mamba) | 요약 노트 하나 | 고정 크기 상태를 입력에 따라 갱신(선형 시간) |

## 2. 구조: KV를 어떻게 남기나

**그림 8-1. 논리 구조: KV를 어떻게 남기나**

```mermaid
flowchart TB
    D["Dense: 전부 유지<br/>메모리 O(T), 학습 길이 넘으면 붕괴"]
    W["Window: 최근 L개<br/>메모리 일정, 첫 토큰 퇴출 순간 붕괴"]
    S["StreamingLLM: sink 4 + 최근 L<br/>메모리 일정, 안정"]
    DU["DuoAttention: retrieval head는 전체<br/>streaming head는 sink + 창"]
    Q["Quest: 전체 유지, 쿼리마다<br/>min/max 상한으로 페이지 top-k만 읽음"]
    D --> W --> S --> DU
    D --> Q
```

**그림 8-2. 물리 구조: StreamingLLM의 고정 크기 KV 버퍼**

```mermaid
flowchart LR
    NEW["새 토큰의 K·V"] --> RING
    subgraph BUF["KV 캐시 (크기 고정 = sink 4 + L)"]
        SINK[("sink 슬롯 0~3<br/>처음 토큰, 계속 유지")]
        RING[("최근 창 L칸<br/>원형 버퍼")]
    end
    RING -- "넘치면 가장 오래된 창 토큰 퇴출" --> OUT["버림"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class NEW proc
    class SINK,RING store
    class OUT ext
```

## 3. 동작 흐름: StreamingLLM으로 토큰 하나 처리

**그림 8-3. 동작 흐름: StreamingLLM으로 토큰 하나 처리**

```mermaid
sequenceDiagram
    autonumber
    participant X as 새 토큰
    participant C as KV 캐시 [sink 0~3 | 최근 창]
    participant A as 어텐션
    X->>C: 회전하지 않은 K, V를 끝에 추가
    C->>C: 창이 넘치면 sink 바로 뒤(가장 오래된 창 토큰) 퇴출
    C->>A: 캐시 안 순서로 위치 0, 1, 2, ... 를 다시 매겨 RoPE 적용
    A-->>X: 다음 토큰
    Note over C,A: 원래 위치(예 6, 7, 8)를 쓰면 sink(0~3)와의 간격이 학습 때 못 본 크기로 벌어짐
```

## 4. 기능 한눈에

### 확장과 평가

- RoPE는 상대 위치라 보간이 쉽습니다(PI: 2K → 32K). LongLoRA는 7B를 8GPU 1노드에서 32K로 확장했습니다(기존엔 100~1만 GPU급). 헤드 절반은 그룹 단위, 나머지 절반은 그룹 절반만큼 이동시켜 층을 거치며 그룹 간 정보가 섞이게 합니다. LoRA만으로는 rank를 키워도 부족했고, 정규화·임베딩 층을 함께 열자 rank 2~8로도 전체 미세조정에 근접했습니다. 학습용 기법이라 추론은 full attention입니다.
- NIAH는 합성 스트레스 테스트, LongBench는 실제 과제 21개(QA·요약·few-shot·코드, 영·중, 평균 13K+ 토큰)입니다.

### attention sink

softmax는 합이 1이라, 볼 데가 없는 쿼리도 확률을 어딘가에 버려야 합니다. 인과 마스크에서 첫 위치는 모든 토큰에게 보이므로 쓰레기통이 됩니다. 첫 토큰을 줄바꿈 4개로 바꿔도 퍼플렉시티가 회복되어 **내용이 아니라 위치**가 중요함이 확인됐습니다. sink 4개가 좋은 절충이고, 사전학습 때 전용 학습형 sink 토큰 1개를 두면 1개로 충분합니다. 디퓨전 트랜스포머(배경), BERT([SEP])에서도 관찰됩니다.

### DuoAttention·Quest·LServe

| 방법 | 핵심 | 강의 수치 |
| --- | --- | --- |
| DuoAttention | 헤드별 게이트 α를 증류로 학습(32층×32헤드면 스칼라 약 1,000개, 몇 GPU시간)해 retrieval/streaming 분류 | A100 1장 330만 토큰, MHA 메모리 2배↓·디코딩 2배↑, GQA 60%↓·1.5배↑ |
| Quest | 페이지별 key의 원소별 min/max로 중요도 상한 → top 페이지만 정확 계산 | NIAH에서 약 1% 예산으로 거의 완벽 |
| LServe | prefill·decode를 블록 희소로 통일. 물리 페이지 64토큰, 논리 페이지 16토큰 점수의 max로 선택, 연속 쿼리는 선택 재사용 | 큰 페이지의 효율 + 작은 페이지의 정확도 |

### Mamba와 하이브리드

h_t = A·h_{t−1} + B·x_t, y_t = C·h_t. Mamba는 A·B·C를 입력에 따라 바꿔(선택성) 무엇을 기억·잊을지 고르고, 병렬 스캔(prefix sum처럼)으로 학습을 병렬화합니다. Jamba는 트랜스포머·Mamba 층을 섞고 MoE를 더해 80GB GPU 1장에서 256K 문맥을 처리합니다. 어텐션은 정밀 검색, SSM은 메모리·처리량 담당입니다.

## 5. LAB (복사해 실행)

```bash
source ai-inference/efficient-ai/labs/env.sh
```

### LAB 8-1. 학습 길이를 넘겨 흘려보내기

00강 모델(학습 문맥 256)에 검증 텍스트 1,200바이트를 한 토큰씩 넣습니다. 앞 256토큰과 그 뒤의 bpb를 따로 봅니다.

```bash
eff stream
```

예상 출력:

<!-- lab: expect -->
```text
검증 텍스트 1200바이트를 한 토큰씩 흘려보냄. 학습 문맥 256, 캐시 창 64
방식                               앞 256토큰      그 뒤      시간   (bpb, 낮을수록 좋음)
  전체 캐시(dense, 자르지 않음)             1.744    4.452   19.1s
  창만(window attention)             1.754    1.789    2.1s
  싱크 4 + 창(StreamingLLM)           1.753    1.784    2.0s
  창 재계산(sliding recompute)         1.752    1.785    3.2s
```

- dense는 앞 256토큰까지는 정상인데 학습 길이를 넘자 4점대로 붕괴합니다(본 적 없는 위치).
- 창 64·sink+창·재계산은 모두 위치를 0~63 안에 유지해 안정적입니다.
- 재계산이 가장 정확하지만 토큰마다 창 전체를 다시 prefill해서 가장 느립니다.

### LAB 8-2. 창을 줄이면

```bash
eff stream --window 32 --sinks 1
```

예상 출력:

<!-- lab: expect -->
```text
검증 텍스트 1200바이트를 한 토큰씩 흘려보냄. 학습 문맥 256, 캐시 창 32
방식                               앞 256토큰      그 뒤      시간   (bpb, 낮을수록 좋음)
  전체 캐시(dense, 자르지 않음)             1.744    4.452    6.1s
  창만(window attention)             1.790    1.809    1.9s
  싱크 1 + 창(StreamingLLM)           1.773    1.799   22.7s
  창 재계산(sliding recompute)         1.778    1.803   12.3s
```

창이 작아지면 차이가 드러납니다. sink 1개 + 창이 창만 쓸 때보다 낫고, 재계산과 비슷합니다.

### LAB 8-3. 이 모델에 sink가 있나

쿼리 위치 32~255가 각 키에 주는 평균 어텐션을 층별로 잽니다.

```bash
eff sink
```

예상 출력:

<!-- lab: expect -->
```text
쿼리 위치 32..255이 각 키에 주는 평균 어텐션(헤드 평균). 고르게 나눈다면 한 토큰 몫 ≈ 0.009
   층     첫 토큰(BOS)     2~4번째     자기 자신     BOS 최대 헤드
   0         0.025     0.004     0.033         0.038
   1         0.000     0.000     0.080         0.001
   2         0.002     0.001     0.082         0.004
   3         0.001     0.001     0.161         0.001
```

결과를 정직하게 읽으면, **이 작은 모델에는 뚜렷한 attention sink가 생기지 않았습니다.** 첫 토큰(BOS) 몫이 고른 분배(약 0.009)와 비슷하거나 작고, 1층부터는 자기 자신에게 몰립니다. sink는 큰 모델·긴 학습에서 나타나는 현상이라 85만 파라미터·1,200스텝에서는 재현되지 않았습니다. 그래서 LAB 8-1에서 창만 써도 붕괴하지 않았습니다. 실제 LLM(Llama 등)에서는 같은 실험에서 첫 토큰 몫이 수십 %까지 올라가고, 창만 쓰면 퍼플렉시티가 폭발합니다(강의 그래프).

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| StreamingLLM | 무한 메모리가 아님 | 창 밖으로 퇴출된 증거는 못 찾음(검색 정확도 결국 0) |
| 창 재계산 | 토큰마다 창 전체 prefill | 품질은 좋지만 느림 |
| DuoAttention | 헤드 분류용 짧은 증류 필요 | 모델마다 한 번(몇 GPU시간) |
| Quest | KV 전체를 GPU에 둠 | 메모리는 줄지 않고 읽기(대역폭)만 줄어듦 |
| 페이지 단위 선택 | 페이지가 크면 중요 신호가 평균에 묻힘 | LServe의 계층 페이징 |
| Mamba | 고정 크기 상태 | 정밀 검색 약함 → 하이브리드 |
| LAB 8-3 | 작은 모델이라 sink 미출현 | 현상 자체는 실제 LLM으로 확인 |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 학습 길이 넘으면 출력이 깨짐 | 위치 일반화 실패 | RoPE 보간·장문맥 미세조정, 스트리밍이면 sink + 창 |
| 창 어텐션인데 갑자기 품질 붕괴 | 첫 토큰(sink) 퇴출 | 앞 토큰 4개를 항상 유지 |
| sink를 지켰는데도 깨짐 | 원래 위치 ID 사용 | 캐시 안 순서로 위치 재부여 |
| 긴 문서 가운데 내용을 무시 | lost in the middle | 중요한 정보를 앞·끝에, 검색으로 관련 부분만 |
| NIAH는 통과하는데 실제 과제는 못함 | 합성 테스트의 한계 | LongBench 같은 실제 과제로 평가 |

## 8. 확인 문제

1. sink 토큰을 첫 토큰 대신 줄바꿈 4개로 바꿔도 성능이 회복된다는 실험이 말해 주는 것은?
2. StreamingLLM에서 sink 0~3, 창에 원래 위치 100~102인 토큰이 있으면 RoPE 위치는 무엇으로 매기나요?
3. DuoAttention이 streaming head로 분류한 헤드의 KV 메모리는 문맥 길이에 따라 어떻게 변하나요?
4. Quest가 퇴출 방식(H2O 등)보다 정확한 이유를 "A는 B" 예로 설명해 보세요.
5. LAB 8-1에서 창 64인데도 dense보다 시간이 짧은 이유는?

<details><summary>정답 보기</summary>

1. sink 역할은 내용이 아니라 "모든 토큰이 볼 수 있는 첫 위치"라는 위치가 결정함.
2. 0, 1, 2, 3, 4, 5, 6(캐시 안 순서).
3. 일정함(sink + 창 크기). 길이가 늘어도 커지지 않음.
4. 지금은 안 중요해 보여도 나중 쿼리("A는?")가 오면 B가 중요해짐. 퇴출하면 되돌릴 수 없지만 Quest는 전체를 두고 쿼리마다 고름.
5. 어텐션할 키가 최대 68개로 고정이라 길이가 길어져도 스텝당 계산이 늘지 않음.

</details>
