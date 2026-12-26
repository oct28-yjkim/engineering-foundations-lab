# DL 시스템 LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 미분 계산을 그래프로 표현해 여러 경로가 하나의 기울기에 미치는 영향을 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 직접 계산한 미분값을 자동 미분과 대조하고 텐서 모양과 누적된 경로를 확인합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 이 폴더의 **needle-mini**(`needle/`, numpy만 쓰는 약 1,100줄 축소판 needle)와 명령 하나 [dls.py](dls.py)로 돌아갑니다. GPU·API 키·인터넷 다운로드가 필요 없고 **비용은 0원**입니다. 데이터는 작은 합성 데이터(나선, 막대 이미지, 비트열, 사인파)라 노트북 CPU로 명령마다 수 초~수십 초면 끝납니다.

## 준비

Ubuntu 22.04/24.04, Amazon Linux 2023 공용. 저장소 루트에서:

```bash
source ai-mlops/dl-systems/labs/env.sh
dls list
```

- python3: Ubuntu `sudo apt-get install -y python3`, Amazon Linux `sudo dnf install -y python3`.
- numpy: `python3 -m pip install --user numpy==2.5.3` (Ubuntu 24.04는 `sudo apt-get install -y python3-numpy`).

## needle-mini 구성

| 파일 | 원 과제 | 내용 |
| --- | --- | --- |
| `needle/autograd.py` | HW1 | Tensor(cached_data, op, inputs, grad), 역위상 정렬, backward, no_grad, 노드 수 통계 |
| `needle/ops.py` | HW1·HW4 | 연산마다 compute(numpy) + gradient(Tensor 연산). conv(im2col), split, logsumexp 등 |
| `needle/nn.py` | HW2·HW4 | Module, Linear, ReLU, LayerNorm·BatchNorm, Dropout, Residual, Conv, RNNCell·LSTMCell, SelfAttention |
| `needle/optim.py` | HW2 | SGD(모멘텀, weight decay), Adam |
| `needle/init.py` | HW2 | uniform·normal, Xavier·Kaiming |
| `needle/data.py` | HW2 | DataLoader, 합성 데이터(spirals, bars, first_bit, reverse_task) |
| `needle/ndarray.py` | HW3 | shape·strides·offset으로 transpose·broadcast·slice·compact를 보여 주는 파이썬 축소판 |

## 명령 목록

| 강의 | 명령 | 무엇을 보나 |
| --- | --- | --- |
| 01 | `dls softmax --lr 5` | 소프트맥스 회귀, 학습률 효과 |
| 02 | `dls backprop` | 손 역전파 2층망 + 수치 미분 검증 |
| 03 | `dls trace` | 순방향 값과 adjoint 표 |
| 04 | `dls autodiff`, `dls leak` | 2차 미분(그래프 확장), 그래프 누수 |
| 05 | `dls init`, `dls optim` | 초기화 분산별 활성값, GD·모멘텀·Adam |
| 06 | `dls mlp`, `dls norm`, `dls modes` | 모듈·옵티마이저, LayerNorm 효과, train/eval 차이 |
| 07 | `dls strides`, `dls matmul`, `dls gpu` | strides 뷰, 타일링, 공유 메모리 읽기 수 |
| 08 | `dls conv`, `dls cnn` | im2col·역방향 검증, 이동 불변성 |
| 09 | `dls rnn --length 20 --epochs 40`, `dls vanish`, `dls tbptt` | RNN·LSTM 장거리 기억, 기울기 소멸, 잘린 BPTT |
| 10 | `dls attention --pos 0`, `dls attention --causal 1`, `dls mha` | 위치 인코딩·인과 마스크 효과, 멀티헤드 reshape |
| 11 | `dls memory`, `dls allreduce` | 체크포인팅 O(√N), 7B 메모리, 데이터 병렬 통신량 |
| 12 | `dls gan`, `dls gan --saturating 1` | 1차원 GAN, 생성기 손실 비교 |
| 13 | `dls finetune`, `dls quantize --bits 4` | 머리만·LoRA·전체 학습, 양자화 |

각 명령은 `--help`로 인자를 봅니다. 예: `dls rnn --help`.

## 검증

저장소 루트에서 공통 러너로 실행합니다([LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-mlops/dl-systems           # 00~13 전체(약 1분): 블록 실행 + 예상 출력 비교 + gradcheck
python3 scripts/lab_run.py ai-mlops/dl-systems 09 10     # 일부 강의만
python3 scripts/lab_run.py ai-mlops/dl-systems --mode smoke   # lab_up → lab_check → lab_down
```

- `env.sh`의 `lab_check`는 `gradcheck.py`(needle-mini 연산·모듈 20개의 기울기를 float64 중앙 차분과 비교)와 `dls backprop`을 돌립니다.
- 강의의 **예상 출력** 블록은 러너가 실제 출력과 비교합니다. 손실·오차 같은 소수 값은 CPU·BLAS마다 끝자리가 달라 비교에서 가립니다(`lab.yaml`의 `runner.masks`).
