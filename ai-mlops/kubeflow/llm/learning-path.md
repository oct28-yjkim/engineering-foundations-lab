# GPT-2 × Kubeflow — 순서대로 읽고 실습하기

[전체 학습 지도](../../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

이 코스는 직접 만든 GPT 학습기의 입력·checkpoint·평가·서빙을 Kubeflow 작업으로 연결합니다. 모델 구현과 Kubernetes에서의 작업 관리가 별도 관문입니다. L00 smoke의 fingerprint는 학습된 weight가 아니므로 실제 CPU tiny 학습을 따로 완료해야 합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../learning-path.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. Kubeflow LAB 01–08 이후 L00 smoke, L01–03 모델/학습, L04 이후 구조·pipeline·운영 확장 순서입니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | L00 실행 경로: 같은 코드/config를 Job으로 실행한다 | [설명 1](README.md) |고정 원본 Lab 00 smoke를 Workspace/Job에서 비교 — [실습으로 이동](README.md) | 같은 config fingerprint와 Job 로그 | 제공 smoke + 별도 환경 |
| 02 | L01–03 모델·학습: token shift와 causal 계산으로 loss를 줄인다 | [설명 2](curriculum.md) |원 과정 구현 또는 [GPT-2 구현 코스](../../../ai-inference/vllm/gpt2/README.md)의 tiny 학습 경로 수행 — [실습으로 이동](curriculum.md) | split·mask·finite gradient·실제 checkpoint | 직접 구현 / 제공 tiny 코드 |
| 03 | L04 구조 호환: 작은 GPT와 124M GPT-2는 다르다 | [설명 3](curriculum.md) |parameter 수·BPE·weight mapping 검산 — [실습으로 이동](curriculum.md) | 124,439,808 계산·logits parity·초기화 provenance | 직접 구현 |
| 04 | L05–06 학습·pipeline: resume와 artifact 계약을 고정한다 | [설명 4](training-contract.md) |trainer CLI 구현→image→Job→KFP 순서 — [실습으로 이동](training-contract.md) | 다음 update 동치·입출력 hash·pipeline 재실행 | 직접 구현 + 별도 환경 |
| 05 | L07 이후 GPU·서빙·운영: 학습과 추론의 자원 계약이 다르다 | [설명 5](curriculum.md) |선택 GPU/DDP와 서빙 단계, 실패 후 복구 — [실습으로 이동](curriculum.md) | rank별 상태·재개 근거·동일 모델 예측 | 직접 구현 + GPU/cluster |

## 4. 어디까지 제공되는가

제공 Kubernetes smoke와 trainer 계약은 완전한 GPT-2 124M 학습기가 아닙니다. vLLM GPT-2 코스의 tiny 실제 학습/export를 재사용할 수 있지만 optimizer/RNG/data cursor resume와 Kubeflow adapter는 추가 구현해야 합니다. pretrained 비교 run과 scratch run을 분리합니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [기존 실행 검증 범위](../validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
