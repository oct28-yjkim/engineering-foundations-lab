# CS25 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 서로 다른 모델 구조는 어느 가정에서 유리할까?

**Which assumptions make one model architecture a better fit?**

**해설 / Reading**　응용 / Applied

짧은 입력에서 한 번에 많은 문장을 처리하는 실험과 긴 문장에서 한 토큰씩 생성하는 실험은 병목이 다릅니다.

Batching short inputs and generating a long sequence one token at a time stress different parts of a system.

강연에서 ‘더 빠르다’는 말을 들으면 입력 길이와 비교 기준을 적으세요. 두 조건 중 하나를 바꿔도 결론이 유지되는지가 다음 질문입니다.

When a talk claims a speedup, write down the sequence length and baseline. Ask whether it survives a change in either one.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

강연의 주장 한 가지를 골라 출처와 관찰 가능한 반례를 짝짓는다.

Pair a claim from the talk with its source and a test that could disprove it.

[과제 자료 / Exercise material](lessons/08-native-multimodal.md) · [원리 더 읽기 / Further reading](lessons/03-ssm-vs-transformers.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

CS25는 매주 다른 외부 연구자가 와서 자기 연구를 발표하는 세미나라 과제가 없습니다. 그래서 강연 9편을 각각 같은 틀로 요약하고, 끝에 **이 저장소의 어느 코스로 이어지는지** 연결표를 붙였습니다. 강연끼리는 독립적이라 관심 있는 것부터 봐도 되지만, 아래 순서가 개념이 쌓이는 방향입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결 (다이어그램) |
| 3 | 동작 흐름 | 한 요청·한 학습 단계가 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 강연의 실험 결과와 설계 선택 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 리포 코스 연결 | 이 저장소에서 이어서 볼 코스 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비 (한 번만)

Ubuntu·Amazon Linux 공용 bash, python3만 필요합니다. 저장소 루트에서:

```bash
source ai-models/cs25/labs/env.sh
cs25 list
```

## 3. 진행 순서

강연 영상은 58~82분입니다. 시간은 영상 + 문서 + LAB 기준입니다.

| 주 | 강연 | 시간 | 끝났다는 기준 |
| --- | --- | --- | --- |
| 1 | [01 트랜스포머 개요](lessons/01-overview-of-transformers.md) | 약 2시간 | 환각을 세 요소로 정의하고 계획 오류와 구분 |
| 1 | [02 JEPA와 세계 모델](lessons/02-jepa-world-models.md) | 약 2시간 | 붕괴 원인과 방지법 4가지, 잠재 공간 계획 |
| 1 | [03 SSM과 트랜스포머](lessons/03-ssm-vs-transformers.md) | 약 2시간 | 데이터베이스 vs 뇌 비유로 장단점 설명, 하이브리드 비율 |
| 2 | [04 수천 GPU 학습](lessons/04-ultra-scale-training.md) | 약 3시간 | ZeRO 단계별 메모리 계산, TP 분할 규칙, 5가지 병렬화 선택 |
| 2 | [05 사전학습의 미래](lessons/05-future-of-pretraining.md) | 약 2시간 | 2단계 혼합 설계, RLP 보상 계산 |
| 2 | [06 파라미터와 문맥의 일반화](lessons/06-generalization-parameters-context.md) | 약 2시간 | 역전의 저주와 세 가지 다리의 비용 비교 |
| 3 | [07 과학·의학 AI 에이전트](lessons/07-collaborative-ai-agents.md) | 약 2시간 | Co-Scientist 루프와 토론 토너먼트 |
| 3 | [08 네이티브 멀티모달](lessons/08-native-multimodal.md) | 약 2시간 | Chameleon·Transfusion·MoT 비교 |
| 3 | [09 트랜스포머 서빙](lessons/09-serving-transformers.md) | 약 3시간 | 워크로드 정의, 복제본 벤치마크, 최적화 순서 |

빠르게 실무와 연결하고 싶다면 04 → 09 → 03(학습·서빙 인프라) 또는 06 → 07(에이전트) 순서도 좋습니다.

## 4. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/cs25            # 전체 강의
python3 scripts/lab_run.py ai-models/cs25 05         # 05 강의만
python3 scripts/lab_run.py ai-models/cs25 --fill 05  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## 5. 다음 단계

- 기초가 흔들리면: [CME295 트랜스포머·LLM](../cme295/README.md)
- 논문 재현: [LLM 논문 실험](../llm-paper-lab/README.md)
- 학습 인프라: [분산 학습 인프라](../../ai-mlops/distributed-training/README.md)
- 서빙 실습: [AI 추론](../../ai-inference/README.md)
