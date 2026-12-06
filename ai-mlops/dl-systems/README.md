# CMU 10-414/714 — 딥러닝 시스템 (DL 시스템)

[전체 지도](../../STUDY_GUIDE.md) › [MLOps](../README.md) › DL 시스템

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 14개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

CMU **10-414/714 Deep Learning Systems: Algorithms and Implementation**(Zico Kolter·Tianqi Chen) 2022년 공개 강의를 한국어로 다시 엮은 코스입니다. PyTorch 같은 프레임워크를 "쓰는 법"이 아니라 **안에서 무슨 일이 일어나는지**를 다룹니다. 자동미분, 모듈·옵티마이저 추상화, strides와 GPU 커널, 합성곱·RNN·트랜스포머 구현, 대규모 학습의 메모리와 병렬화, 배포까지 순서대로 갑니다.

- 원 강의: [dlsyscourse.org](https://dlsyscourse.org/) 2022 공개판 YouTube 영상. 강의마다 문서 상단에 원 영상 링크가 있고, 정리는 영상 영어 자막 전체를 읽고 작성했습니다. 22강(사전학습 모델 맞춤)만 영상 없이 슬라이드로 정리했습니다.
- 원 과제(HW0~HW4, [dlsyscourse GitHub](https://github.com/dlsyscourse))에서 학생이 만드는 라이브러리 needle을 numpy만으로 줄인 **needle-mini**(`labs/needle/`, 약 1,100줄)를 직접 읽고 돌립니다.
- LAB: `dls` 명령 25개 + 기울기 검사. python3와 numpy만 필요하고 GPU·API 키가 없어 **비용 0원**입니다. 모든 출력은 실제 실행 결과입니다.
- 선수: Python, 행렬 곱·미분 기초. 부족하면 [수학 기초](../../ai-models/math/README.md).

## 강의

| 강의 | 주제 | 원 강의 | 핵심 키워드 |
| --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요 | 1강 | 프레임워크 = 자동미분 + 최적화 + 선형대수, needle-mini 구조 |
| [01](lessons/01-ml-refresher.md) | ML 복습과 소프트맥스 회귀 | 2강 | 가설·손실·최적화, 교차 엔트로피 기울기, SGD |
| [02](lessons/02-neural-nets-backprop.md) | 신경망과 역전파 | 3강 | 2층망, 손 역전파, 수치 미분 검증 |
| [03](lessons/03-automatic-differentiation.md) | 자동미분 | 4강 | 순방향·역방향 모드, adjoint, 그래프 확장 |
| [04](lessons/04-autodiff-implementation.md) | 자동미분 구현 | 5강 | Tensor·Op, eager·lazy, 그래프 누수와 detach |
| [05](lessons/05-mlp-optimization-init.md) | 최적화와 초기화 | 6강 | 모멘텀·Nesterov·Adam, Kaiming 2/n |
| [06](lessons/06-nn-library-normalization.md) | NN 라이브러리와 정규화 | 7·8·9강 | Module·Optimizer, LayerNorm·BatchNorm, dropout, weight decay |
| [07](lessons/07-hardware-acceleration.md) | 하드웨어 가속 | 11·12·13강 | strides·compact, 레지스터·캐시 타일링, CUDA 공유 메모리 |
| [08](lessons/08-convolutional-networks.md) | 합성곱 신경망 | 10·14강 | im2col, as_strided, 역방향 = 뒤집은 필터 |
| [09](lessons/09-rnn-lstm.md) | RNN과 LSTM | 15·16강 | BPTT, 기울기 소멸, 잘린 BPTT·detach |
| [10](lessons/10-transformers.md) | 트랜스포머와 어텐션 | 17·18강 | 셀프 어텐션, 인과 마스크, 위치 인코딩, 멀티헤드 |
| [11](lessons/11-large-scale-training.md) | 대규모 모델 학습 | 19강 | 체크포인팅 O(√N), all-reduce, 파라미터 서버 |
| [12](lessons/12-generative-adversarial-networks.md) | 생성 모델(GAN) | 20·21강 | minimax, non-saturating, detach, CycleGAN |
| [13](lessons/13-customize-deploy.md) | 사전학습 모델 맞춤과 배포 | 22·23강 | LoRA, 추론 엔진, ML 컴파일(TVM), 양자화 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md)

## 다른 코스와의 연결

- 실제 여러 노드 학습(Slurm·all-reduce·KubeRay): [분산 학습 인프라](../distributed-training/README.md)
- GPU 몇 장이 필요한지 계산: [GPU 용량 계획](../gpu-capacity-planning/README.md)
- 트랜스포머·LLM 쪽으로 더 깊게: [CME295](../../ai-models/cme295/README.md)
- 13강 배포의 실제 엔진: [AI 추론](../../ai-inference/README.md)
