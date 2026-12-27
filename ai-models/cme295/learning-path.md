# CME295 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 문장 속 단어가 어떤 정보에 주목할까?

**Which context can a word use?**

**해설 / Reading**　기초 / Basic

‘은행에 돈을 맡겼다’와 ‘은행 열매를 주웠다’에서 같은 단어의 뜻은 주변 표현이 결정합니다. 모델은 주의 집중 기법으로 여러 위치의 정보를 섞습니다.

In English, a river bank and a savings bank share a word. Korean has a similar ambiguity with a bank and a ginkgo. Attention mixes information from different positions.

다음 단어를 예측하는 시점에는 뒤에 올 단서를 아직 볼 수 없습니다. 어떤 위치가 가려졌는지도 해석의 일부입니다.

A next-token predictor cannot use later clues at that position. Check which positions the attention mask hides.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

평가 단위와 입력 예를 고정해 모델 비교가 가능한 조건을 정한다.

Fix the input set and scoring unit before comparing models.

[과제 자료 / Exercise material](lessons/07-llm-evaluation.md) · [원리 더 읽기 / Further reading](lessons/01-transformers.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

강의는 원 강의 순서를 그대로 따릅니다. 앞 강의의 개념(어텐션, KV 캐시, 정책 경사)을 뒤에서 계속 다시 쓰므로 01부터 순서대로 읽는 것을 권합니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결 (다이어그램) |
| 3 | 동작 흐름 | 한 요청·한 학습 단계가 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 설계 선택과 이유 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 문제 해결 | 증상별 원인·처방 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비 (한 번만)

Ubuntu·Amazon Linux 공용 bash, python3만 필요합니다. 저장소 루트에서:

```bash
source ai-models/cme295/labs/env.sh
cme list
```

## 3. 진행 순서

| 주 | 강의 | 시간(영상 + LAB) | 끝났다는 기준 |
| --- | --- | --- | --- |
| 1 | [01 트랜스포머](lessons/01-transformers.md) | 약 3시간 | 어텐션 가중치를 손으로 계산하고 마스크 의미를 설명 |
| 1 | [02 대규모 언어 모델](lessons/02-large-language-models.md) | 약 3시간 | RoPE가 상대 위치만 남기는 이유, 온도·top-p 효과 |
| 2 | [03 LLM 학습](lessons/03-llm-training.md) | 약 3시간 | 사전학습 → SFT → 선호 학습 단계별 데이터·손실 |
| 2 | [04 LLM과 강화학습](lessons/04-rl-with-llms.md) | 약 3시간 | GRPO 이득 계산, KL 항의 역할 |
| 3 | [05 LLM 시스템](lessons/05-llm-systems.md) | 약 3시간 | KV 캐시 크기 계산, 루프라인으로 병목 판정 |
| 3 | [06 AI 에이전트](lessons/06-ai-agents.md) | 약 3시간 | RAG 2단계, 도구 정의 점검 |
| 4 | [07 LLM 평가](lessons/07-llm-evaluation.md) | 약 3시간 | kappa·pass@k 계산, 판사 편향 완화 |
| 4 | [08 디퓨전 LLM](lessons/08-diffusion-llms.md) | 약 3시간 | 마스크드 디퓨전 학습·추론 절차, 리마스킹 이유 |

## 4. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/cme295            # 전체 강의
python3 scripts/lab_run.py ai-models/cme295 05         # 05 강의만
python3 scripts/lab_run.py ai-models/cme295 --fill 05  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## 5. 다음 단계

- 논문 재현: [LLM 논문 실험](../llm-paper-lab/README.md)
- 서빙 실습: [AI 추론](../../ai-inference/README.md)
