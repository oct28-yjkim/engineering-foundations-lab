"""needle-mini: CMU 10-414 과제의 needle을 numpy 한 겹으로 줄인 학습용 프레임워크.

구성 (원 과제와 같은 이름을 씁니다):
  autograd.py  Tensor, Op, 역방향 자동미분(위상 정렬 + adjoint 누적)
  ops.py       연산마다 compute(순방향, numpy)와 gradient(역방향, Tensor 연산)
  init.py      xavier·kaiming 초기화
  nn.py        Module, Linear, BatchNorm, LayerNorm, Dropout, Conv, RNN, LSTM, Attention
  optim.py     SGD(모멘텀·weight decay), Adam
  ndarray.py   strides로 reshape·transpose·broadcast를 "복사 없이" 하는 배열(07강)
  data.py      외부 다운로드 없이 만드는 합성 데이터셋과 DataLoader
"""
from .autograd import Tensor, no_grad
from . import ops, init, nn, optim, data
from .ops import *  # noqa: F401,F403
