# GPT-2 구현 → 추론 → 배포 — 순서대로 읽고 실습하기

[전체 학습 지도](../../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

[모델 변환 전후에 무엇을 비교할까?](README.md#read)에서 로짓(logits)이 같아도 확인하지 못한 조건을 살펴보세요.

[Read the conversion example](README.md#read) to see what matching logits leave untested.

GPU가 있으면 G01에서 공개 GPT-2에 질문을 보내 서버가 어떻게 답하는지부터 확인합니다. CPU만 쓴다면 G02로 바로 가세요. 직접 만든 작은 모델을 짧은 영어 문장으로 학습하고 G03에서 Hugging Face 형식으로 변환해 점수를 비교하는 데까지 진행할 수 있습니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. G01 공개 모델 기준선→G02 CPU tiny→G03 HF export→G04 GPU vLLM→G05/G06 확장 순서입니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | G01 공개 GPT-2: 서빙 경로의 기준선을 먼저 만든다 | [설명 1](../learning-path.md) |GPU가 있으면 public GPT-2 V01–V02; 없으면 G02부터 CPU 진행 — [실습으로 이동](../labs/README.md) | model revision·completion 정답/관측 | 제공 코드 + 선택 GPU |
| 02 | G02 모델·학습: mask·잔차·weight tying을 직접 계산한다 | [설명 2](README.md) |README의 venv/테스트→train 200 steps 순서 실행 — [실습으로 이동](README.md) | causality·gradient·loss 감소·checkpoint | 제공 코드 + CPU |
| 03 | G03 export: tensor 이름과 전치가 logits를 보존해야 한다 | [설명 3](README.md) |README의 export 명령과 parity.json 확인 — [실습으로 이동](README.md) | 3개 prompt·FP32 오차·재로드 동치 | 제공 코드 + CPU |
| 04 | G04 vLLM: 같은 artifact로 실제 추론을 검증한다 | [설명 4](README.md) |tiny-hf를 serve하고 고정 prompt 비교 — [실습으로 이동](README.md) | model/tokenizer/context·실제 completion | 제공 코드 + GPU |
| 05 | G05 124M: 구조 호환과 완전한 사전학습을 구분한다 | [설명 5](../../../ai-mlops/kubeflow/llm/learning-path.md) |원 과정의 BPE·124M 설정·resume/대규모 데이터 확장 — [실습으로 이동](../../../ai-mlops/kubeflow/llm/learning-path.md) | parameter/logits·데이터 provenance·학습 예산 | 직접 구현 + 선택 GPU |
| 06 | G06 llm-d: export artifact를 backend image에 담는다 | [설명 6](../../llm-d/gpt2.md) |CPU router 기본 후 GPU/custom model 배포 절차 — [실습으로 이동](../../llm-d/gpt2.md) | image digest·router 경유 생성·rollback | 제공 코드 + GPU cluster |

## 4. 어디까지 제공되는가

기본은 2-layer tiny 모델의 CPU 실제 학습과 HF export입니다. checkpoint에 optimizer/RNG를 저장하지만 resume CLI는 없습니다. 124M 전체 사전학습, GPT-2 BPE 재현·대규모 corpus·DDP는 확장입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[기존 실행 검증 범위](../../common/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
