# 09. 추론 — 메모리 병목을 어떻게 피하나

[← 이전: 08 스케일링 법칙](08-scaling-laws.md) · [학습 순서](../learning-path.md) · [다음: 10 평가 →](10-evaluation.md)

[용어 사전](../glossary.md#09-추론) · 원 강의 Lecture 10 "Inference" (Percy Liang) · [강의 자료(실행형 코드)](https://cs336.stanford.edu/lectures/?trace=lecture_10) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV)

질문을 읽을 때는 여러 토큰을 한꺼번에 처리하지만 답을 쓸 때는 토큰을 하나씩 생성합니다. 이때 매번 가중치와 이전 계산 결과를 읽느라 느려질 수 있습니다. 읽을 양을 줄이는 방법과 한 번 읽은 값을 여러 요청에 쓰는 방법을 비교합니다.

이 강의를 마치면:

- 생성 단계의 산술 강도가 배치 크기 B 정도밖에 안 되어 메모리 병목인 이유를 계산합니다.
- Llama 2 13B의 배치별 지연·처리량·KV 캐시 메모리를 계산하고 GQA의 효과를 봅니다.
- 손실 있는 지름길(양자화·KV 축소·가지치기)과 손실 없는 지름길(추측 디코딩)을 구분합니다.
- 연속 배칭과 PagedAttention이 해결하는 문제를 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| prefill | 시험지 문제를 한 번에 읽기 | 입력 전체를 한꺼번에 처리해 첫 답변 토큰을 준비하고 KV 캐시를 만드는 단계입니다. |
| decode | 답을 한 글자씩 쓰기 | 앞서 만든 토큰과 KV 캐시를 이용해 다음 토큰을 하나씩 생성하는 단계입니다. |
| KV 캐시 | 이미 읽은 부분의 메모 | 지나간 토큰의 K, V를 저장해 다시 계산하지 않음 |
| TTFT / 토큰 지연 | 첫 글자까지 / 글자당 시간 | 사용자 체감 지표 |
| 처리량 | 공장 생산량 | 초당 생성 토큰(모든 요청 합) |
| GQA·MLA | 메모를 압축 | KV 헤드 공유(GQA), 저차원 잠재 벡터로 압축(MLA, DeepSeek) |
| 추측 디코딩 | 인턴이 초안, 선배가 한 번에 검토 | 작은 모델이 k개 제안, 큰 모델이 한 번에 검증. 분포는 정확히 유지 |
| PagedAttention | 메모리를 페이지 단위로 빌려 주기 | KV 캐시를 고정 크기 블록으로 관리해 단편화 제거(vLLM) |

## 2. 구조: 추론 서버 안

**그림 9-1. 논리 구조: 추론 서버 안**

```mermaid
flowchart LR
    Q["요청 큐"] --> SCH["스케줄러<br/>연속 배칭"]
    SCH --> PF["prefill<br/>(계산 병목)"]
    SCH --> DC["decode 스텝<br/>(메모리 병목)"]
    PF --> KV["KV 캐시 블록 풀<br/>(PagedAttention)"]
    DC <--> KV
    DC --> OUT["토큰 스트림"]
    DR["초안 모델(선택)"] -.->|"k개 제안"| DC
```

**그림 9-2. 물리 구조: 추론 서버 한 대 안**

```mermaid
flowchart TB
    CLIENT["클라이언트"]
    subgraph NODE["GPU 서버"]
        subgraph CPUP["CPU 프로세스"]
            API["HTTP 서버"]
            SCHED["스케줄러 루프"]
        end
        subgraph GPUD["GPU"]
            W[("HBM: 모델 가중치")]
            KVP[("HBM: KV 캐시 블록 풀")]
            DRAFT[("HBM: 초안 모델 (선택)")]
            SMS["SM: prefill · decode 커널"]
        end
    end
    CLIENT -->|"요청 · 토큰 스트림"| API
    API -->|"큐"| SCHED
    SCHED -->|"배치마다 커널 실행"| SMS
    SMS -->|"읽기"| W
    SMS -->|"읽기·쓰기"| KVP
    SMS -.->|"추측 제안"| DRAFT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class API,SCHED,SMS proc
    class W,KVP,DRAFT store
    class CLIENT ext
```

## 3. 동작 흐름: 추측 샘플링 한 라운드

**그림 9-3. 동작 흐름: 추측 샘플링 한 라운드**

```mermaid
sequenceDiagram
    autonumber
    participant P as 초안 모델 p(작음)
    participant Q as 목표 모델 q(큼)
    P->>P: 토큰 k개를 순서대로 샘플(빠름)
    P->>Q: k개를 한 번의 순전파로 검증(prefill처럼 병렬)
    loop i = 1..k
        Q->>Q: 확률 min(1, q(x_i)/p(x_i))로 수락
        alt 거절
            Q->>Q: 잔차 분포 max(q − p, 0)에서 다시 뽑고 라운드 종료
        end
    end
    Note over Q: 전부 수락이면 q에서 1개 더. 결과 분포는 q와 정확히 같음
```

## 4. 기능 한눈에

| 기법 | 손실 | 줄이는 것 | 비고 |
| --- | --- | --- | --- |
| GQA | 약간(구조 변경) | KV 캐시 헤드 수 | Llama 2 70B 이후 표준 |
| MLA | 약간 | KV를 저차원 잠재로 | DeepSeek V2~ |
| 국소(슬라이딩) 어텐션 | 약간 | 오래된 KV 버림 | 일부 층만 전역 |
| 층 간 KV 공유(CLA) | 약간 | 층 수만큼 KV | |
| 양자화(int8, int4, fp8) | 약간 | 가중치·KV 바이트 | AWQ: 활성값 큰 채널 보호 |
| 가지치기 + 증류 | 약간 | 파라미터 | 작은 모델로 증류(Minitron) |
| 추측 디코딩 | 없음 | 큰 모델 순전파 횟수 | 수락률 = Σ min(p, q) |
| 연속 배칭 | 없음 | GPU 유휴 | 요청이 끝나는 즉시 새 요청 투입 |
| PagedAttention | 없음 | KV 메모리 단편화 | 공유 프리픽스 복사 없이 재사용 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　배치와 KV 캐시 크기 → 응답 지연과 처리량

1. **Skydive에 요청** “이 실습에서 ‘배치와 KV 캐시 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 9-1. KV 캐시와 배치: 지연 vs 처리량’입니다.
3. **결과 확인** **응답 지연과 처리량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** prefill은 계산 병목인데 decode는 메모리 병목인 이유는?

실행기 계획 · 출력 대조 3 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원, 각 1초 이내.

### LAB 9-1. KV 캐시와 배치: 지연 vs 처리량

Llama 2 13B(40층, d 5120, 헤드 40), H100, 프롬프트+생성 1,024 토큰, 메모리 병목 가정입니다.

```bash
source ai-models/cs336/labs/env.sh
cs336 kvcache
```

예상 출력:

<!-- lab: expect -->
```text
KV헤드 40, 배치   1: 메모리   26.9 GB(들어감) | 지연    8.0 ms/토큰 | 처리량     125 토큰/s
KV헤드 40, 배치  64: 메모리   79.7 GB(들어감) | 지연   23.8 ms/토큰 | 처리량    2689 토큰/s
KV헤드 40, 배치 256: 메모리  240.8 GB(안 들어감) | 지연   71.9 ms/토큰 | 처리량    3562 토큰/s
KV헤드  8, 배치  64: 메모리   33.4 GB(들어감) | 지연   10.0 ms/토큰 | 처리량    6417 토큰/s
KV헤드  8, 배치 256: 메모리   65.6 GB(들어감) | 지연   19.6 ms/토큰 | 처리량   13068 토큰/s
```

배치 1은 가중치 26GB를 토큰 하나 만들려고 전부 읽어 GPU가 거의 놉니다. 배치를 키우면 같은 읽기를 여러 요청이 나눠 써 처리량이 오르지만 KV 캐시가 메모리를 채웁니다. GQA(KV 헤드 8)는 같은 메모리로 훨씬 큰 배치를 허용합니다.

### LAB 9-2. 추측 샘플링이 분포를 정확히 지키는지

```bash
source ai-models/cs336/labs/env.sh
cs336 specdec
```

예상 출력:

<!-- lab: expect -->
```text
목표 q = [0.6, 0.3, 0.1] | 초안 p = [0.2, 0.5, 0.3]
추측 샘플링 결과 분포 = [0.603, 0.299, 0.098] (q와 같아야 함)
수락률 0.60 (이론값 Σ min(p,q) = 0.60)
```

초안이 엉터리여도 결과 분포는 q입니다. 초안이 좋을수록 수락률이 올라 빨라질 뿐입니다.

### LAB 9-3. int8 양자화와 이상값

```bash
source ai-models/cs336/labs/env.sh
cs336 quant
```

예상 출력:

<!-- lab: expect -->
```text
텐서 전체 스케일 1개         평균 상대 오차 0.123
행마다 스케일              평균 상대 오차 0.009
bf16 32 MiB → int8 16 MiB. 이상값 하나가 스케일을 키워 나머지 정밀도를 망침 → 세밀한 스케일·AWQ
```

### LAB 9-4. 내 모델로 KV 캐시 체감

03강 LAB 3-3에서 학습한 체크포인트가 있을 때 실행합니다.

<!-- lab: skip reason="LAB 3-3 체크포인트 필요(약 15분 학습)" -->
```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a1/train.py generate --max-new 200
py ai-models/cs336/labs/a1/train.py generate --max-new 200 --no-cache
```

실측(4코어, 다른 작업 없음): 100토큰 기준 KV 캐시 531 토큰/초, 캐시 없음 195.6 토큰/초. 캐시 없이는 매 토큰 프롬프트 전체를 다시 계산하므로 생성이 길수록 격차가 커집니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| decode | 산술 강도 ≈ 배치 크기 | 배치 키우기, 하지만 KV 메모리 한도 |
| KV 캐시 | 길이 x 배치 x 층 x KV 헤드 x 헤드 차원 x 2 | GQA·MLA·양자화·페이지 관리 |
| 지연 vs 처리량 | 배치가 크면 개별 지연↑ | 서비스 목표(SLO)에 맞춰 배치 상한 |
| 양자화 | 이상값 채널에 민감 | 채널·그룹별 스케일, AWQ |
| 추측 디코딩 | 초안이 나쁘면 이득 없음, 큰 배치에선 효과↓ | 같은 계열 작은 모델, 다중 토큰 예측 헤드 |
| 구조 변경(GQA·MLA) | 학습 때 정해야 함 | 기존 모델은 재학습·업트레이닝 필요 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| GPU 사용률 낮은데 느림 | 배치 1 decode(메모리 병목) | 연속 배칭으로 배치 키우기 |
| 동시 요청 늘리면 OOM | KV 캐시 증가 | 최대 동시 시퀀스·길이 제한, KV 양자화 |
| 양자화 후 품질 급락 | 이상값 채널이 텐서 스케일 지배 | 세밀한 스케일, 이상값 보호 |
| 추측 디코딩이 오히려 느림 | 수락률 낮음, 큰 배치 | k 줄이기, 초안 교체, 끄기 |

## 8. 확인 문제

1. prefill은 계산 병목인데 decode는 메모리 병목인 이유는?
2. 배치 1에서 13B bf16 모델의 토큰당 지연 하한을 H100 대역폭으로 계산하면?
3. GQA가 KV 헤드를 40에서 8로 줄이면 KV 캐시는 몇 배 줄어드나요?
4. 추측 샘플링에서 거절 시 잔차 분포 max(q − p, 0)에서 뽑는 이유는?
5. PagedAttention이 같은 시스템 프롬프트를 쓰는 요청들에 주는 이점은?

<details><summary>정답 보기</summary>

1. prefill은 토큰 수천 개를 한 번에 행렬곱하므로 가중치 한 번 읽기에 많은 계산이 붙습니다. decode는 토큰 하나(배치 B개)를 위해 가중치·KV를 전부 읽어 강도가 B 정도입니다.
2. 약 26GB ÷ 3.35TB/s ≈ 7.8ms(LAB 출력 8.0ms).
3. 5배(40/8).
4. 수락 단계에서 이미 min(p, q)만큼의 확률이 배분되었으므로, 모자란 부분(q가 p보다 큰 곳)을 채워야 전체가 정확히 q가 됩니다.
5. 공통 프리픽스의 KV 블록을 복사하지 않고 여러 요청이 공유해 메모리와 prefill 계산을 아낍니다.

</details>
