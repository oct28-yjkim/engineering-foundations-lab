# DL 시스템 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 텐서 연산은 하드웨어에서 어떻게 실행될까?

**How does a tensor operation reach the hardware?**

**해설 / Reading**　기초 / Basic

배열의 모든 수에 2를 곱하고 1을 더합니다. 두 연산을 따로 실행하면 중간 배열을 저장했다가 다시 읽을 수 있습니다.

Double every value in an array and add one. Separate operations may write an intermediate array and read it back.

두 계산을 한 번에 처리하는 연산 융합은 이 이동을 줄일 수 있습니다. 결과 오차부터 확인한 뒤 실행 시간을 비교하세요.

Operator fusion can reduce that traffic. Check numerical agreement before comparing runtime.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

같은 연산의 구현을 바꿔 값의 일치와 실행 비용을 따로 비교한다.

Compare two implementations for accuracy and execution cost.

[과제 자료 / Exercise material](lessons/07-hardware-acceleration.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

강의 문서는 모두 같은 순서로 되어 있습니다. 앞 강의에서 만든 부품(Tensor·Op, Module, strides)을 뒤 강의가 계속 다시 쓰므로 00부터 순서대로 읽는 것을 권합니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결 (다이어그램) |
| 3 | 동작 흐름 | 한 학습 단계·한 연산이 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 설계 선택과 이유, 강의 속 실측 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 문제 해결 | 증상별 원인·처방 |
| 8 | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비 (한 번만)

Ubuntu·Amazon Linux 공용 bash, python3와 numpy만 필요합니다. 비용은 0원입니다. 저장소 루트에서:

```bash
source ai-mlops/dl-systems/labs/env.sh
dls list
python3 ai-mlops/dl-systems/labs/gradcheck.py | tail -1
```

마지막 줄이 `통과 20/20`이면 준비 끝입니다.

## 3. 진행 순서

| 주 | 강의 | 시간(영상 + LAB) | 끝났다는 기준 |
| --- | --- | --- | --- |
| 1 | [00 개요](lessons/00-overview.md) | 약 1.5시간 | needle-mini의 층(autograd·nn·배열 백엔드)을 그림으로 설명 |
| 1 | [01 ML 복습](lessons/01-ml-refresher.md) | 약 2.5시간 | 소프트맥스 회귀 기울기 식을 쓰고 학습률 효과를 설명 |
| 1 | [02 신경망과 역전파](lessons/02-neural-nets-backprop.md) | 약 3시간 | 2층망 역전파를 행렬 크기까지 맞춰 유도 |
| 2 | [03 자동미분](lessons/03-automatic-differentiation.md) | 약 2시간 | adjoint 표를 손으로 채우고 그래프 확장을 설명 |
| 2 | [04 자동미분 구현](lessons/04-autodiff-implementation.md) | 약 2.5시간 | 그래프 누수를 재현하고 `.data`·detach로 막기 |
| 2 | [05 최적화와 초기화](lessons/05-mlp-optimization-init.md) | 약 2.5시간 | Adam 갱신식, Kaiming 2/n이 필요한 이유 |
| 3 | [06 NN 라이브러리와 정규화](lessons/06-nn-library-normalization.md) | 약 4.5시간 | Module·Optimizer 설계, BatchNorm train/eval 차이 |
| 3 | [07 하드웨어 가속](lessons/07-hardware-acceleration.md) | 약 3.5시간 | strides로 transpose·broadcast 표현, 타일링 읽기 수 계산 |
| 4 | [08 합성곱 신경망](lessons/08-convolutional-networks.md) | 약 3.5시간 | im2col 구현, 역방향 = 뒤집은 필터 |
| 4 | [09 RNN과 LSTM](lessons/09-rnn-lstm.md) | 약 3시간 | 기울기 소멸 측정, 잘린 BPTT에서 detach 위치 |
| 5 | [10 트랜스포머와 어텐션](lessons/10-transformers.md) | 약 3시간 | 셀프 어텐션·마스크·멀티헤드 reshape를 numpy로 |
| 5 | [11 대규모 모델 학습](lessons/11-large-scale-training.md) | 약 2시간 | 체크포인팅 메모리 O(√N), 7B 학습 상태 112GB 계산 |
| 6 | [12 생성 모델(GAN)](lessons/12-generative-adversarial-networks.md) | 약 2.5시간 | G·D 번갈아 업데이트와 detach, non-saturating 손실 |
| 6 | [13 사전학습 모델 맞춤과 배포](lessons/13-customize-deploy.md) | 약 2.5시간 | LoRA 파라미터 계산, 추론 엔진·ML 컴파일 단계 |

원 과제를 직접 풀고 싶다면 [dlsyscourse GitHub](https://github.com/dlsyscourse)의 hw0~hw4를 각각 01·02강, 03·04강, 05·06강, 07강, 08~10강 뒤에 붙이면 됩니다. 이 코스의 needle-mini 코드와 비교하며 읽으면 빈칸 채우기가 수월합니다.

## 4. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 모두 실행하고 예상 출력과 비교합니다(약 1분).

```bash
python3 scripts/lab_run.py ai-mlops/dl-systems
```

## 5. 다음 단계

- 실제 여러 노드 분산 학습: [분산 학습 인프라](../distributed-training/README.md)
- 트랜스포머·LLM 심화: [CME295](../../ai-models/cme295/README.md)
- 서빙 엔진: [AI 추론](../../ai-inference/README.md)
