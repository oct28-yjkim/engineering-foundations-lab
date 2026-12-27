# LLM 논문 실험 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 규모가 달라진 두 모델을 어떻게 공정하게 비교할까?

**How can we compare models of different sizes fairly?**

**해설 / Reading**　응용 / Applied

큰 모델이 더 높은 점수를 받았지만 학습 문서도 두 배라면 규모의 효과만 따로 알기 어렵습니다.

The larger model scored higher but also saw twice as much data. The score alone cannot isolate the effect of model size.

같은 데이터로 비교하는 실험과 같은 계산 예산으로 비교하는 실험은 서로 다른 질문에 답합니다. 고정한 항목을 결과 옆에 쓰세요.

Equal data and equal compute answer different questions. Report what you kept fixed alongside the result.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

논문 주장 하나에 대조군과 반례를 정해 재현 가능한 결론만 적는다.

Test one paper claim against a control and a counterexample.

[과제 자료 / Exercise material](lessons/07-research-capstone.md) · [원리 더 읽기 / Further reading](lessons/01-transformers-scaling.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

LLM 논문 과정은 attention·적응 학습·추론 효율·검색·추론 제어·평가를 논문의 주장과 작은 반례로 연결합니다. CPU LAB은 식과 계약을 검산하는 모형이며 대형 모델 학습 결과가 아닙니다. 실제 모델 실험은 각 강의의 GPU/API 확장 조건에서 시작합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 각 강의의 `## 5. LAB`이 `lab.py`(실험 6개)와 `paper_checks.py`(보조 계산 14개)를 강의 순서대로 실행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | Transformer·scaling: causal 계산과 학습 예산을 구별한다 | [설명 1](lessons/01-transformers-scaling.md) |LAB 1-1 attention, 1-2 Chinchilla 최적점 (M01–02) — [실습으로 이동](lessons/01-transformers-scaling.md#5-lab) | prefix 불변과 미래 누출 반례, IsoFLOP U자 | 제공 모형 |
| 02 | 적응·alignment: 저랭크 수정과 선호 목적함수를 나눈다 | [설명 2](lessons/02-adaptation-alignment.md) |LAB 2-1 lora, 2-2 QLoRA 저장량, 2-3 보상 악용, 2-4 dpo (M03–05) — [실습으로 이동](lessons/02-adaptation-alignment.md#5-lab) | merged 동치·0.127비트·log(2) 기준 | 제공 모형 + 직접 구현/GPU |
| 03 | 추론 효율: 계산량·KV 용량·실측 시간을 구분한다 | [설명 3](lessons/03-efficient-inference.md) |LAB 3-1 online softmax, 3-2 kv-cache, 3-3 블록 할당, 3-4 추측 디코딩 (M06–07) — [실습으로 이동](lessons/03-efficient-inference.md#5-lab) | 블록 합성 = dense, 채택 + 잔여 = p | 제공 모형 + 별도 환경 |
| 04 | 검색·context: 후보 회수와 생성 사용 능력이 다르다 | [설명 4](lessons/04-retrieval-context.md) |LAB 4-1 retrieval, 4-2 RAG 주변화, 4-3 위치 묶음 fixture (M08–09) — [실습으로 이동](lessons/04-retrieval-context.md#5-lab) | Recall/MRR/NDCG, 0.09 vs 0.25 | 제공 모형 + 직접 구현 |
| 05 | reasoning·agent: 표본 집계와 도구 학습을 분리한다 | [설명 5](lessons/05-reasoning-agents.md) |LAB 5-1 다수결, 5-2 도구 실행기, 5-3 Toolformer 필터 (M10–11) — [실습으로 이동](lessons/05-reasoning-agents.md#5-lab) | 동률 유보·허용 목록 거부·손실 필터 | 제공 모형 + 모델/API |
| 06 | 평가: 평균 차이와 신뢰할 수 있는 개선은 다르다 | [설명 6](lessons/06-evaluation.md) |LAB 6-1 evaluation, 6-2 checker·변이 (M12) — [실습으로 이동](lessons/06-evaluation.md#5-lab) | paired delta 1/6·누출 반례·변이 검출 | 제공 모형 + 직접 구현 |
| 07 | 연구: 논문의 한 주장만 검증 가능하게 좁힌다 | [설명 7](lessons/07-research-capstone.md) |LAB 7-1 변이 검출, 7-2 매니페스트 (M13–14) — [실습으로 이동](lessons/07-research-capstone.md#5-lab) | 기대한 검사의 실패→복구, 재현 해시 | 제공 모형 + 직접 구현 |

## 4. 어디까지 제공되는가

6개 CPU 모형을 제공합니다. LoRA/DPO 실제 fine-tuning, FlashAttention kernel, 대형 RAG/agent, HELM/IFEval/RAGAS benchmark는 별도 구현/환경입니다. 실제 tiny GPT 학습은 vLLM GPT-2 코스로 연결합니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[실제 추론 엔진: vLLM](../../ai-inference/vllm/learning-path.md)
