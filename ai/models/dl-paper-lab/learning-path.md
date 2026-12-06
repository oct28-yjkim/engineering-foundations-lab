# DL 논문 실험 — 순서대로 읽고 실습하기

[전체 학습 지도](../../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

딥러닝에서는 특징을 만드는 층의 parameter도 loss의 gradient로 학습합니다. forward의 중간값에서 backward와 optimizer update로 이어지는 계산을 먼저 검산하고 convolution·sequence·language model로 확장합니다. 작은 모델도 실제 parameter를 갱신하지만 원논문 규모의 재현은 별도입니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../paper-labs-environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. backprop→optimization→convolution→sequence를 해당 강의와 함께 실행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 역전파·최적화: graph의 gradient와 optimizer 상태가 다르다 | [설명 1](lessons/01-backprop-optimization.md) |backprop와 optimization 실행 (M01–03) — [실습으로 이동](labs/README.md) | 유한차분·XOR loss·update와 상태 비교 | 제공 코드 + 수기 |
| 02 | convolution·정규화: 공유 parameter와 평가 모드를 이해한다 | [설명 2](lessons/02-convolution-regularization.md) |convolution 실행, dropout/BatchNorm/residual은 강의 확장 (M04–06) — [실습으로 이동](labs/README.md) | 공유 필터 gradient·손실과 경계 | 제공 코드 + 직접 구현 |
| 03 | sequence·attention: 시간에 걸친 공유와 생성 입력을 구분한다 | [설명 3](lessons/03-sequence-attention.md) |sequence RNN 실행, LSTM/encoder-decoder는 별도 구현 (M07–08) — [실습으로 이동](labs/README.md) | teacher forcing/생성 차이·gradient·loss | 제공 코드 + 직접 구현 |
| 04 | 언어모델 연결: 다음 token 분포와 생성 품질은 다르다 | [설명 4](lessons/04-language-model-bridge.md) |token shift·NLL/PPL 계산과 Transformer shape 추적 (M09–10) — [실습으로 이동](lessons/04-language-model-bridge.md) | loss 분모·causal 조건·LLM 진입 설명 | 수기 + 직접 구현 |

## 4. 어디까지 제공되는가

표준 라이브러리의 작은 autograd/MLP/공유 필터/RNN 학습입니다. 완전한 CNN/LSTM/Transformer·원본 데이터셋 성능은 별도입니다. 다음은 LLM 논문 과정 또는 tiny GPT 직접 구현입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [기존 실행 검증 범위](../paper-labs-validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: LLM 논문](../llm-paper-lab/learning-path.md) · [직접 학습: tiny GPT](../../inference/vllm/gpt2/learning-path.md)
