# LLM 논문 실험 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md) · [논문 목록](papers.md)

강의별로 처음 나오는 용어를 모았습니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다. 자세한 비유는 각 강의의 "1. 쉬운 말로 먼저" 표에 있습니다.

## 01 Transformer와 스케일링

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 어텐션 | attention | Query와 Key의 내적으로 가중치를 만들어 Value를 가중 평균 | [01](lessons/01-transformers-scaling.md) |
| 인과 마스크 | causal mask | 뒤 위치의 Key를 softmax 전에 −∞로 지움 | [01](lessons/01-transformers-scaling.md) |
| 패딩 마스크 | padding mask | 길이 맞춤용 패딩 Key 열을 제외 | [01](lessons/01-transformers-scaling.md) |
| 안정화 softmax | stable softmax | 최댓값을 빼고 지수를 계산해 오버플로를 막음 | [01](lessons/01-transformers-scaling.md) |
| in-context learning | in-context learning | 가중치 변경 없이 프롬프트 예시로 과제 수행 | [01](lessons/01-transformers-scaling.md) |
| 오염 | contamination | 평가 문제가 사전 학습 데이터에 이미 있음 | [01](lessons/01-transformers-scaling.md) |
| 계산 예산 | compute budget | 학습 총 FLOPs. 근사 `C ≈ 6ND` | [01](lessons/01-transformers-scaling.md) |
| IsoFLOP | IsoFLOP | 같은 예산에서 N·D를 바꿔 손실 비교 | [01](lessons/01-transformers-scaling.md) |

## 02 적응과 정렬

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 미세 조정 | fine-tuning | 사전 학습 모델을 과제 데이터로 더 학습 | [02](lessons/02-adaptation-alignment.md) |
| LoRA | Low-Rank Adaptation | 얼린 가중치에 저랭크 `B·A`만 더해 학습 | [02](lessons/02-adaptation-alignment.md) |
| 병합 | merge | `W0 + (α/r)BA`를 한 행렬로 합쳐 추론 지연 없앰 | [02](lessons/02-adaptation-alignment.md) |
| 양자화 | quantization | 가중치를 적은 비트로 저장 | [02](lessons/02-adaptation-alignment.md) |
| NF4 | NormalFloat 4-bit | 정규분포 분위수에 맞춘 4비트 데이터 타입 | [02](lessons/02-adaptation-alignment.md) |
| 이중 양자화 | double quantization | 양자화 상수를 다시 양자화(0.5 → 0.127비트) | [02](lessons/02-adaptation-alignment.md) |
| 페이지드 옵티마이저 | paged optimizer | GPU 메모리 부족 시 옵티마이저 상태를 CPU RAM으로 이동 | [02](lessons/02-adaptation-alignment.md) |
| SFT | supervised fine-tuning | 시범 답변으로 다음 토큰 예측 학습 | [02](lessons/02-adaptation-alignment.md) |
| 보상 모델 | reward model | 선호쌍에서 선호된 답에 높은 점수를 주도록 학습 | [02](lessons/02-adaptation-alignment.md) |
| 기준 모델 | reference model | KL·DPO 비율의 기준이 되는 고정 모델 | [02](lessons/02-adaptation-alignment.md) |
| DPO | Direct Preference Optimization | 보상 모델 없이 정책/기준 로그 확률 비로 선호 학습 | [02](lessons/02-adaptation-alignment.md) |
| 보상 악용 | reward hacking | 보상은 오르는데 실제 목표는 나빠짐 | [02](lessons/02-adaptation-alignment.md) |

## 03 효율적 추론

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| HBM | high bandwidth memory | GPU의 큰 메인 메모리 | [03](lessons/03-efficient-inference.md) |
| SRAM | on-chip SRAM | SM마다 있는 작고 빠른 메모리 | [03](lessons/03-efficient-inference.md) |
| 타일링 | tiling | 행렬을 SRAM 크기 블록으로 나눠 계산 | [03](lessons/03-efficient-inference.md) |
| online softmax | online softmax | 블록 통계(m, l, u)를 합쳐 전체 softmax 계산 | [03](lessons/03-efficient-inference.md) |
| KV 캐시 | KV cache | 디코딩 중 이미 계산한 Key·Value 저장 | [03](lessons/03-efficient-inference.md) |
| GQA | grouped-query attention | 여러 Query 헤드가 KV 헤드를 공유 | [03](lessons/03-efficient-inference.md) |
| 블록 테이블 | block table | 논리 KV 블록 → 물리 블록 매핑 | [03](lessons/03-efficient-inference.md) |
| copy-on-write | copy-on-write | 공유 블록에 쓰기 전 복사 | [03](lessons/03-efficient-inference.md) |
| 추측 디코딩 | speculative decoding | 작은 모델 초안을 큰 모델이 한 번에 검증 | [03](lessons/03-efficient-inference.md) |
| 채택률 | acceptance rate | `α = Σ min(p, q)` | [03](lessons/03-efficient-inference.md) |
| 잔여 분포 | residual distribution | 거부 후 다시 뽑는 `max(0, p − q)` 정규화 분포 | [03](lessons/03-efficient-inference.md) |
| TTFT | time to first token | 요청부터 첫 토큰까지 지연 시간 | [03](lessons/03-efficient-inference.md) |
| 굿풋 | goodput | SLO를 만족한 요청만 센 처리량 | [03](lessons/03-efficient-inference.md) |

