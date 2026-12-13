# AI Engineering from Scratch · 한국어로 찾는 원문 542편

[20단계 학습 지도](roadmap.md) · [블로그 실습 8강](README.md) · [원본 사이트](https://aiengineeringfromscratch.com/)

단계를 펼치고 제목을 누르면 원본 저장소의 **영어 강의 본문**으로 이동합니다. 제목은 [원본의 한국어 안내](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/i18n/ko/README.md)를 바탕으로 일부 용어를 블로그 표기에 맞췄습니다. 원본 강의 번호를 유지했으므로 중간 번호가 건너뛰는 곳이 있습니다. 외부 강의마다 준비물과 호출 비용이 다릅니다.

Rohit Ghumare와 기여자들이 만든 [영어 목차](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/README.md)의 2026년 12월 13일 확인본을 기준으로 정리했습니다. [원본 라이선스와 편집 범위](sources.md)

<a id="phase-00"></a>

## 00 · 환경 준비

<details markdown="1">
<summary>원문 13편 펼치기</summary>

- 01 · [개발 환경](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/01-dev-environment/docs/en.md)
- 02 · [Git과 협업](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/02-git-and-collaboration/docs/en.md)
- 03 · [GPU 설정과 클라우드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/03-gpu-setup-and-cloud/docs/en.md)
- 04 · [API와 키](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/04-apis-and-keys/docs/en.md)
- 05 · [Jupyter 노트북](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/05-jupyter-notebooks/docs/en.md)
- 06 · [Python 환경](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/06-python-environments/docs/en.md)
- 07 · [AI용 Docker](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/07-docker-for-ai/docs/en.md)
- 08 · [에디터 설정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/08-editor-setup/docs/en.md)
- 09 · [데이터 관리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/09-data-management/docs/en.md)
- 10 · [터미널과 셸](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/10-terminal-and-shell/docs/en.md)
- 11 · [AI를 위한 Linux](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/11-linux-for-ai/docs/en.md)
- 12 · [디버깅과 프로파일링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/12-debugging-and-profiling/docs/en.md)
- 13 · [AI 엔지니어링을 위한 Python](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/00-setup-and-tooling/13-python-for-ai-engineering/docs/en.md)

</details>

<a id="phase-01"></a>

## 01 · 수학 기초

<details markdown="1">
<summary>원문 22편 펼치기</summary>

- 01 · [선형대수 직관](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/01-linear-algebra-intuition/docs/en.md)
- 02 · [벡터, 행렬과 연산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/02-vectors-matrices-operations/docs/en.md)
- 03 · [행렬 변환과 고윳값](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/03-matrix-transformations/docs/en.md)
- 04 · [머신러닝을 위한 미적분: 도함수와 기울기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/04-calculus-for-ml/docs/en.md)
- 05 · [연쇄 법칙과 자동 미분](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/05-chain-rule-and-autodiff/docs/en.md)
- 06 · [확률과 분포](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/06-probability-and-distributions/docs/en.md)
- 07 · [베이즈 정리와 통계적 사고](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/07-bayes-theorem/docs/en.md)
- 08 · [최적화: 경사 하강법 계열](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/08-optimization/docs/en.md)
- 09 · [정보 이론: 엔트로피와 KL 발산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/09-information-theory/docs/en.md)
- 10 · [차원 축소: PCA, t-SNE, UMAP](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/10-dimensionality-reduction/docs/en.md)
- 11 · [특이값 분해](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/11-singular-value-decomposition/docs/en.md)
- 12 · [텐서 연산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/12-tensor-operations/docs/en.md)
- 13 · [수치 안정성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/13-numerical-stability/docs/en.md)
- 14 · [노름과 거리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/14-norms-and-distances/docs/en.md)
- 15 · [머신러닝을 위한 통계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/15-statistics-for-ml/docs/en.md)
- 16 · [샘플링 방법](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/16-sampling-methods/docs/en.md)
- 17 · [선형 시스템](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/17-linear-systems/docs/en.md)
- 18 · [볼록 최적화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/18-convex-optimization/docs/en.md)
- 19 · [AI를 위한 복소수](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/19-complex-numbers/docs/en.md)
- 20 · [푸리에 변환](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/20-fourier-transform/docs/en.md)
- 21 · [머신러닝을 위한 그래프 이론](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/21-graph-theory/docs/en.md)
- 22 · [확률 과정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/01-math-foundations/22-stochastic-processes/docs/en.md)

</details>

<a id="phase-02"></a>

## 02 · 머신러닝

<details markdown="1">
<summary>원문 21편 펼치기</summary>

- 01 · [머신러닝이란 무엇인가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/01-what-is-machine-learning/docs/en.md)
- 02 · [처음부터 구현하는 선형 회귀](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/02-linear-regression/docs/en.md)
- 03 · [로지스틱 회귀와 분류](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/03-logistic-regression/docs/en.md)
- 04 · [결정 트리와 랜덤 포레스트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/04-decision-trees/docs/en.md)
- 05 · [서포트 벡터 머신](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/05-support-vector-machines/docs/en.md)
- 06 · [k-최근접 이웃(KNN)과 거리 척도](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/06-knn-and-distances/docs/en.md)
- 07 · [비지도 학습: K-Means, DBSCAN](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/07-unsupervised-learning/docs/en.md)
- 08 · [특성 공학과 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/08-feature-engineering/docs/en.md)
- 09 · [모델 평가: 지표와 교차 검증](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/09-model-evaluation/docs/en.md)
- 10 · [편향, 분산과 학습 곡선](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/10-bias-variance/docs/en.md)
- 11 · [앙상블 기법: 부스팅, 배깅, 스태킹](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/11-ensemble-methods/docs/en.md)
- 12 · [하이퍼파라미터 튜닝](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/12-hyperparameter-tuning/docs/en.md)
- 13 · [머신러닝 파이프라인과 실험 추적](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/13-ml-pipelines/docs/en.md)
- 14 · [나이브 베이즈](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/14-naive-bayes/docs/en.md)
- 15 · [시계열 기초](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/15-time-series/docs/en.md)
- 16 · [이상 탐지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/16-anomaly-detection/docs/en.md)
- 17 · [불균형 데이터 처리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/17-imbalanced-data/docs/en.md)
- 18 · [특성 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/18-feature-selection/docs/en.md)
- 19 · [머신러닝 시스템 설계: 문제 정의부터 배포된 모델까지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/19-ml-system-design/docs/en.md)
- 20 · [프로덕션 모델 모니터링: 데이터 드리프트와 개념 드리프트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/20-model-monitoring-and-drift/docs/en.md)
- 21 · [특성 저장소와 학습-서빙 불일치](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/02-ml-fundamentals/21-feature-stores-and-training-serving-skew/docs/en.md)

</details>

<a id="phase-03"></a>

## 03 · 신경망 기초

<details markdown="1">
<summary>원문 13편 펼치기</summary>

- 01 · [퍼셉트론: 모든 것의 시작](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/01-the-perceptron/docs/en.md)
- 02 · [다층 신경망과 순전파](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/02-multi-layer-networks/docs/en.md)
- 03 · [처음부터 구현하는 역전파](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/03-backpropagation/docs/en.md)
- 04 · [활성화 함수: ReLU, Sigmoid, GELU와 그 역할](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/04-activation-functions/docs/en.md)
- 05 · [손실 함수: MSE, 교차 엔트로피, 대조 손실](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/05-loss-functions/docs/en.md)
- 06 · [최적화 알고리즘: SGD, 모멘텀, Adam, AdamW](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/06-optimizers/docs/en.md)
- 07 · [정규화: Dropout, Weight Decay, BatchNorm](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/07-regularization/docs/en.md)
- 08 · [가중치 초기화와 학습 안정성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/08-weight-initialization/docs/en.md)
- 09 · [학습률 스케줄과 워밍업](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/09-learning-rate-schedules/docs/en.md)
- 10 · [나만의 미니 프레임워크 만들기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/10-mini-framework/docs/en.md)
- 11 · [PyTorch 입문](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/11-intro-to-pytorch/docs/en.md)
- 12 · [JAX 입문](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/12-intro-to-jax/docs/en.md)
- 13 · [신경망 디버깅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/03-deep-learning-core/13-debugging-neural-networks/docs/en.md)

</details>

<a id="phase-04"></a>

## 04 · 컴퓨터 비전

<details markdown="1">
<summary>원문 28편 펼치기</summary>

- 01 · [이미지 기초: 픽셀, 채널, 색 공간](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/01-image-fundamentals/docs/en.md)
- 02 · [처음부터 구현하는 합성곱](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/02-convolutions-from-scratch/docs/en.md)
- 03 · [CNN: LeNet부터 ResNet까지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/03-cnns-lenet-to-resnet/docs/en.md)
- 04 · [이미지 분류](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/04-image-classification/docs/en.md)
- 05 · [전이 학습과 미세 조정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/05-transfer-learning/docs/en.md)
- 06 · [객체 탐지: YOLO를 처음부터 구현하기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/06-object-detection-yolo/docs/en.md)
- 07 · [시맨틱 분할: U-Net](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/07-semantic-segmentation-unet/docs/en.md)
- 08 · [인스턴스 분할: Mask R-CNN](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/08-instance-segmentation-mask-rcnn/docs/en.md)
- 09 · [이미지 생성: GAN](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/09-image-generation-gans/docs/en.md)
- 10 · [이미지 생성: 확산 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/10-image-generation-diffusion/docs/en.md)
- 11 · [Stable Diffusion: 아키텍처와 미세 조정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/11-stable-diffusion/docs/en.md)
- 12 · [동영상 이해: 시간 모델링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/12-video-understanding/docs/en.md)
- 13 · [3D 비전: 포인트 클라우드와 NeRF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/13-3d-vision-nerf/docs/en.md)
- 14 · [비전 트랜스포머(ViT)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/14-vision-transformers/docs/en.md)
- 15 · [실시간 비전: 엣지 배포](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/15-real-time-edge/docs/en.md)
- 16 · [완전한 비전 파이프라인 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/16-vision-pipeline-capstone/docs/en.md)
- 17 · [자기 지도 비전: SimCLR, DINO, MAE](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/17-self-supervised-vision/docs/en.md)
- 18 · [오픈 보캐뷸러리 비전: CLIP](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/18-open-vocab-clip/docs/en.md)
- 19 · [OCR과 문서 이해](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/19-ocr-document-understanding/docs/en.md)
- 20 · [이미지 검색과 거리 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/20-image-retrieval-metric/docs/en.md)
- 21 · [키포인트 탐지와 자세 추정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/21-keypoint-pose/docs/en.md)
- 22 · [처음부터 구현하는 3D 가우시안 스플래팅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/22-3d-gaussian-splatting/docs/en.md)
- 23 · [디퓨전 트랜스포머와 Rectified Flow](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/23-diffusion-transformers-rectified-flow/docs/en.md)
- 24 · [SAM 3와 오픈 보캐뷸러리 분할](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/24-sam3-open-vocab-segmentation/docs/en.md)
- 25 · [비전-언어 모델(ViT-MLP-LLM)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/25-vision-language-models/docs/en.md)
- 26 · [단안 깊이 및 기하 추정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/26-monocular-depth/docs/en.md)
- 27 · [다중 객체 추적과 동영상 메모리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/27-multi-object-tracking/docs/en.md)
- 28 · [월드 모델과 동영상 확산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/04-computer-vision/28-world-models-video-diffusion/docs/en.md)

</details>

<a id="phase-05"></a>

## 05 · 자연어 처리

<details markdown="1">
<summary>원문 29편 펼치기</summary>

- 01 · [텍스트 처리: 토큰화, 어간 추출, 표제어 추출](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/01-text-processing/docs/en.md)
- 02 · [Bag of Words, TF-IDF와 텍스트 표현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/02-bag-of-words-tfidf/docs/en.md)
- 03 · [단어 임베딩: Word2Vec을 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/03-word-embeddings-word2vec/docs/en.md)
- 04 · [GloVe, FastText와 서브워드 임베딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/04-glove-fasttext-subword/docs/en.md)
- 05 · [감성 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/05-sentiment-analysis/docs/en.md)
- 06 · [개체명 인식(NER)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/06-named-entity-recognition/docs/en.md)
- 07 · [품사 태깅과 구문 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/07-pos-tagging-parsing/docs/en.md)
- 08 · [텍스트 분류: 텍스트용 CNN과 RNN](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/08-cnns-rnns-for-text/docs/en.md)
- 09 · [시퀀스-투-시퀀스 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/09-sequence-to-sequence/docs/en.md)
- 10 · [어텐션 메커니즘: 돌파구](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/10-attention-mechanism/docs/en.md)
- 11 · [기계 번역](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/11-machine-translation/docs/en.md)
- 12 · [텍스트 요약](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/12-text-summarization/docs/en.md)
- 13 · [질의응답 시스템](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/13-question-answering/docs/en.md)
- 14 · [정보 검색](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/14-information-retrieval-search/docs/en.md)
- 15 · [토픽 모델링: LDA, BERTopic](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/15-topic-modeling/docs/en.md)
- 16 · [텍스트 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/16-text-generation-pre-transformer/docs/en.md)
- 17 · [챗봇: 규칙 기반에서 신경망 기반으로](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/17-chatbots-rule-to-neural/docs/en.md)
- 18 · [다국어 NLP](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/18-multilingual-nlp/docs/en.md)
- 19 · [서브워드 토큰화: BPE, WordPiece, Unigram, SentencePiece](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/19-subword-tokenization/docs/en.md)
- 20 · [구조화된 출력과 제약 디코딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/20-structured-outputs-constrained-decoding/docs/en.md)
- 21 · [자연어 추론(NLI)과 텍스트 함의](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/21-nli-textual-entailment/docs/en.md)
- 22 · [임베딩 모델 심층 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/22-embedding-models-deep-dive/docs/en.md)
- 23 · [RAG 청킹 전략](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/23-chunking-strategies-rag/docs/en.md)
- 24 · [상호 참조 해결](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/24-coreference-resolution/docs/en.md)
- 25 · [엔티티 연결과 중의성 해소](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/25-entity-linking/docs/en.md)
- 26 · [관계 추출과 지식 그래프 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/26-relation-extraction-kg/docs/en.md)
- 27 · [LLM 평가: RAGAS, DeepEval, G-Eval](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/27-llm-evaluation-frameworks/docs/en.md)
- 28 · [장문맥 평가: NIAH, RULER, LongBench, MRCR](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/28-long-context-evaluation/docs/en.md)
- 29 · [대화 상태 추적](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/05-nlp-foundations-to-advanced/29-dialogue-state-tracking/docs/en.md)

</details>

<a id="phase-06"></a>

## 06 · 음성과 오디오

<details markdown="1">
<summary>원문 17편 펼치기</summary>

- 01 · [오디오 기초: 파형, 샘플링, FFT](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/01-audio-fundamentals/docs/en.md)
- 02 · [스펙트로그램, 멜 스케일과 오디오 특성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/02-spectrograms-mel-features/docs/en.md)
- 03 · [오디오 분류](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/03-audio-classification/docs/en.md)
- 04 · [음성 인식(ASR)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/04-speech-recognition-asr/docs/en.md)
- 05 · [Whisper: 아키텍처와 미세 조정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/05-whisper-architecture-finetuning/docs/en.md)
- 06 · [화자 인식과 검증](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/06-speaker-recognition-verification/docs/en.md)
- 07 · [텍스트 음성 변환(TTS)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/07-text-to-speech/docs/en.md)
- 08 · [음성 복제와 음성 변환](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/08-voice-cloning-conversion/docs/en.md)
- 09 · [음악 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/09-music-generation/docs/en.md)
- 10 · [오디오-언어 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/10-audio-language-models/docs/en.md)
- 11 · [실시간 오디오 처리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/11-real-time-audio-processing/docs/en.md)
- 12 · [음성 비서 파이프라인 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/12-voice-assistant-pipeline/docs/en.md)
- 13 · [신경망 오디오 코덱: EnCodec, SNAC, Mimi, DAC](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/13-neural-audio-codecs/docs/en.md)
- 14 · [음성 활동 감지와 발화 차례 전환](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/14-voice-activity-detection-turn-taking/docs/en.md)
- 15 · [음성 간 스트리밍: Moshi, Hibiki](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/15-streaming-speech-to-speech-moshi-hibiki/docs/en.md)
- 16 · [음성 스푸핑 방지와 오디오 워터마킹](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/16-anti-spoofing-audio-watermarking/docs/en.md)
- 17 · [오디오 평가: WER, MOS, MMAU, 리더보드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/06-speech-and-audio/17-audio-evaluation-metrics/docs/en.md)

</details>

<a id="phase-07"></a>

## 07 · 트랜스포머

<details markdown="1">
<summary>원문 16편 펼치기</summary>

- 01 · [트랜스포머가 필요한 이유: RNN의 한계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/01-why-transformers/docs/en.md)
- 02 · [처음부터 구현하는 셀프 어텐션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/02-self-attention-from-scratch/docs/en.md)
- 03 · [멀티헤드 어텐션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/03-multi-head-attention/docs/en.md)
- 04 · [위치 인코딩: 사인파, RoPE, ALiBi](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/04-positional-encoding/docs/en.md)
- 05 · [트랜스포머 전체: 인코더와 디코더](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/05-full-transformer/docs/en.md)
- 06 · [BERT: 마스크 언어 모델링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/06-bert-masked-language-modeling/docs/en.md)
- 07 · [GPT: 인과 언어 모델링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/07-gpt-causal-language-modeling/docs/en.md)
- 08 · [T5, BART: 인코더-디코더 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/08-t5-bart-encoder-decoder/docs/en.md)
- 09 · [비전 트랜스포머(ViT)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/09-vision-transformers/docs/en.md)
- 10 · [오디오 트랜스포머: Whisper 아키텍처](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/10-audio-transformers-whisper/docs/en.md)
- 11 · [전문가 혼합(MoE)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/11-mixture-of-experts/docs/en.md)
- 12 · [KV 캐시, FlashAttention과 추론 최적화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/12-kv-cache-flash-attention/docs/en.md)
- 13 · [스케일링 법칙](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/13-scaling-laws/docs/en.md)
- 14 · [트랜스포머를 처음부터 만들기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/14-build-a-transformer-capstone/docs/en.md)
- 15 · [어텐션 변형: 슬라이딩 윈도, 희소, 차등 어텐션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/15-attention-variants/docs/en.md)
- 16 · [추측 디코딩: 초안 작성, 검증, 반복](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/07-transformers-deep-dive/16-speculative-decoding/docs/en.md)

</details>

<a id="phase-08"></a>

## 08 · 생성 모델

<details markdown="1">
<summary>원문 15편 펼치기</summary>

- 01 · [생성 모델: 분류 체계와 역사](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/01-generative-models-taxonomy-history/docs/en.md)
- 02 · [오토인코더와 VAE](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/02-autoencoders-vae/docs/en.md)
- 03 · [GAN: 생성자와 판별자](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/03-gans-generator-discriminator/docs/en.md)
- 04 · [조건부 GAN과 Pix2Pix](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/04-conditional-gans-pix2pix/docs/en.md)
- 05 · [StyleGAN](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/05-stylegan/docs/en.md)
- 06 · [확산 모델: DDPM을 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/06-diffusion-ddpm-from-scratch/docs/en.md)
- 07 · [잠재 확산과 Stable Diffusion](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/07-latent-diffusion-stable-diffusion/docs/en.md)
- 08 · [ControlNet, LoRA와 조건화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/08-controlnet-lora-conditioning/docs/en.md)
- 09 · [인페인팅, 아웃페인팅과 편집](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/09-inpainting-outpainting-editing/docs/en.md)
- 10 · [동영상 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/10-video-generation/docs/en.md)
- 11 · [오디오 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/11-audio-generation/docs/en.md)
- 12 · [3D 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/12-3d-generation/docs/en.md)
- 13 · [플로 매칭과 Rectified Flow](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/13-flow-matching-rectified-flows/docs/en.md)
- 14 · [평가: FID, CLIP 점수](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/14-evaluation-fid-clip-score/docs/en.md)
- 19 · [시각 자기회귀 모델링(VAR): 다음 스케일 예측](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/08-generative-ai/19-visual-autoregressive-var/docs/en.md)

</details>

<a id="phase-09"></a>

## 09 · 강화학습

<details markdown="1">
<summary>원문 12편 펼치기</summary>

- 01 · [MDP, 상태, 행동과 보상](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/01-mdps-states-actions-rewards/docs/en.md)
- 02 · [동적 계획법](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/02-dynamic-programming/docs/en.md)
- 03 · [몬테카를로 방법](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/03-monte-carlo-methods/docs/en.md)
- 04 · [Q-러닝과 SARSA](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/04-q-learning-sarsa/docs/en.md)
- 05 · [심층 Q-네트워크(DQN)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/05-dqn/docs/en.md)
- 06 · [정책 경사법: REINFORCE](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/06-policy-gradients-reinforce/docs/en.md)
- 07 · [액터-크리틱: A2C, A3C](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/07-actor-critic-a2c-a3c/docs/en.md)
- 08 · [PPO](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/08-ppo/docs/en.md)
- 09 · [보상 모델링과 RLHF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/09-reward-modeling-rlhf/docs/en.md)
- 10 · [멀티 에이전트 강화학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/10-multi-agent-rl/docs/en.md)
- 11 · [시뮬레이션에서 실제 환경으로의 전이](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/11-sim-to-real-transfer/docs/en.md)
- 12 · [게임을 위한 강화학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/09-reinforcement-learning/12-rl-for-games/docs/en.md)

</details>

<a id="phase-10"></a>

## 10 · 언어 모델 직접 구현

<details markdown="1">
<summary>원문 24편 펼치기</summary>

- 01 · [토크나이저: BPE, WordPiece, SentencePiece](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/01-tokenizers/docs/en.md)
- 02 · [토크나이저를 처음부터 만들기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/02-building-a-tokenizer/docs/en.md)
- 03 · [사전 학습을 위한 데이터 파이프라인](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/03-data-pipelines/docs/en.md)
- 04 · [미니 GPT(1억 2,400만 매개변수) 사전 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/04-pre-training-mini-gpt/docs/en.md)
- 05 · [분산 학습, FSDP, DeepSpeed](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/05-scaling-distributed/docs/en.md)
- 06 · [지시 튜닝: SFT](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/06-instruction-tuning-sft/docs/en.md)
- 07 · [RLHF: 보상 모델과 PPO](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/07-rlhf/docs/en.md)
- 08 · [DPO: 직접 선호 최적화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/08-dpo/docs/en.md)
- 09 · [Constitutional AI와 자기 개선](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/09-constitutional-ai-self-improvement/docs/en.md)
- 10 · [평가: 벤치마크와 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/10-evaluation/docs/en.md)
- 11 · [양자화: INT8, GPTQ, AWQ, GGUF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/11-quantization/docs/en.md)
- 12 · [추론 최적화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/12-inference-optimization/docs/en.md)
- 13 · [완전한 LLM 파이프라인 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/13-building-complete-llm-pipeline/docs/en.md)
- 14 · [오픈 모델: 아키텍처 살펴보기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/14-open-models-architecture-walkthroughs/docs/en.md)
- 15 · [추측 디코딩과 EAGLE-3](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/15-speculative-decoding-eagle3/docs/en.md)
- 16 · [차등 어텐션(V2)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/16-differential-attention-v2/docs/en.md)
- 17 · [네이티브 희소 어텐션(DeepSeek NSA)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/17-native-sparse-attention/docs/en.md)
- 18 · [다중 토큰 예측(MTP)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/18-multi-token-prediction/docs/en.md)
- 19 · [DualPipe 병렬화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/19-dualpipe-parallelism/docs/en.md)
- 20 · [DeepSeek-V3 아키텍처 살펴보기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/20-deepseek-v3-walkthrough/docs/en.md)
- 21 · [Jamba: SSM-트랜스포머 하이브리드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/21-jamba-hybrid-ssm-transformer/docs/en.md)
- 22 · [비동기 및 Hogwild! 추론](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/22-async-hogwild-inference/docs/en.md)
- 25 · [추측 디코딩과 EAGLE](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/25-speculative-decoding/docs/en.md)
- 34 · [그래디언트 체크포인팅과 활성화 재계산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/10-llms-from-scratch/34-gradient-checkpointing/docs/en.md)

</details>

<a id="phase-11"></a>

## 11 · LLM 애플리케이션

<details markdown="1">
<summary>원문 17편 펼치기</summary>

- 01 · [프롬프트 엔지니어링: 기법과 패턴](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/01-prompt-engineering/docs/en.md)
- 02 · [퓨샷, CoT, Tree-of-Thought](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/02-few-shot-cot/docs/en.md)
- 03 · [구조화된 출력](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/03-structured-outputs/docs/en.md)
- 04 · [임베딩과 벡터 표현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/04-embeddings/docs/en.md)
- 05 · [컨텍스트 엔지니어링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/05-context-engineering/docs/en.md)
- 06 · [RAG: 검색 증강 생성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/06-rag/docs/en.md)
- 07 · [고급 RAG: 청킹과 재순위화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/07-advanced-rag/docs/en.md)
- 08 · [LoRA와 QLoRA를 활용한 미세 조정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/08-fine-tuning-lora/docs/en.md)
- 09 · [함수 호출과 도구 사용](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/09-function-calling/docs/en.md)
- 10 · [평가와 테스트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/10-evaluation/docs/en.md)
- 11 · [캐싱, 속도 제한과 비용](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/11-caching-cost/docs/en.md)
- 12 · [가드레일과 안전성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/12-guardrails/docs/en.md)
- 13 · [프로덕션용 LLM 앱 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/13-production-app/docs/en.md)
- 14 · [Model Context Protocol(MCP)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/14-model-context-protocol/docs/en.md)
- 15 · [프롬프트 캐싱과 컨텍스트 캐싱](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/15-prompt-caching/docs/en.md)
- 16 · [에이전트 상태 머신: 그래프, 노드, 체크포인트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/16-langgraph-state-machines/docs/en.md)
- 17 · [에이전트 프레임워크의 장단점](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/17-agent-framework-tradeoffs/docs/en.md)

</details>

<a id="phase-12"></a>

## 12 · 멀티모달 AI

<details markdown="1">
<summary>원문 25편 펼치기</summary>

- 01 · [비전 트랜스포머와 패치 토큰 기본 요소](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/01-vision-transformer-patch-tokens/docs/en.md)
- 02 · [CLIP과 대조 학습 기반 시각-언어 사전 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/02-clip-contrastive-pretraining/docs/en.md)
- 03 · [모달리티 연결 다리로서의 BLIP-2 Q-Former](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/03-blip2-qformer-bridge/docs/en.md)
- 04 · [Flamingo와 게이트 크로스 어텐션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/04-flamingo-gated-cross-attention/docs/en.md)
- 05 · [LLaVA와 시각 지시 튜닝](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/05-llava-visual-instruction-tuning/docs/en.md)
- 06 · [임의 해상도 비전: Patch-n'-Pack과 NaFlex](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/06-any-resolution-patch-n-pack/docs/en.md)
- 07 · [오픈 웨이트 VLM 레시피: 실제로 중요한 것](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/07-open-weight-vlm-recipes/docs/en.md)
- 08 · [LLaVA-OneVision: 단일 이미지, 다중 이미지, 동영상](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/08-llava-onevision-single-multi-video/docs/en.md)
- 09 · [Qwen-VL 계열과 동적 FPS 동영상](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/09-qwen-vl-family-dynamic-fps/docs/en.md)
- 10 · [InternVL3 네이티브 멀티모달 사전 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/10-internvl3-native-multimodal/docs/en.md)
- 11 · [Chameleon: 토큰 전용 조기 융합](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/11-chameleon-early-fusion-tokens/docs/en.md)
- 12 · [Emu3: 생성을 위한 다음 토큰 예측](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/12-emu3-next-token-for-generation/docs/en.md)
- 13 · [Transfusion: 자기회귀 + 확산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/13-transfusion-autoregressive-diffusion/docs/en.md)
- 14 · [Show-o: 이산 확산 통합](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/14-show-o-discrete-diffusion-unified/docs/en.md)
- 15 · [Janus-Pro: 분리형 인코더](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/15-janus-pro-decoupled-encoders/docs/en.md)
- 16 · [MIO: 임의 입력-출력 스트리밍](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/16-mio-any-to-any-streaming/docs/en.md)
- 17 · [동영상-언어 시간적 그라운딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/17-video-language-temporal-grounding/docs/en.md)
- 18 · [백만 토큰 컨텍스트의 장편 동영상](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/18-long-video-million-token/docs/en.md)
- 19 · [오디오-언어 모델: Whisper에서 AF3까지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/19-audio-language-whisper-to-af3/docs/en.md)
- 20 · [옴니 모델: Thinker-Talker 스트리밍](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/20-omni-models-thinker-talker/docs/en.md)
- 21 · [체화된 VLA: RT-2, OpenVLA, π0, GR00T](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/21-embodied-vlas-openvla-pi0-groot/docs/en.md)
- 22 · [문서와 다이어그램 이해](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/22-document-diagram-understanding/docs/en.md)
- 23 · [비전 네이티브 문서 RAG: ColPali](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/23-colpali-vision-native-rag/docs/en.md)
- 24 · [멀티모달 RAG와 교차 모달 검색](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/24-multimodal-rag-cross-modal/docs/en.md)
- 25 · [멀티모달 에이전트와 컴퓨터 사용(캡스톤)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/12-multimodal-ai/25-multimodal-agents-computer-use/docs/en.md)

</details>

<a id="phase-13"></a>

## 13 · 도구와 프로토콜

<details markdown="1">
<summary>원문 45편 펼치기</summary>

- 01 · [도구 인터페이스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/01-the-tool-interface/docs/en.md)
- 02 · [함수 호출 심층 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/02-function-calling-deep-dive/docs/en.md)
- 03 · [도구 호출 병렬화와 스트리밍](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/03-parallel-and-streaming-tool-calls/docs/en.md)
- 04 · [구조화된 출력](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/04-structured-output/docs/en.md)
- 05 · [도구 스키마 설계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/05-tool-schema-design/docs/en.md)
- 06 · [MCP 기초: 무상태 요청과 JSON-RPC](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/06-mcp-fundamentals/docs/en.md)
- 07 · [MCP 서버 구축: Python과 TypeScript로 구현하는 무상태 방식](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/07-building-an-mcp-server/docs/en.md)
- 08 · [MCP 클라이언트 구축: 탐색, 라우팅, 두 세대 호환 폴백](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/08-building-an-mcp-client/docs/en.md)
- 09 · [MCP 전송 방식: stdio와 무상태 Streamable HTTP](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/09-mcp-transports/docs/en.md)
- 10 · [MCP 리소스와 프롬프트: 무상태 서버를 위한 주소 지정 가능한 컨텍스트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/10-mcp-resources-and-prompts/docs/en.md)
- 11 · [MCP 모델 입력: 샘플링 마이그레이션과 무상태 MRTR](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/11-mcp-sampling/docs/en.md)
- 12 · [명시적 범위 지정과 무상태 정보 요청](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/12-mcp-roots-and-elicitation/docs/en.md)
- 13 · [MCP Tasks 확장: 무상태 코어에서의 지속성 있는 작업](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/13-mcp-async-tasks/docs/en.md)
- 14 · [무상태 프로토콜 기반 MCP Apps](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/14-mcp-apps/docs/en.md)
- 15 · [MCP 보안: 오염된 메타데이터, 라우팅, MRTR 상태](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/15-mcp-security-tool-poisoning/docs/en.md)
- 16 · [MCP 권한 부여: CIMD, 발급자 바인딩, PKCE, 단계별 인증 강화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/16-mcp-security-oauth-2-1/docs/en.md)
- 17 · [무상태 MCP 게이트웨이와 레지스트리 등록 심사](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/17-mcp-gateways-and-registries/docs/en.md)
- 18 · [프로덕션 MCP 인증: 발급자에 연결된 등록과 토큰](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/18-mcp-auth-production/docs/en.md)
- 19 · [A2A 프로토콜](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/19-a2a-protocol/docs/en.md)
- 20 · [OpenTelemetry GenAI](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/20-opentelemetry-genai/docs/en.md)
- 21 · [LLM 라우팅 계층](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/21-llm-routing-layer/docs/en.md)
- 22 · [Agent Skills: 이식 가능한 계약과 런타임 경계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/22-skills-and-agent-sdks/docs/en.md)
- 23 · [캡스톤: 무상태 도구 생태계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/23-capstone-tool-ecosystem/docs/en.md)
- 24 · [스킬 탐색과 점진적 공개](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/24-skill-discovery-and-progressive-disclosure/docs/en.md)
- 25 · [스킬 호출과 라우팅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/25-skill-invocation-and-routing/docs/en.md)
- 26 · [스킬 권한, 샌드박스, 신뢰](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/26-skill-permissions-sandboxes-and-trust/docs/en.md)
- 27 · [스킬 평가, 패키징, 이식성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/27-skill-evals-packaging-and-portability/docs/en.md)
- 28 · [MCP 도구 계약과 콘텐츠](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/28-mcp-tool-contracts-and-content/docs/en.md)
- 29 · [MCP 신뢰성, 취소, 흐름 제어](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/29-mcp-reliability-cancellation-and-flow-control/docs/en.md)
- 30 · [MCP 레지스트리 공급망: 등록 심사, 드리프트, 롤백](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/30-mcp-registry-supply-chain-and-drift/docs/en.md)
- 31 · [MCP 적합성 엔지니어링: 버전 관리, 증거, 운영](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/31-mcp-conformance-versioning-and-operations/docs/en.md)
- 32 · [프로그램 해부: ELF를 처음부터 읽기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/32-program-anatomy-elf-from-scratch/docs/en.md)
- 33 · [디스어셈블리와 제어 흐름 그래프](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/33-disassembly-and-control-flow/docs/en.md)
- 34 · [기계어를 의사 코드로 리프팅하기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/34-lifting-to-pseudocode/docs/en.md)
- 35 · [바이너리 분석의 증거, 신뢰도, 미지 요소](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/35-evidence-confidence-and-unknowns/docs/en.md)
- 36 · [다시 빌드하고 동일함 증명하기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/36-rebuild-and-prove-equal/docs/en.md)
- 37 · [리버스 엔지니어링의 전체 지형](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/37-the-reverse-engineering-landscape/docs/en.md)
- 38 · [호출 규약과 스택 프레임](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/38-calling-conventions-and-stack-frames/docs/en.md)
- 39 · [컴파일러 관용 패턴과 최적화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/39-compiler-idioms-and-optimization/docs/en.md)
- 40 · [링킹, 로딩, 스트립된 바이너리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/40-linking-loading-and-stripped-binaries/docs/en.md)
- 41 · [데이터와 타입 복원](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/41-recovering-data-and-types/docs/en.md)
- 42 · [직접 만든 프로그램의 동적 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/42-dynamic-analysis-of-your-own-program/docs/en.md)
- 43 · [바이트코드와 관리형 형식](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/43-bytecode-and-managed-formats/docs/en.md)
- 44 · [바이너리 비교와 기호 실행](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/44-binary-diffing-and-symbolic-execution/docs/en.md)
- 45 · [AI 지원 리버스 엔지니어링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/13-tools-and-protocols/45-ai-assisted-reverse-engineering/docs/en.md)

</details>

<a id="phase-14"></a>

## 14 · 에이전트 구현

<details markdown="1">
<summary>원문 54편 펼치기</summary>

- 01 · [에이전트 루프](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/01-the-agent-loop/docs/en.md)
- 02 · [ReWOO와 계획-실행 방식](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/02-rewoo-plan-and-execute/docs/en.md)
- 03 · [Reflexion과 언어 기반 강화학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/03-reflexion-verbal-rl/docs/en.md)
- 04 · [Tree of Thoughts와 LATS](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/04-tree-of-thoughts-lats/docs/en.md)
- 05 · [Self-Refine과 CRITIC](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/05-self-refine-and-critic/docs/en.md)
- 06 · [도구 사용과 함수 호출](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/06-tool-use-and-function-calling/docs/en.md)
- 07 · [에이전트 메모리: 가상 컨텍스트와 메모리 페이징](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/07-memory-virtual-context-memgpt/docs/en.md)
- 08 · [메모리 블록과 슬립 타임 컴퓨팅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/08-memory-blocks-sleep-time-compute/docs/en.md)
- 09 · [하이브리드 메모리: 벡터 + 그래프 + KV](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/09-hybrid-memory-mem0/docs/en.md)
- 10 · [스킬 라이브러리와 평생 학습(Voyager)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/10-skill-libraries-voyager/docs/en.md)
- 11 · [HTN과 진화 탐색을 활용한 계획](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/11-planning-htn-and-evolutionary/docs/en.md)
- 12 · [Anthropic의 워크플로 패턴](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/12-anthropic-workflow-patterns/docs/en.md)
- 13 · [상태 유지 그래프 오케스트레이션: 지속성 있는 실행과 체크포인트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/13-langgraph-stateful-graphs/docs/en.md)
- 14 · [에이전트를 위한 액터 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/14-autogen-actor-model/docs/en.md)
- 15 · [역할 기반 에이전트 팀: 역할, 작업, 프로세스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/15-crewai-role-based-crews/docs/en.md)
- 16 · [OpenAI Agents SDK: 핸드오프, 가드레일, 트레이싱](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/16-openai-agents-sdk/docs/en.md)
- 17 · [라이브러리로서의 하네스: 하위 에이전트와 세션 저장소](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/17-claude-agent-sdk/docs/en.md)
- 18 · [프로덕션 에이전트 런타임](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/18-agno-and-mastra-runtimes/docs/en.md)
- 19 · [벤치마크: SWE-bench, GAIA, AgentBench](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/19-benchmarks-swebench-gaia/docs/en.md)
- 20 · [벤치마크: WebArena와 OSWorld](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/20-benchmarks-webarena-osworld/docs/en.md)
- 21 · [컴퓨터 사용: Claude, OpenAI CUA, Gemini](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/21-computer-use-agents/docs/en.md)
- 22 · [음성 에이전트: Pipecat과 LiveKit](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/22-voice-agents-pipecat-livekit/docs/en.md)
- 23 · [OpenTelemetry GenAI 시맨틱 규약](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/23-otel-genai-conventions/docs/en.md)
- 24 · [에이전트 관측 가능성: Langfuse, Phoenix, Opik](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/24-agent-observability-platforms/docs/en.md)
- 25 · [멀티 에이전트 토론과 협업](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/25-multi-agent-debate/docs/en.md)
- 26 · [실패 유형: 에이전트가 실패하는 이유](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/26-failure-modes-agentic/docs/en.md)
- 27 · [프롬프트 인젝션과 PVE 방어](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/27-prompt-injection-defense/docs/en.md)
- 28 · [오케스트레이션 패턴: 슈퍼바이저, 스웜, 계층형](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/28-orchestration-patterns/docs/en.md)
- 29 · [프로덕션 런타임: 큐, 이벤트, Cron](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/29-production-runtimes/docs/en.md)
- 30 · [평가 중심 에이전트 개발](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/30-eval-driven-agent-development/docs/en.md)
- 31 · [에이전트 워크벤치: 유능한 모델도 실패하는 이유](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/31-agent-workbench-why-models-fail/docs/en.md)
- 32 · [최소 에이전트 워크벤치](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/32-minimal-agent-workbench/docs/en.md)
- 33 · [실행 가능한 제약으로서의 에이전트 지침](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/33-instructions-as-executable-constraints/docs/en.md)
- 34 · [저장소 메모리와 지속 상태](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/34-repo-memory-and-state/docs/en.md)
- 35 · [에이전트 초기화 스크립트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/35-initialization-scripts/docs/en.md)
- 36 · [범위 계약과 작업 경계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/36-scope-contracts/docs/en.md)
- 37 · [런타임 피드백 루프](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/37-runtime-feedback-loops/docs/en.md)
- 38 · [검증 게이트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/38-verification-gates/docs/en.md)
- 39 · [검토자 에이전트: 구현자와 평가자 분리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/39-reviewer-agent/docs/en.md)
- 40 · [다중 세션 핸드오프](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/40-multi-session-handoff/docs/en.md)
- 41 · [실제 저장소에서 사용하는 워크벤치](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/41-workbench-for-real-repos/docs/en.md)
- 42 · [캡스톤: 재사용 가능한 에이전트 워크벤치 팩 배포](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/42-agent-workbench-capstone/docs/en.md)
- 43 · [에이전트가 코드를 작성하기 전에 작업 정의하기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/43-frame-the-task-before-code/docs/en.md)
- 44 · [증거에 기반한 실행 계획 수립](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/44-plan-from-evidence/docs/en.md)
- 45 · [격리 및 병합 계약을 통해 에이전트 작업 위임](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/45-delegate-with-isolation/docs/en.md)
- 46 · [에이전트 수정 사항을 모두 시스템 개선으로 전환](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/46-turn-feedback-into-system/docs/en.md)
- 47 · [산출물을 정하기 전에 결과 정의](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/47-outcomes-before-output/docs/en.md)
- 48 · [사람들이 실제로 수행하는 워크플로 발견](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/48-discover-the-real-workflow/docs/en.md)
- 49 · [가정을 정리하고 가장 위험한 것부터 검증](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/49-map-assumptions-and-risk/docs/en.md)
- 50 · [판단을 바꿀 수 있는 최소 단위 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/50-choose-the-smallest-testable-slice/docs/en.md)
- 51 · [판단을 보존하는 명세 작성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/51-write-specifications-that-preserve-judgment/docs/en.md)
- 52 · [결과가 나오기 전에 성공 지표 설계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/52-design-success-metrics/docs/en.md)
- 53 · [프로토타입, 파일럿, 프로덕션 중 의도적으로 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/53-prototype-pilot-or-production/docs/en.md)
- 54 · [책임과 종료 기준을 갖춘 피드백 개선 고리 구축](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/54-build-the-feedback-ratchet/docs/en.md)

</details>

<a id="phase-15"></a>

## 15 · 장시간 실행과 통제

<details markdown="1">
<summary>원문 22편 펼치기</summary>

- 01 · [챗봇에서 장기 실행 에이전트로(METR)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/01-long-horizon-agents/docs/en.md)
- 02 · [STaR, V-STaR, Quiet-STaR: 자기 학습 추론](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/02-star-family-reasoning/docs/en.md)
- 03 · [AlphaEvolve: 진화형 코딩 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/03-alphaevolve-evolutionary-coding/docs/en.md)
- 04 · [Darwin Gödel Machine: 자기 수정 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/04-darwin-godel-machine/docs/en.md)
- 05 · [AI Scientist v2: 워크숍 수준의 연구](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/05-ai-scientist-v2/docs/en.md)
- 06 · [자동화된 정렬 연구(Anthropic AAR)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/06-automated-alignment-research/docs/en.md)
- 07 · [재귀적 자기 개선: 역량과 정렬](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/07-recursive-self-improvement/docs/en.md)
- 08 · [범위가 제한된 자기 개선 설계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/08-bounded-self-improvement/docs/en.md)
- 09 · [자율 코딩 에이전트 현황(SWE-bench, CodeAct)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/09-coding-agent-landscape/docs/en.md)
- 10 · [자율 에이전트 권한 모드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/10-claude-code-permission-modes/docs/en.md)
- 11 · [브라우저 에이전트와 간접 프롬프트 인젝션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/11-browser-agents/docs/en.md)
- 12 · [장시간 실행 에이전트의 지속성 있는 실행](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/12-durable-execution/docs/en.md)
- 13 · [동작 예산, 반복 횟수 제한, 비용 제어](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/13-cost-governors/docs/en.md)
- 14 · [킬 스위치, 서킷 브레이커, 카나리아 토큰](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/14-kill-switches-canaries/docs/en.md)
- 15 · [HITL: 제안 후 커밋](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/15-propose-then-commit/docs/en.md)
- 16 · [체크포인트와 롤백](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/16-checkpoints-rollback/docs/en.md)
- 17 · [Constitutional AI와 규칙 재정의](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/17-constitutional-ai/docs/en.md)
- 18 · [Llama Guard와 입력/출력 분류](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/18-llama-guard/docs/en.md)
- 19 · [Anthropic Responsible Scaling Policy v3.0](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/19-anthropic-rsp/docs/en.md)
- 20 · [OpenAI Preparedness Framework와 DeepMind FSF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/20-openai-preparedness-deepmind-fsf/docs/en.md)
- 21 · [METR 시간 범위와 외부 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/21-metr-external-evaluation/docs/en.md)
- 22 · [CAIS, CAISI와 사회적 규모의 위험](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/22-cais-caisi-societal-risk/docs/en.md)

</details>

<a id="phase-16"></a>

## 16 · 다중 에이전트

<details markdown="1">
<summary>원문 25편 펼치기</summary>

- 01 · [멀티 에이전트가 필요한 이유](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/01-why-multi-agent/docs/en.md)
- 02 · [FIPA-ACL의 기원과 화행](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/02-fipa-acl-heritage/docs/en.md)
- 03 · [통신 프로토콜](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/03-communication-protocols/docs/en.md)
- 04 · [멀티 에이전트 기본 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/04-primitive-model/docs/en.md)
- 05 · [슈퍼바이저 / 오케스트레이터-워커 패턴](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/05-supervisor-orchestrator-pattern/docs/en.md)
- 06 · [계층형 아키텍처와 분해 드리프트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/06-hierarchical-architecture/docs/en.md)
- 07 · [마음의 사회와 멀티 에이전트 토론](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/07-society-of-mind-debate/docs/en.md)
- 08 · [역할 전문화: 플래너 / 비평가 / 실행자 / 검증자](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/08-role-specialization/docs/en.md)
- 09 · [병렬 스웜과 네트워크형 아키텍처](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/09-parallel-swarm-networks/docs/en.md)
- 10 · [그룹 채팅과 발화자 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/10-group-chat-speaker-selection/docs/en.md)
- 11 · [핸드오프와 루틴(무상태 오케스트레이션)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/11-handoffs-and-routines/docs/en.md)
- 12 · [A2A: 에이전트 간 프로토콜](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/12-a2a-protocol/docs/en.md)
- 13 · [공유 메모리와 블랙보드 패턴](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/13-shared-memory-blackboard/docs/en.md)
- 14 · [합의와 비잔틴 장애 허용성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/14-consensus-and-bft/docs/en.md)
- 15 · [투표, 자기 일관성, 토론 토폴로지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/15-voting-debate-topology/docs/en.md)
- 16 · [협상과 흥정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/16-negotiation-bargaining/docs/en.md)
- 17 · [생성형 에이전트와 창발 시뮬레이션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/17-generative-agents-simulation/docs/en.md)
- 18 · [마음 이론과 창발적 협력](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/18-theory-of-mind-coordination/docs/en.md)
- 19 · [스웜 최적화(PSO, ACO)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/19-swarm-optimization-pso-aco/docs/en.md)
- 20 · [멀티 에이전트 강화학습: MADDPG, QMIX, MAPPO](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/20-marl-maddpg-qmix-mappo/docs/en.md)
- 21 · [에이전트 경제, 토큰 인센티브, 평판](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/21-agent-economies/docs/en.md)
- 22 · [프로덕션 확장: 큐, 체크포인트, 지속성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/22-production-scaling-queues-checkpoints/docs/en.md)
- 23 · [실패 유형: MAST, 집단사고, 단일 문화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/23-failure-modes-mast-groupthink/docs/en.md)
- 24 · [평가와 협력 벤치마크](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/24-evaluation-coordination-benchmarks/docs/en.md)
- 25 · [사례 연구와 2026년 최신 동향](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/16-multi-agent-and-swarms/25-case-studies-2026-sota/docs/en.md)

</details>

<a id="phase-17"></a>

## 17 · 인프라와 운영

<details markdown="1">
<summary>원문 29편 펼치기</summary>

- 01 · [관리형 LLM 플랫폼: Bedrock, Azure OpenAI, Vertex AI](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/01-managed-llm-platforms/docs/en.md)
- 02 · [추론 플랫폼 경제성: Fireworks, Together, Baseten, Modal](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/02-inference-platform-economics/docs/en.md)
- 03 · [Kubernetes GPU 자동 확장: Karpenter, KAI Scheduler](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/03-gpu-autoscaling-kubernetes/docs/en.md)
- 04 · [서빙 엔진 내부: PagedAttention, 연속 배칭, 청크 프리필](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/04-vllm-serving-internals/docs/en.md)
- 05 · [프로덕션 환경의 EAGLE-3 추측 디코딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/05-eagle3-speculative-decoding/docs/en.md)
- 06 · [프리픽스 캐시 서빙: RadixAttention과 KV 재사용](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/06-sglang-radixattention/docs/en.md)
- 07 · [하드웨어 특화 추론 컴파일: Blackwell의 FP8 및 NVFP4](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/07-tensorrt-llm-blackwell/docs/en.md)
- 08 · [추론 지표: TTFT, TPOT, ITL, Goodput, P99](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/08-inference-metrics-goodput/docs/en.md)
- 09 · [프로덕션 양자화: AWQ, GPTQ, GGUF, FP8, NVFP4](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/09-production-quantization/docs/en.md)
- 10 · [서버리스 LLM의 콜드 스타트 완화](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/10-cold-start-mitigation/docs/en.md)
- 11 · [다중 리전 LLM 서빙과 KV 캐시 지역성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/11-multi-region-kv-locality/docs/en.md)
- 12 · [엣지 추론: ANE, Hexagon, WebGPU, Jetson](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/12-edge-inference/docs/en.md)
- 13 · [LLM 관측 가능성 스택 선택](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/13-llm-observability/docs/en.md)
- 14 · [프롬프트 캐싱과 시맨틱 캐싱의 경제성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/14-prompt-semantic-caching/docs/en.md)
- 15 · [배치 API: 50% 할인이 업계 표준이 되기까지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/15-batch-apis/docs/en.md)
- 16 · [비용 절감 수단으로서의 모델 라우팅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/16-model-routing/docs/en.md)
- 17 · [프리필/디코드 분리: NVIDIA Dynamo와 llm-d](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/17-disaggregated-prefill-decode/docs/en.md)
- 18 · [프로덕션 서빙 스택: KV 오프로딩과 캐시 인식 라우팅](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/18-vllm-production-stack-lmcache/docs/en.md)
- 19 · [AI 게이트웨이: LiteLLM, Portkey, Kong, Bifrost](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/19-ai-gateways/docs/en.md)
- 20 · [섀도, 카나리, 점진적 배포](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/20-shadow-canary-progressive/docs/en.md)
- 21 · [LLM 기능 A/B 테스트: GrowthBook과 Statsig](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/21-ab-testing-llm-features/docs/en.md)
- 22 · [LLM API 부하 테스트: k6, LLMPerf, GenAI-Perf](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/22-load-testing-llm-apis/docs/en.md)
- 23 · [AI를 위한 SRE: 멀티 에이전트 사고 대응](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/23-sre-for-ai/docs/en.md)
- 24 · [프로덕션 LLM 카오스 엔지니어링](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/24-chaos-engineering-llm/docs/en.md)
- 25 · [보안: 시크릿, 개인정보 제거, 감사 로그](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/25-security-secrets-audit/docs/en.md)
- 26 · [컴플라이언스: SOC 2, HIPAA, GDPR, EU AI Act, ISO 42001](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/26-compliance-frameworks/docs/en.md)
- 27 · [LLM FinOps: 단위 경제성과 멀티 테넌트 비용 귀속](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/27-finops-llms/docs/en.md)
- 28 · [셀프 호스팅 서빙 선택: 엔진을 하드웨어와 규모에 맞추기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/28-self-hosted-serving-selection/docs/en.md)
- 29 · [모델 데모 인터페이스: 함수에서 공유 가능한 앱까지](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/17-infrastructure-and-production/29-model-demo-interfaces/docs/en.md)

</details>

<a id="phase-18"></a>

## 18 · 책임 있는 AI와 평가

<details markdown="1">
<summary>원문 30편 펼치기</summary>

- 01 · [정렬 신호로서의 지시 따르기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/01-instruction-following-alignment-signal/docs/en.md)
- 02 · [보상 해킹과 굿하트의 법칙](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/02-reward-hacking-goodhart/docs/en.md)
- 03 · [직접 선호 최적화 계열](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/03-direct-preference-optimization-family/docs/en.md)
- 04 · [RLHF 증폭으로서의 아첨](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/04-sycophancy-rlhf-amplification/docs/en.md)
- 05 · [Constitutional AI와 RLAIF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/05-constitutional-ai-rlaif/docs/en.md)
- 06 · [메사 최적화와 기만적 정렬](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/06-mesa-optimization-deceptive-alignment/docs/en.md)
- 07 · [슬리퍼 에이전트: 지속적인 기만](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/07-sleeper-agents-persistent-deception/docs/en.md)
- 08 · [프런티어 모델의 컨텍스트 내 책략](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/08-in-context-scheming-frontier-models/docs/en.md)
- 09 · [정렬 위장](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/09-alignment-faking/docs/en.md)
- 10 · [AI 제어: 전복 시도에도 유지되는 안전성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/10-ai-control-subversion/docs/en.md)
- 11 · [확장 가능한 감독과 약자에서 강자로](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/11-scalable-oversight-weak-to-strong/docs/en.md)
- 12 · [레드팀 테스트: PAIR와 자동 공격](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/12-red-teaming-pair-automated-attacks/docs/en.md)
- 13 · [다중 샷 탈옥](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/13-many-shot-jailbreaking/docs/en.md)
- 14 · [ASCII 아트와 시각적 탈옥](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/14-ascii-art-visual-jailbreaks/docs/en.md)
- 15 · [간접 프롬프트 인젝션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/15-indirect-prompt-injection/docs/en.md)
- 16 · [레드팀 도구: Garak, Llama Guard, PyRIT](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/16-red-team-tooling-garak-llamaguard-pyrit/docs/en.md)
- 17 · [WMDP와 이중 용도 역량 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/17-wmdp-dual-use-evaluation/docs/en.md)
- 18 · [프런티어 AI 안전 프레임워크: RSP, PF, FSF](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/18-frontier-safety-frameworks-rsp-pf-fsf/docs/en.md)
- 19 · [모델 복지 연구](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/19-model-welfare-research/docs/en.md)
- 20 · [편향과 재현에 따른 피해](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/20-bias-representational-harm/docs/en.md)
- 21 · [공정성 기준: 집단, 개인, 반사실](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/21-fairness-criteria-group-individual-counterfactual/docs/en.md)
- 22 · [LLM을 위한 차등 프라이버시](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/22-differential-privacy-for-llms/docs/en.md)
- 23 · [워터마킹: SynthID, Stable Signature, C2PA](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/23-watermarking-synthid-stable-signature-c2pa/docs/en.md)
- 24 · [규제 체계: EU, 미국, 영국, 한국](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/24-regulatory-frameworks-eu-us-uk-korea/docs/en.md)
- 25 · [EchoLeak과 AI 관련 CVE](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/25-echoleak-cves-for-ai/docs/en.md)
- 26 · [모델 카드, 시스템 카드, 데이터셋 카드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/26-model-system-dataset-cards/docs/en.md)
- 27 · [데이터 출처와 학습 데이터 거버넌스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/27-data-provenance-training-governance/docs/en.md)
- 28 · [정렬 연구 생태계: MATS, Redwood, Apollo, METR](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/28-alignment-research-ecosystem/docs/en.md)
- 29 · [모더레이션 시스템: OpenAI, Perspective, Llama Guard](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/29-moderation-systems-openai-perspective-llamaguard/docs/en.md)
- 30 · [이중 용도 위험: 사이버, 생물, 화학, 핵](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/18-ethics-safety-alignment/30-dual-use-risk-cyber-bio-chem-nuclear/docs/en.md)

</details>

<a id="phase-19"></a>

## 19 · 종합 프로젝트

<details markdown="1">
<summary>원문 85편 펼치기</summary>

- 01 · [터미널 네이티브 코딩 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/01-terminal-native-coding-agent/docs/en.md)
- 02 · [코드베이스 RAG(저장소 간 의미 검색)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/02-rag-over-codebase/docs/en.md)
- 03 · [실시간 음성 비서(ASR → LLM → TTS)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/03-realtime-voice-assistant/docs/en.md)
- 04 · [멀티모달 문서 QA(비전 우선)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/04-multimodal-document-qa/docs/en.md)
- 05 · [자율 연구 에이전트(AI Scientist급)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/05-autonomous-research-agent/docs/en.md)
- 06 · [Kubernetes용 DevOps 문제 해결 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/06-devops-troubleshooting-agent/docs/en.md)
- 07 · [엔드투엔드 미세 조정 파이프라인](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/07-end-to-end-fine-tuning-pipeline/docs/en.md)
- 08 · [규제 산업용 프로덕션 RAG 챗봇](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/08-production-rag-chatbot/docs/en.md)
- 09 · [코드 마이그레이션 에이전트(저장소 단위 업그레이드)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/09-code-migration-agent/docs/en.md)
- 10 · [멀티 에이전트 소프트웨어 엔지니어링 팀](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/10-multi-agent-software-team/docs/en.md)
- 11 · [LLM 관측 가능성 및 평가 대시보드](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/11-llm-observability-dashboard/docs/en.md)
- 12 · [동영상 이해 파이프라인(장면 → QA)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/12-video-understanding-pipeline/docs/en.md)
- 13 · [레지스트리와 거버넌스를 갖춘 무상태 MCP 서버](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/13-mcp-server-with-registry/docs/en.md)
- 14 · [추측 디코딩 추론 서버](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/14-speculative-decoding-server/docs/en.md)
- 15 · [Constitutional AI 안전성 하네스와 레드팀 환경](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/15-constitutional-safety-harness/docs/en.md)
- 16 · [GitHub 이슈에서 PR까지 처리하는 자율 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/16-github-issue-to-pr-agent/docs/en.md)
- 17 · [개인용 AI 튜터(적응형, 멀티모달)](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/17-personal-ai-tutor/docs/en.md)
- 20 · [에이전트 하네스 루프 계약](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/20-agent-harness-loop-contract/docs/en.md)
- 21 · [스키마 검증을 지원하는 도구 레지스트리](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/21-tool-registry-schema-validation/docs/en.md)
- 22 · [줄바꿈 구분 stdio 기반 JSON-RPC 2.0](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/22-jsonrpc-stdio-transport/docs/en.md)
- 23 · [함수 호출 디스패처](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/23-function-call-dispatcher/docs/en.md)
- 24 · [계획-실행 제어 흐름](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/24-plan-execute-control-flow/docs/en.md)
- 25 · [검증 게이트와 관측 예산](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/25-verification-gates-observation-budget/docs/en.md)
- 26 · [거부 목록과 경로 격리를 갖춘 샌드박스 실행기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/26-sandbox-runner-denylist/docs/en.md)
- 27 · [픽스처 작업을 사용하는 평가 하네스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/27-eval-harness-fixture-tasks/docs/en.md)
- 28 · [OTel GenAI 스팬과 Prometheus 메트릭을 활용한 관측 가능성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/28-observability-otel-traces/docs/en.md)
- 29 · [하네스 기반 엔드투엔드 코딩 에이전트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/29-end-to-end-coding-task-demo/docs/en.md)
- 30 · [BPE 토크나이저를 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/30-bpe-tokenizer-from-scratch/docs/en.md)
- 31 · [슬라이딩 윈도를 적용한 토큰화 데이터셋](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/31-tokenized-dataset-sliding-window/docs/en.md)
- 32 · [토큰 임베딩과 위치 임베딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/32-token-positional-embeddings/docs/en.md)
- 33 · [멀티헤드 셀프 어텐션](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/33-multihead-self-attention/docs/en.md)
- 34 · [트랜스포머 블록을 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/34-transformer-block/docs/en.md)
- 35 · [GPT 모델 조립](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/35-gpt-model-assembly/docs/en.md)
- 36 · [학습 루프와 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/36-training-loop-eval/docs/en.md)
- 37 · [사전 학습된 가중치 불러오기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/37-loading-pretrained-weights/docs/en.md)
- 38 · [헤드 교체를 통한 분류기 미세 조정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/38-classifier-finetuning/docs/en.md)
- 39 · [지도 미세 조정을 통한 지시 튜닝](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/39-instruction-tuning-sft/docs/en.md)
- 40 · [직접 선호 최적화를 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/40-dpo-from-scratch/docs/en.md)
- 41 · [전체 평가 파이프라인](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/41-eval-pipeline/docs/en.md)
- 42 · [대규모 코퍼스 다운로더](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/42-large-corpus-downloader/docs/en.md)
- 43 · [HDF5 토큰화 코퍼스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/43-hdf5-tokenized-corpus/docs/en.md)
- 44 · [선형 워밍업을 적용한 코사인 학습률](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/44-cosine-lr-warmup/docs/en.md)
- 45 · [그래디언트 클리핑과 혼합 정밀도](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/45-gradient-clipping-amp/docs/en.md)
- 46 · [그래디언트 누적](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/46-gradient-accumulation/docs/en.md)
- 47 · [체크포인트 저장 및 재개](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/47-checkpoint-save-resume/docs/en.md)
- 48 · [분산 데이터 병렬(DDP)과 FSDP를 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/48-distributed-fsdp-ddp/docs/en.md)
- 49 · [언어 모델 평가 하네스](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/49-lm-eval-harness/docs/en.md)
- 50 · [가설 생성기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/50-hypothesis-generator/docs/en.md)
- 51 · [문헌 검색](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/51-literature-retrieval/docs/en.md)
- 52 · [실험 실행기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/52-experiment-runner/docs/en.md)
- 53 · [결과 평가기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/53-result-evaluator/docs/en.md)
- 54 · [논문 작성기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/54-paper-writer/docs/en.md)
- 55 · [비평 루프](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/55-critic-loop/docs/en.md)
- 56 · [반복 스케줄러](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/56-iteration-scheduler/docs/en.md)
- 57 · [엔드투엔드 연구 데모](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/57-end-to-end-research-demo/docs/en.md)
- 58 · [비전 인코더 패치](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/58-vision-encoder-patches/docs/en.md)
- 59 · [비전 트랜스포머 인코더](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/59-vit-transformer/docs/en.md)
- 60 · [모달리티 정렬을 위한 투영 계층](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/60-projection-layer-modality-align/docs/en.md)
- 61 · [크로스 어텐션 융합](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/61-cross-attention-fusion/docs/en.md)
- 62 · [비전-언어 사전 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/62-vision-language-pretraining/docs/en.md)
- 63 · [멀티모달 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/63-multimodal-eval/docs/en.md)
- 64 · [청킹 전략 비교](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/64-chunking-strategies-advanced/docs/en.md)
- 65 · [BM25와 밀집 임베딩을 활용한 하이브리드 검색](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/65-hybrid-retrieval-bm25-dense/docs/en.md)
- 66 · [크로스 인코더 재순위화 모델](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/66-reranker-cross-encoder/docs/en.md)
- 67 · [쿼리 재작성: HyDE, 다중 쿼리, 분해](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/67-query-rewriting-hyde/docs/en.md)
- 68 · [RAG 평가: 정밀도, 재현율, MRR, nDCG, 충실도, 답변 관련성](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/68-rag-eval-precision-recall/docs/en.md)
- 69 · [엔드투엔드 RAG 시스템](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/69-end-to-end-rag-system/docs/en.md)
- 70 · [작업 명세 형식](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/70-task-spec-format/docs/en.md)
- 71 · [고전적 지표](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/71-classical-metrics/docs/en.md)
- 72 · [코드 실행 지표](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/72-code-exec-metric/docs/en.md)
- 73 · [퍼플렉서티와 보정](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/73-perplexity-calibration/docs/en.md)
- 74 · [리더보드 집계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/74-leaderboard-aggregation/docs/en.md)
- 75 · [엔드투엔드 평가 실행기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/75-end-to-end-eval-runner/docs/en.md)
- 76 · [Collective Ops를 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/76-collective-ops-from-scratch/docs/en.md)
- 77 · [데이터 병렬 DDP를 처음부터 구현](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/77-data-parallel-ddp/docs/en.md)
- 78 · [ZeRO 옵티마이저 상태 샤딩](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/78-zero-parameter-sharding/docs/en.md)
- 79 · [파이프라인 병렬화와 버블 분석](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/79-pipeline-parallel/docs/en.md)
- 80 · [샤딩 체크포인트와 원자적 재개](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/80-checkpoint-sharded-resume/docs/en.md)
- 81 · [엔드투엔드 분산 학습](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/81-end-to-end-distributed-train/docs/en.md)
- 82 · [탈옥 분류 체계](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/82-jailbreak-taxonomy/docs/en.md)
- 83 · [프롬프트 인젝션 탐지기](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/83-prompt-injection-detector/docs/en.md)
- 84 · [거부 응답 평가](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/84-refusal-evaluation/docs/en.md)
- 85 · [콘텐츠 분류기 통합](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/85-content-classifier-integration/docs/en.md)
- 86 · [Constitutional AI 규칙 엔진](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/86-constitutional-rules-engine/docs/en.md)
- 87 · [엔드투엔드 안전성 게이트](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/87-end-to-end-safety-gate/docs/en.md)

</details>
