# 03. 효율적 추론 딥다이브 — 메모리 이동, KV 캐시 블록, 분포를 지키는 초안

[← 02 적응과 정렬](02-adaptation-alignment.md) · [학습 순서](../learning-path.md) · [다음: 04 검색과 문맥 →](04-retrieval-context.md)

[용어 사전](../glossary.md#03-효율적-추론) · 원문 [P08 FlashAttention](https://arxiv.org/html/2205.14135v2) · [P09 PagedAttention(vLLM)](https://arxiv.org/html/2309.06180v1) · [P10 Speculative Decoding](https://arxiv.org/html/2211.17192v2)

여러 사람이 동시에 질문할 때 GPU는 계산뿐 아니라 중간값을 옮기고 대화마다 메모리를 배정하는 데도 시간을 씁니다. FlashAttention이 데이터 이동을, PagedAttention이 메모리 낭비를 줄이는 원리를 살펴봅니다. 작은 모델이 쓴 초안을 큰 모델이 검증하는 방법도 비교합니다.

모듈: M06 FlashAttention·PagedAttention(11–12주) · M07 추측 디코딩(13–14주)

이 강의를 마치면:

- 블록별 통계 `(m, l, u)`를 합쳐 전체 softmax와 같은 결과를 내는 online softmax를 계산합니다.
- KV 캐시 크기를 `2 × 층 × 토큰 × KV 헤드 × 헤드 차원 × 바이트`로 계산하고 MHA·GQA 차이를 설명합니다.
- 블록 할당이 최대 길이 예약보다 낭비가 적은 이유와 copy-on-write 참조 수 변화를 따라갑니다.
- 추측 디코딩의 채택 + 잔여(residual) 분포가 target 분포와 같음을 정확히 계산하고, 틀린 구현을 반례로 보입니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| HBM | 창고 | GPU의 큰 메인 메모리(A100은 40–80GB, 1.5–2.0TB/s) |
| SRAM | 작업대 | SM마다 있는 작은 온칩 메모리(A100은 SM당 192KB, 약 19TB/s) |
| IO 인식(IO-aware) | 창고 왕복 줄이기 | 계산량보다 HBM 읽기·쓰기 횟수를 줄이도록 알고리즘을 설계 |
| 타일링(tiling) | 큰 표를 작업대 크기로 자르기 | Q·K·V를 블록으로 나눠 SRAM에 올려 계산 |
| online softmax | 중간 합계만 들고 다니기 | 블록마다 최댓값 m·지수합 l·가중합 u를 갱신해 전체 softmax를 계산 |
| 재계산(recomputation) | 메모 대신 다시 계산 | 역전파 때 어텐션 행렬을 저장하지 않고 다시 계산 |
| KV 캐시 | 앞 토큰의 메모 | 디코딩 중 이미 계산한 Key·Value를 저장해 다시 쓰는 것 |
| GQA·MQA | 질문자는 많고 사서는 적게 | 여러 Query 헤드가 KV 헤드를 공유해 KV 캐시를 줄임 |
| KV 블록 | 페이지 | 토큰 b개분 KV를 담는 고정 크기 메모리 조각 |
| 블록 테이블 | 페이지 테이블 | 시퀀스의 논리 블록 번호 → 물리 블록 번호 매핑 |
| copy-on-write | 같이 보다가 쓸 때만 복사 | 공유 블록에 쓰기 전 참조 수가 2 이상이면 사본을 만듦 |
| 추측 디코딩 | 인턴 초안 + 선임 검토 | 작은 draft 모델이 g개 토큰을 제안, 큰 target 모델이 한 번에 검증 |
| 채택률 α | 초안 통과율 | `α = Σ min(p, q)`. p = target, q = draft 분포 |
| 잔여 분포(residual) | 거부 후 다시 고르는 목록 | `max(0, p − q)`를 정규화한 분포 |
| TTFT·ITL | 첫 글자까지·글자 사이 시간 | 첫 토큰 지연 시간, 토큰 사이 지연 시간 |
| 굿풋(goodput) | 기준을 지킨 처리량 | 지연 시간·정확성 SLO를 만족한 요청만 센 처리량 |

## 2. 구조

**그림 3-1. 물리 구조: GPU 서빙 프로세스의 메모리 배치(A100 기준)**

```mermaid
flowchart TB
    CLIENT["클라이언트<br/>HTTP 요청"]
    subgraph HOST["서빙 서버"]
        SCHED["서빙 프로세스<br/>스케줄러·블록 관리자"]
        subgraph GPU["GPU (A100)"]
            subgraph SM["SM × 108"]
                SRAM[("SRAM<br/>SM당 192KB, 약 19TB/s")]
                CORE["텐서 코어<br/>어텐션 타일 계산"]
            end
            subgraph HBM["HBM 40–80GB, 1.5–2.0TB/s"]
                WEIGHT[("모델 가중치")]
                POOL[("KV 블록 풀<br/>물리 블록 0..N")]
            end
        end
    end
    CLIENT -->|"프롬프트"| SCHED
    SCHED -.->|"블록 할당·해제"| POOL
    SCHED -->|"커널 실행"| CORE
    WEIGHT -->|"읽기"| CORE
    POOL -->|"Q·K·V 타일 적재"| SRAM
    SRAM -->|"타일 계산"| CORE
    CORE -->|"출력·새 KV 쓰기"| POOL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CORE proc
    class SRAM,WEIGHT,POOL store
    class SCHED ctrl
    class CLIENT ext
```

**그림 3-2. 논리 구조: 시퀀스의 논리 KV 블록과 물리 블록 매핑**

```mermaid
flowchart LR
    SA["시퀀스 A<br/>토큰 40개"] -->|"논리 블록 0·1·2"| TA["블록 테이블 A<br/>0→7, 1→1, 2→3"]
    SB["시퀀스 B (A에서 fork)"] -->|"논리 블록 0·1·2"| TB2["블록 테이블 B<br/>0→7, 1→1, 2→5"]
    TA -->|"매핑"| P7[("물리 블록 7<br/>참조 수 2")]
    TA -->|"매핑"| P1[("물리 블록 1<br/>참조 수 2")]
    TA -->|"매핑"| P3[("물리 블록 3<br/>참조 수 1")]
    TB2 -->|"공유"| P7
    TB2 -->|"공유"| P1
    TB2 -->|"쓰기 전에 복사"| P5[("물리 블록 5<br/>참조 수 1")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SA,SB proc
    class TA,TB2 ctrl
    class P7,P1,P3,P5 store
```

| 구성 요소 | 하는 일 | 숫자·식 |
| --- | --- | --- |
| HBM | 가중치·KV 캐시 저장 | 표준 어텐션의 HBM 접근 `Θ(Nd + N²)` |
| SRAM | 타일 계산 공간 | FlashAttention의 HBM 접근 `Θ(N²d²/M)`, M = SRAM 크기 |
| KV 캐시 | 디코딩 중 K·V 재사용 | `2 × L × T × H_kv × d_head × 바이트`(시퀀스 합). OPT-13B는 토큰당 800KiB |
| 블록 관리자 | 물리 블록 대여·반납, 참조 수 | 블록 크기는 설정값(vLLM 현재 기본 64토큰, [CacheConfig 문서](https://docs.vllm.ai/en/stable/api/vllm/config/cache/) 2026-12 확인) |
| 블록 테이블 | 논리 → 물리 매핑 | 물리 블록은 연속일 필요 없음 |
| draft·target 모델 | 초안 생성·검증 | 같은 토크나이저·어휘여야 확률을 나눌 수 있음 |

PagedAttention 논문은 기존 시스템에서 KV 캐시 메모리의 20.4–38.2%만 실제 토큰 상태를 담았다고 측정했고(나머지는 예약·단편화 낭비), vLLM이 같은 지연 시간에서 처리량을 2–4배 높였다고 보고했습니다. 추측 디코딩 논문은 T5-XXL에서 출력이 같은 채로 2–3배 빨라졌다고 보고했습니다. 모두 각 논문의 하드웨어·기준 구현 조건입니다.

## 3. 동작 흐름

<a id="m06"></a>

### 3-1. FlashAttention의 타일 루프

**그림 3-3. 동작 흐름: Query 블록 하나를 Key 블록 단위로 계산**

```mermaid
sequenceDiagram
    autonumber
    participant H as HBM
    participant S as SRAM (작업대)
    participant C as 텐서 코어
    H->>S: Query 블록 적재, m = −∞, l = 0, u = 0
    loop Key·Value 블록마다
        H->>S: K_j, V_j 블록 적재
        S->>C: 점수 블록 s = Q·K_jᵀ/√d (마스크 적용)
        C-->>S: 블록 최댓값 m_j, 지수합 l_j, 가중합 u_j
        S->>S: m' = max(m, m_j), l·u를 exp(m − m')로 다시 맞춰 더함
    end
    S->>H: 출력 = u / l 한 번만 쓰기
    Note over H,S: N×N 점수 행렬을 HBM에 쓰지 않음, 역전파에서 다시 계산
```

합치는 식(두 블록):

```text
m = max(m_1, m_2)
l = exp(m_1 − m)·l_1 + exp(m_2 − m)·l_2
u = exp(m_1 − m)·u_1 + exp(m_2 − m)·u_2
출력 = u / l
```

- 블록별 softmax 출력을 그냥 더하면 틀립니다. 각 블록의 분모가 다르기 때문입니다(LAB 3-1의 대조군).
- 마스크로 블록 전체가 빠지면 `(m, l, u) = (−∞, 0, 0)`이 항등원입니다. `exp(−∞ − m)`을 0으로 처리해야 `nan`이 안 납니다.
- "정확(exact)"은 어텐션을 근사하지 않는다는 뜻이지, 연산 순서까지 같아 비트 단위로 같다는 뜻은 아닙니다.

### 3-2. KV 블록의 수명

**그림 3-4. 상태 변화: 물리 KV 블록 하나의 수명**

```mermaid
stateDiagram-v2
    state "비어 있음" as FREE
    state "사용 중 (참조 1)" as OWNED
    state "공유 (참조 2 이상)" as SHARED
    [*] --> FREE: 풀 생성
    FREE --> OWNED: 할당
    OWNED --> SHARED: fork·접두사 공유
    SHARED --> OWNED: 한쪽이 복사해 감 (copy-on-write)
    SHARED --> OWNED: 한쪽 시퀀스 종료
    OWNED --> FREE: 시퀀스 종료·취소 (참조 0)
```

- 시퀀스 길이 T, 블록 크기 b이면 블록 수는 `ceil(T/b)`이고 낭비는 마지막 블록의 빈칸(b 미만)뿐입니다.
- 공유 블록을 그대로 수정하면 다른 요청의 KV가 오염됩니다. 쓰기 전에 참조 수를 보고 복사합니다.
- 반납한 블록을 다시 줄 때 이전 요청의 값이 보이지 않는지(격리)도 검사 대상입니다.

<a id="m07"></a>

### 3-3. 추측 디코딩 한 라운드

**그림 3-5. 동작 흐름: draft 토큰 g개를 target이 검증**

```mermaid
sequenceDiagram
    autonumber
    participant D as draft 모델 (작음, q)
    participant T as target 모델 (큼, p)
    participant V as 검증기
    participant U as 사용자 스트림
    D->>D: 토큰 g개를 차례로 샘플링
    D->>T: 접두사 + 초안 g개
    T-->>V: 위치 g+1개의 분포 p (병렬 1회)
    loop 초안 토큰 i = 1..g
        V->>V: 확률 min(1, p(x)/q(x))로 채택
        alt 거부
            V->>V: max(0, p − q) 정규화 분포에서 다시 뽑고 라운드 종료
        end
    end
    V->>V: 전부 채택이면 target에서 1개 더
    V-->>U: 확정된 토큰만 출력 (거부된 초안은 미출력)
    Note over D,T: 거부 위치 뒤의 draft·target KV는 되돌림
```

- 기대 생성 토큰 수는 `(1 − α^(g+1)) / (1 − α)`입니다(채택이 독립·동일 확률이라는 가정, P10 식 1). α=0.6이면 g=3에서 2.18개, g=8에서도 2.48개로 금방 포화합니다.
- 채택률이 높아도 draft가 느리면 손해입니다. 비용은 `g × draft 1스텝 + target 검증 1회 + 샘플링·캐시 오버헤드`로 나눠 봅니다.
- temperature·top-p를 쓰면 **변환 후** p와 q로 계산해야 보존 증명이 성립합니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 식·명령 |
| --- | --- | --- |
| online softmax | 블록 통계 합성 | `paper_checks.py online-softmax` |
| KV 캐시 장부 | MHA·GQA·길이별 바이트 | `lab.py --lab kv-cache` |
| 블록 할당·CoW | 낭비·참조 수 | `paper_checks.py paged` |
| 추측 디코딩 검증 | 채택 + 잔여 = p | `paper_checks.py speculative` |
| 측정 언어 | TTFT·ITL·전체 지연·처리량·굿풋·메모리 | 아래 표 |

| 측정값 | 기록할 경계 | 흔한 혼동 |
| --- | --- | --- |
| TTFT | 요청 접수 → 첫 토큰, 큐 대기 포함 여부 | prefill 커널 시간과 같다고 봄 |
| ITL | 디코딩 중 토큰 사이 시간 분포 | 전체 지연 ÷ 토큰 수 평균과 섞음 |
| 처리량 | 측정 구간에 완료된 요청·출력 토큰 | 보낸 요청량과 완료량을 섞음 |
| 굿풋 | 미리 정한 SLO를 만족한 처리량 | SLO 위반까지 성공으로 셈 |
| 메모리 | 가중치·KV·활성값·할당자 예약을 따로 | KV 이론값을 프로세스 최대 VRAM으로 보고 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　점수를 나누어 처리하는 순서 → 일괄 계산과의 오차 및 저장량

1. **Skydive에 요청** “이 실습에서 ‘점수를 나누어 처리하는 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 3-1. online softmax 합성과 틀린 구현’입니다.
3. **결과 확인** **일괄 계산과의 오차 및 저장량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** Query 헤드 32개, KV 헤드 8개인 모델의 KV 캐시는 MHA(KV 헤드 32개)의 몇 배인가요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비: 저장소 루트, Python 3.10 이상, 설치 없음, 비용 $0. GPU 커널·vLLM 서버는 실행하지 않고 식과 불변식만 확인합니다.

### LAB 3-1. online softmax 합성과 틀린 구현

Query 1개, Key 5개를 블록 `[0,1]`과 `[2,3,4]`로 나눠 통계를 합치고 dense softmax와 비교합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py online-softmax
```

예상 출력:

<!-- lab: expect -->
```text
블록1: m=9.0 l=1.000912   블록2: m=30.0 l=1.606531
합친 통계: m=30.0 l=1.606531
dense softmax 출력   = [1.979675, 0.887703]
online 합성 출력     = [1.979675, 0.887703]
블록별 softmax를 더함 = [1.980586, 1.886792]  최대 오차 0.999  ← 틀린 구현
블록1 전체가 마스크(m=-inf, l=0)일 때 오차 0.0e+00
PASS: 통계(m, l, u) 합성 = dense, 블록별 softmax 합은 틀림
```

- 블록1의 최댓값(9)이 블록2(30)보다 훨씬 작아 `exp(9 − 30)`으로 다시 맞추면 거의 0이 됩니다. 그래서 합친 l이 블록2의 l과 같게 보입니다.
- 직접 해 보기: `cmd_online_softmax()`의 점수를 `[2, 9, 1, 3, 2.5]`처럼 비슷하게 바꾸면 두 블록이 모두 기여하는 경우를 볼 수 있습니다.

### LAB 3-2. KV 캐시 장부: MHA와 GQA

32층, 배치 2, 8192토큰, Query 헤드 32, 헤드 차원 128, 2바이트에서 KV 헤드 32(MHA)와 8(GQA)을 비교합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/lab.py --lab kv-cache
```

예상 출력(판정 줄만 비교):

<!-- lab: expect -->
```text
"lab": "kv-cache",
"status": "PASS",
"K and V factor of two"
"MHA/GQA head ratio"
"linear token scaling"
```

- `mha_payload_GiB` 8.0, `gqa_payload_GiB` 2.0: KV 헤드가 4분의 1이면 캐시도 4분의 1입니다. Query 헤드 수는 식에 들어가지 않습니다.
- 길이를 절반(4096)으로 줄이면 `half_sequence_gqa_bytes`가 정확히 절반입니다(토큰 수에 선형).
- 이 값은 논리 KV 양입니다. 가중치·활성값·블록 단편화·텐서 병렬 분할은 들어 있지 않습니다.

### LAB 3-3. 블록 할당과 copy-on-write

OPT-13B의 토큰당 KV를 계산하고, 길이가 다른 시퀀스 4개를 블록 16토큰 단위로 할당할 때와 최대 길이 2048을 미리 예약할 때를 비교합니다. 마지막에 40토큰 프롬프트를 두 샘플이 공유하다 한쪽이 쓰는 과정을 따라갑니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py paged
```

예상 출력:

<!-- lab: expect -->
```text
OPT-13B 토큰 1개의 KV = 2 x 40 x 5120 x 2 B = 819,200 B = 800 KiB
        37       3              11          2011
      1000      63               8          1048
낭비 비율: 블록 할당 0.5%  /  최대 길이 예약 56.1%
  fork     B 블록표=[0, 1, 2] 참조수=[2, 2, 2]
  B append 마지막 블록 2→3 복사, A=[0, 1, 2] B=[0, 1, 3]
           참조수 {0: 2, 1: 2, 2: 1, 3: 1}
PASS: 낭비는 마지막 블록에만, 공유 블록은 쓰기 전에 복사
```

- 800KiB는 PagedAttention 논문 본문의 수치와 같습니다(2 × hidden 5120 × 40층 × FP16). 2048토큰 요청 하나면 1.6GB입니다.
- 블록 크기를 키우면 마지막 블록 낭비가 늘고, 줄이면 블록 테이블과 커널 오버헤드가 늘어납니다.

### LAB 3-4. 추측 디코딩의 분포 보존

target `p = [0.6, 0.3, 0.1]`, draft `q = [0.2, 0.5, 0.3]`에서 최종 분포를 정확히 계산하고, 거부 시 p에서 다시 뽑는 틀린 구현과 몬테카를로 빈도(seed 고정)를 비교합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py speculative
```

예상 출력:

<!-- lab: expect -->
```text
채택 확률 alpha = sum min(p,q) = 0.6, 거부 확률 = 0.4
올바른 구현 최종 분포 = [0.60, 0.30, 0.10]
거부 시 p에서 다시 뽑기 = [0.44, 0.42, 0.14]  ← p와 다름
몬테카를로 200,000회 빈도 = [0.599, 0.301, 0.100]
  draft 길이 g=3: 2.176
  draft 길이 g=8: 2.475
PASS: 채택 + 정규화한 residual = p, 틀린 재샘플링은 분포를 바꿈
```

- 채택 질량 `min(p, q) = [0.2, 0.3, 0.1]`, 잔여 `[0.4, 0, 0]` → 정규화 `[1, 0, 0]`. `0.4 × [1, 0, 0]`을 더하면 정확히 p입니다.
- p = q이면 거부 확률이 0이라 잔여를 0으로 나누는 코드가 실행되면 안 됩니다(스크립트가 검사).
- 몬테카를로 허용 오차(±0.0045)는 표본 수로 미리 정했습니다. seed 하나에서 우연히 맞은 것을 증명으로 쓰지 않으려는 것입니다.

### 확장 과제(선택, GPU)

| 실험 | 바꿀 것 | 유지할 것 | 추가 검증 |
| --- | --- | --- | --- |
| 어텐션 커널 | dense 기준 vs Flash 커널 | dtype, shape, 마스크, 드롭아웃 | 순전파·역전파 오차, 실제 커널 디스패치 |
| 서빙 메모리 | 할당자·블록 정책 | 모델, 부하, 메모리 예산 | KV 최대치, 단편화, 취소 후 반납 |
| 배치 스케줄러 | 배치 정책 | 커널·할당자, 요청 도착 기록 | 큐 대기, 공정성, 꼬리 지연 |
| 추측 디코딩 | draft 길이·크기 하나씩 | target, 프롬프트, 출력 한도, 샘플링 | 채택 기록, 지연 분포, 거부 후 KV 되돌림 |

커널 측정은 GPU 동기화·워밍업을 정의하고, 서빙은 동시성 고정(closed-loop)과 도착률 고정(open-loop)을 구분해 p50/p95/p99를 기록합니다. 정확성·메모리 격리가 실패하면 성능이 좋아도 불합격입니다.

통과 기준: softmax 합성의 정확성, KV 장부의 단위, 논리·물리 블록의 차이, 채택 + 잔여 = p를 독립 계산으로 보이고 틀린 구현 대조군을 잡아냅니다. 제출물은 메모리 장부, online softmax 반례, 블록 이벤트 기록과 불변식, 추측 디코딩 비용 분해입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| CPU 실행 시간으로 FlashAttention 속도를 말할 수 없음 | 이득은 HBM↔SRAM 이동 감소에서 나옴 | 속도는 실제 GPU에서 동기화·워밍업을 정해 측정 |
| FlashAttention도 연산량은 O(N²) | 모든 쌍을 계산하는 것은 같음 | "선형 어텐션"과 구분해서 설명 |
| 페이징은 KV 논리량을 줄이지 않음 | 낭비(예약·단편화)만 줄임 | 논리량은 GQA·양자화·길이로 줄임 |
| 블록 크기는 맞교환 | 크면 마지막 블록 낭비, 작으면 테이블·커널 오버헤드 | 설정값과 낭비율을 함께 기록 |
| 접두사 공유는 보안 경계가 아님 | 문자열이 같다고 같은 테넌트가 아님 | 캐시 키에 토큰 ID·모델/어댑터 revision·테넌트 포함 |
| 채택률 ≠ 속도 향상 | draft 비용·검증 비용·캐시 되돌림이 있음 | 비용을 항목별로 나눠 측정 |
| 같은 seed가 같은 문자열을 보장하지 않음 | 추측 디코딩은 난수 소비 순서가 다름 | greedy 모드의 정확 일치와 확률적 분포 검사를 분리 |
| draft·target 토크나이저가 다르면 불가 | 다른 토큰 공간의 확률은 나눌 수 없음 | 어휘·특수 토큰·챗 템플릿 호환을 먼저 확인 |
| 거부된 초안을 먼저 스트리밍하면 안 됨 | 사용자가 취소될 토큰을 봄 | 확정된 토큰만 출력 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 타일 합성 결과에 `nan` | 빈 블록의 `exp(−∞ − (−∞))` | 항등원 처리(`paper_checks.py online-softmax` 마지막 줄) |
| 블록 합성 결과가 dense와 다름 | 블록별 softmax를 그대로 더함 | m으로 다시 맞춰 l·u를 합치는지 |
| KV 메모리가 계산보다 훨씬 큼 | 할당자 예약, 단편화, 가중치·활성값 포함 | 항목별 메모리, `lab.py --lab kv-cache` 이론값과 비교 |
| 병렬 샘플 하나가 다른 샘플 출력을 바꿈 | 공유 블록을 복사 없이 수정 | 쓰기 전 참조 수 검사(`paper_checks.py paged`) |
| 추측 디코딩 출력 분포가 target과 다름 | 거부 시 p에서 다시 뽑음, 변환 전 분포 사용 | `paper_checks.py speculative`의 틀린 구현 줄과 비교 |
| 추측 디코딩이 더 느림 | draft가 크거나 g가 너무 큼, 채택률 낮음 | `(1 − α^(g+1))/(1 − α)`와 실제 draft·검증 시간 비교 |
| 처리량은 올랐는데 사용자는 느리다고 함 | 꼬리 지연·TTFT 악화 | p95/p99 TTFT·ITL을 따로 |

## 확인 문제

1. FlashAttention이 "근사 없이" 빨라지는 이유를 HBM과 SRAM으로 설명하세요.
2. Query 헤드 32개, KV 헤드 8개인 모델의 KV 캐시는 MHA(KV 헤드 32개)의 몇 배인가요?
3. 시퀀스 길이 1000, 블록 16토큰이면 블록 몇 개가 필요하고 낭비는 몇 토큰인가요?
4. 추측 디코딩에서 거부되면 p에서 다시 뽑는 구현이 틀린 이유를 LAB 3-4 숫자로 설명하세요.

<details><summary>답 보기</summary>

1. 계산은 그대로 하되 N×N 점수 행렬을 HBM에 쓰고 읽지 않습니다. 타일을 SRAM에 올려 블록 통계(m, l, u)로 softmax를 합치고, 역전파는 다시 계산합니다. HBM 접근이 `Θ(Nd + N²)`에서 `Θ(N²d²/M)`으로 줄어듭니다.
2. 4분의 1입니다. KV 캐시는 KV 헤드 수에 비례하고 Query 헤드 수와 무관합니다.
3. `ceil(1000/16) = 63`블록, `63 × 16 − 1000 = 8`토큰입니다.
4. 이미 채택 단계에서 `min(p, q)`만큼 질량이 나갔는데 거부 시 p를 그대로 더하면 q가 큰 토큰(b, c)에 질량이 더 붙습니다. 결과가 `[0.44, 0.42, 0.14]`로 p와 다릅니다. 잔여 `max(0, p − q)`를 정규화해야 정확히 p가 됩니다.

</details>

---

[← 02 적응과 정렬](02-adaptation-alignment.md) · [학습 순서](../learning-path.md) · [다음: 04 검색과 문맥 →](04-retrieval-context.md)