## 04 검색과 문맥

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| RAG | retrieval-augmented generation | 검색 문서를 생성 입력에 넣어 답하기 | [04](lessons/04-retrieval-context.md) |
| 듀얼 인코더 | dual encoder | 질문·문단을 따로 벡터화해 내적으로 점수 | [04](lessons/04-retrieval-context.md) |
| 배치 내 음성 예제 | in-batch negatives | 같은 배치의 다른 정답을 음성 예제로 재사용 | [04](lessons/04-retrieval-context.md) |
| 하드 네거티브 | hard negative | 단어는 겹치지만 정답이 아닌 문단 | [04](lessons/04-retrieval-context.md) |
| Recall@k | Recall@k | 상위 k개에 든 관련 문서 비율 | [04](lessons/04-retrieval-context.md) |
| MRR | mean reciprocal rank | 첫 관련 문서 순위 역수의 평균 | [04](lessons/04-retrieval-context.md) |
| NDCG | normalized discounted cumulative gain | 등급·순위를 함께 본 순위 지표 | [04](lessons/04-retrieval-context.md) |
| ANN | approximate nearest neighbor | 근사 최근접 이웃 검색 | [04](lessons/04-retrieval-context.md) |
| 권한 사전 필터 | permission prefilter | 순위 전에 요청자 권한으로 후보를 거름 | [04](lessons/04-retrieval-context.md) |
| 위치 효과 | position effect | 근거가 중간에 있으면 덜 쓰이는 현상 | [04](lessons/04-retrieval-context.md) |
| 묶음 비교 | paired comparison | 같은 질문의 조건만 바꾼 결과를 한 묶음으로 비교 | [04](lessons/04-retrieval-context.md) |

## 05 추론 전략과 에이전트

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Chain-of-Thought | Chain-of-Thought | 풀이 예시를 프롬프트에 넣기 | [05](lessons/05-reasoning-agents.md) |
| Self-Consistency | Self-Consistency | 여러 답을 샘플링해 다수결 | [05](lessons/05-reasoning-agents.md) |
| 유보 | abstain | 동률·근거 없음에서 답을 내지 않음 | [05](lessons/05-reasoning-agents.md) |
| ReAct | ReAct | 설명·행동·관측을 번갈아 하는 루프 | [05](lessons/05-reasoning-agents.md) |
| 도구 실행기 | tool executor | 요청을 검증하고 허용된 도구만 실행 | [05](lessons/05-reasoning-agents.md) |
| 허용 목록 | allowlist | 실행해도 되는 도구·연산 목록 | [05](lessons/05-reasoning-agents.md) |
| 실행 원장 | execution ledger | 실제 실행 기록. 모델 주장과 따로 | [05](lessons/05-reasoning-agents.md) |
| 멱등 키 | idempotency key | 재시도해도 효과가 한 번만 나게 하는 식별자 | [05](lessons/05-reasoning-agents.md) |
| Toolformer | Toolformer | 손실을 줄인 도구 호출만 학습 데이터로 남김 | [05](lessons/05-reasoning-agents.md) |

## 06 평가 설계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 시나리오 | scenario | 사용 사례·데이터·언어 조합 | [06](lessons/06-evaluation.md) |
| 검증 가능한 지시 | verifiable instruction | 프로그램으로 판정 가능한 지시 | [06](lessons/06-evaluation.md) |
| 지시 단위 정확도 | instruction-level accuracy | 지켜진 지시 비율 | [06](lessons/06-evaluation.md) |
| 프롬프트 단위 정확도 | prompt-level accuracy | 모든 지시를 지킨 프롬프트 비율 | [06](lessons/06-evaluation.md) |
| reference-free | reference-free | 모범 답안 없이 재는 근사 지표 | [06](lessons/06-evaluation.md) |
| 충실성 | faithfulness | 답의 주장이 근거로 뒷받침되는 정도 | [06](lessons/06-evaluation.md) |
| 부트스트랩 | bootstrap | 복원 추출로 신뢰구간 추정 | [06](lessons/06-evaluation.md) |
| LLM 판정자 | LLM judge | 다른 모델로 답을 채점 | [06](lessons/06-evaluation.md) |
| 변이 테스트 | mutation testing | 평가기에 버그를 넣어 테스트가 잡는지 확인 | [06](lessons/06-evaluation.md) |

## 07 최소 재현과 캡스톤

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 증거 수준 | evidence level | READ · TOY · SCALED-DOWN · PAPER-REPRODUCTION | [07](lessons/07-research-capstone.md) |
| 오라클 | oracle | 구현과 독립인 기대값 | [07](lessons/07-research-capstone.md) |
| 변이 | mutation | 일부러 넣은 버그 | [07](lessons/07-research-capstone.md) |
| 반증 조건 | falsification criterion | 가설을 기각할 기준을 미리 적은 것 | [07](lessons/07-research-capstone.md) |
| 사전 등록 | pre-registration | 주 지표·비교·중단 조건을 실행 전에 고정 | [07](lessons/07-research-capstone.md) |
| 매니페스트 | manifest | 소스 해시·버전·데이터 해시·seed 목록 | [07](lessons/07-research-capstone.md) |
