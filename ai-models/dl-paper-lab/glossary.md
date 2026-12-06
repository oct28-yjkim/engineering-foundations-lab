# DL 논문 실험 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md) · [용어 표준](../../foundations/terminology.md)

강의마다 "1. 쉬운 말로 먼저" 표에 나온 용어를 모았습니다. 비유와 그림은 각 강의에 있습니다. 첫 칸은 본문에서 쓰는 한글 표기, 둘째 칸은 영문입니다.

## 01 역전파와 최적화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 파라미터 | parameter | 학습으로 바뀌는 숫자(조절 손잡이) | [01](lessons/01-backprop-optimization.md#1-쉬운-말로-먼저) |
| 손실 | loss | 예측과 정답의 차이를 숫자 하나로. 낮을수록 좋음 | [01](lessons/01-backprop-optimization.md#1-쉬운-말로-먼저) |
| 순전파 | forward pass | 입력에서 손실까지 값을 계산하며 계산 그래프를 만듦 | [01](lessons/01-backprop-optimization.md#2-2-논리-구조-계산-그래프) |
| 계산 그래프 | computational graph | 어떤 값이 어떤 값으로 만들어졌는지 기록한 방향 그래프 | [01](lessons/01-backprop-optimization.md#2-2-논리-구조-계산-그래프) |
| 역전파 | backpropagation | 연쇄법칙으로 출력에서 입력 순서로 기울기를 계산 | [01](lessons/01-backprop-optimization.md#3-1-학습-한-step) |
| 기울기 | gradient | 파라미터를 조금 바꿨을 때 손실이 변하는 정도 `∂L/∂θ` | [01](lessons/01-backprop-optimization.md#1-쉬운-말로-먼저) |
| 누적 | accumulation | `backward()`가 기울기를 `+=`로 더함. 매 step 비워야 함 | [01](lessons/01-backprop-optimization.md#lab-1-2-기울기는-쌓인다) |
| 중앙차분 | central difference | `(L(θ+ε) − L(θ−ε)) / 2ε`로 기울기를 근사해 자동미분을 검산 | [01](lessons/01-backprop-optimization.md#lab-1-1-손미분-자동미분-중앙차분-맞춰-보기) |
| 옵티마이저 | optimizer | 기울기로 파라미터를 갱신하는 규칙(SGD, 모멘텀, Adam) | [01](lessons/01-backprop-optimization.md#3-2-옵티마이저-세-가지의-갱신식) |
| 옵티마이저 상태 | optimizer state | 모멘텀 속도, Adam의 m·v·step. 체크포인트에 함께 저장 | [01](lessons/01-backprop-optimization.md#2-1-물리-구조-학습-한-step이-쓰는-메모리) |
| 학습률 | learning rate | 한 번 갱신하는 폭의 배율 η | [01](lessons/01-backprop-optimization.md#1-쉬운-말로-먼저) |
| 편향 보정 | bias correction | Adam이 초기 0에서 시작한 m·v를 `1−βᵗ`로 나눠 키우는 것 | [01](lessons/01-backprop-optimization.md#3-2-옵티마이저-세-가지의-갱신식) |
| 포화 | saturation | `tanh` 출력이 ±1에 붙어 미분이 0에 가까운 상태 | [01](lessons/01-backprop-optimization.md#lab-1-3-xor을-실제로-학습하고-zero_grad를-빼서-망가뜨리기) |

## 02 합성곱과 일반화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 합성곱 층 | convolutional layer | 작은 필터를 위치마다 대고 내적. 라이브러리는 상호상관으로 계산 | [02](lessons/02-convolution-regularization.md#1-쉬운-말로-먼저) |
| 상호상관 | cross-correlation | 필터를 뒤집지 않고 대는 계산 | [02](lessons/02-convolution-regularization.md#4-기능-한눈에) |
| 필터 | kernel, filter | 학습되는 작은 가중치 묶음 | [02](lessons/02-convolution-regularization.md#2-1-논리-구조-공유-필터-한-층) |
| 가중치 공유 | weight sharing | 모든 위치에 같은 파라미터 사용 | [02](lessons/02-convolution-regularization.md#2-1-논리-구조-공유-필터-한-층) |
| 패딩 | padding | 경계 밖을 0 등으로 채워 출력 길이를 맞춤 | [02](lessons/02-convolution-regularization.md#1-쉬운-말로-먼저) |
| 등변성 | equivariance | 입력을 밀면 출력도 같이 밀림 | [02](lessons/02-convolution-regularization.md#lab-2-1-출력과-필터-기울기를-손으로-맞추고-경계-찾기) |
| 불변성 | invariance | 입력을 밀어도 출력이 그대로 | [02](lessons/02-convolution-regularization.md#1-쉬운-말로-먼저) |
| Dropout | dropout | 학습 중 확률 p로 값을 0으로, 남은 값은 `1/(1−p)`배 | [02](lessons/02-convolution-regularization.md#lab-2-3-dropout과-batchnorm의-두-얼굴) |
| BatchNorm | batch normalization | 배치 평균·분산으로 정규화. 평가 때는 누적 통계 사용 | [02](lessons/02-convolution-regularization.md#lab-2-3-dropout과-batchnorm의-두-얼굴) |
| 잔차 연결 | residual connection | `h + F(h)`. 기울기가 옆길로 그대로 흐름 | [02](lessons/02-convolution-regularization.md#lab-2-4-잔차-연결이-깊은-층의-기울기를-지키는-것) |
| 학습 모드 · 평가 모드 | train mode · eval mode | Dropout·BatchNorm 동작을 바꾸는 모델 상태 | [02](lessons/02-convolution-regularization.md#3-2-학습-모드와-평가-모드) |

## 03 시퀀스와 어텐션

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 순환 신경망 | recurrent neural network, RNN | 같은 가중치를 매 시점 다시 쓰며 은닉 상태를 넘김 | [03](lessons/03-sequence-attention.md#1-쉬운-말로-먼저) |
| 은닉 상태 | hidden state | 지금까지 본 입력을 담은 고정 크기 벡터 | [03](lessons/03-sequence-attention.md#2-2-논리-구조-펼친-rnn) |
| 펼치기 | unroll | 시점 T개를 T층 신경망처럼 나열 | [03](lessons/03-sequence-attention.md#2-2-논리-구조-펼친-rnn) |
| BPTT | backpropagation through time | 펼친 그래프의 역전파. 같은 가중치에 시점별 기여를 더함 | [03](lessons/03-sequence-attention.md#3-1-순전파와-bptt) |
| 기울기 소실 · 폭발 | vanishing · exploding gradient | 시점을 거슬러 갈수록 기울기가 0이나 무한대로 | [03](lessons/03-sequence-attention.md#lab-3-2-기울기-소실과-폭발을-시점별로-보기) |
| teacher forcing | teacher forcing | 이전 시점 정답 토큰을 입력으로 넣는 학습·평가 방식 | [03](lessons/03-sequence-attention.md#3-2-teacher-forcing과-생성) |
| 생성 | rollout, generation | 모델이 낸 토큰을 다음 입력으로 다시 넣음 | [03](lessons/03-sequence-attention.md#3-2-teacher-forcing과-생성) |
| 인과성 | causality | 시점 t 출력이 t까지의 입력에만 의존 | [03](lessons/03-sequence-attention.md#lab-3-1-rnn-학습-teacher-forcing-생성-인과성) |
| LSTM | long short-term memory | 셀 상태와 게이트로 정보를 오래 유지하는 RNN | [03](lessons/03-sequence-attention.md#1-쉬운-말로-먼저) |
| 인코더-디코더 | encoder-decoder | 입력을 상태로 요약한 뒤 출력 시퀀스를 생성 | [03](lessons/03-sequence-attention.md#2-3-논리-구조-인코더-디코더와-어텐션) |
| 어텐션 | attention | 시점마다 여러 상태의 가중 평균을 새로 계산 | [03](lessons/03-sequence-attention.md#2-3-논리-구조-인코더-디코더와-어텐션) |

## 04 언어 모델에서 LLM으로

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 언어 모델 | language model | 앞 토큰들로 다음 토큰의 확률 분포를 내는 모델 | [04](lessons/04-language-model-bridge.md#1-쉬운-말로-먼저) |
| 토큰 · 어휘 | token · vocabulary | 모델이 다루는 최소 단위와 그 전체 목록 | [04](lessons/04-language-model-bridge.md#1-쉬운-말로-먼저) |
| 임베딩 | embedding | 토큰 ID를 학습되는 실수 벡터로 바꾸는 V×d 표 | [04](lessons/04-language-model-bridge.md#2-1-논리-구조-언어-모델-학습-데이터-흐름) |
| 한 칸 밀기 | label shift | 입력 `x₁…x_(T−1)`, 정답 `x₂…x_T` | [04](lessons/04-language-model-bridge.md#lab-4-1-정답-표-nll퍼플렉서티-인과-마스크-어텐션) |
| NLL | negative log-likelihood | `−log p(정답)`의 평균 | [04](lessons/04-language-model-bridge.md#1-쉬운-말로-먼저) |
| 퍼플렉서티 | perplexity | `exp(평균 NLL)`. 균등 추측이면 어휘 크기 | [04](lessons/04-language-model-bridge.md#lab-4-1-정답-표-nll퍼플렉서티-인과-마스크-어텐션) |
| 셀프 어텐션 | self-attention | 쿼리·키·값으로 시퀀스 안 위치끼리 가중 평균 | [04](lessons/04-language-model-bridge.md#2-2-논리-구조-디코더-전용-transformer-블록) |
| 인과 마스크 | causal mask | 위치 t가 뒤쪽 키를 못 보도록 점수를 −∞로 | [04](lessons/04-language-model-bridge.md#2-2-논리-구조-디코더-전용-transformer-블록) |
| 멀티헤드 | multi-head attention | 어텐션을 여러 부분 공간에서 따로 계산해 이어 붙임 | [04](lessons/04-language-model-bridge.md#2-2-논리-구조-디코더-전용-transformer-블록) |
| KV 캐시 | KV cache | 생성 때 앞 토큰의 키·값을 저장해 재사용 | [04](lessons/04-language-model-bridge.md#3-동작-흐름) |
| 디코더 전용 · 인코더 전용 | decoder-only · encoder-only | GPT류(인과 마스크) · BERT류(양방향) | [04](lessons/04-language-model-bridge.md#1-쉬운-말로-먼저) |
