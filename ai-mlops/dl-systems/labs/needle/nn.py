"""신경망 라이브러리 추상화 (06강): Parameter · Module · 손실 · 정규화 · 층."""
import math
import numpy as np
from .autograd import Tensor
from . import ops, init


class Parameter(Tensor):
    """학습 대상이라는 표시만 붙은 Tensor."""


def _unpack_params(value):
    if isinstance(value, Parameter):
        return [value]
    if isinstance(value, Module):
        return value.parameters()
    if isinstance(value, dict):
        return [p for v in value.values() for p in _unpack_params(v)]
    if isinstance(value, (list, tuple)):
        return [p for v in value for p in _unpack_params(v)]
    return []


def _children(value):
    if isinstance(value, Module):
        return [value] + [m for v in value.__dict__.values() for m in _children(v)]
    if isinstance(value, dict):
        return [m for v in value.values() for m in _children(v)]
    if isinstance(value, (list, tuple)):
        return [m for v in value for m in _children(v)]
    return []


class Module:
    def __init__(self):
        self.training = True

    def parameters(self):
        return _unpack_params(self.__dict__)

    def modules(self):
        return _children(self.__dict__)

    def train(self):
        self.training = True
        for m in self.modules():
            m.training = True
        return self

    def eval(self):
        self.training = False
        for m in self.modules():
            m.training = False
        return self

    def __call__(self, *args):
        return self.forward(*args)


class Identity(Module):
    def forward(self, x):
        return x


class Linear(Module):
    def __init__(self, in_features, out_features, bias=True):
        super().__init__()
        self.weight = Parameter(init.kaiming_uniform(in_features, out_features))
        self.bias = Parameter(init.kaiming_uniform(out_features, 1).reshape((1, out_features))) if bias else None

    def forward(self, x):
        y = x @ self.weight
        if self.bias is not None:
            y = y + ops.broadcast_to(self.bias, y.shape) if y.ndim == 2 else y + ops.broadcast_to(
                ops.reshape(self.bias, (1,) * (y.ndim - 1) + (self.bias.shape[1],)), y.shape)
        return y


class Flatten(Module):
    def forward(self, x):
        return ops.reshape(x, (x.shape[0], int(np.prod(x.shape[1:]))))


class ReLU(Module):
    def forward(self, x):
        return ops.relu(x)


class Tanh(Module):
    def forward(self, x):
        return ops.tanh(x)


class Sequential(Module):
    def __init__(self, *modules):
        super().__init__()
        self.modules_list = list(modules)

    def forward(self, x):
        for m in self.modules_list:
            x = m(x)
        return x


class Residual(Module):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def forward(self, x):
        return self.fn(x) + x


class SoftmaxLoss(Module):
    """평균 교차 엔트로피 = mean(logsumexp(z) - z_y). one-hot과 곱해 z_y를 뽑는다."""

    def forward(self, logits, y):
        n, k = logits.shape
        y_one_hot = Tensor(np.eye(k, dtype=np.float32)[np.asarray(y, dtype=int)], requires_grad=False)
        zy = ops.summation(logits * y_one_hot, axes=(1,))
        return ops.summation(ops.logsumexp(logits, axes=(1,)) - zy) / n


class BatchNorm1d(Module):
    """배치 축으로 정규화. 평가 때는 학습 중 모은 이동 평균을 쓴다(학습·평가 동작이 다름)."""

    def __init__(self, dim, eps=1e-5, momentum=0.1):
        super().__init__()
        self.dim, self.eps, self.momentum = dim, eps, momentum
        self.weight = Parameter(np.ones((1, dim)))
        self.bias = Parameter(np.zeros((1, dim)))
        self.running_mean = np.zeros(dim, dtype=np.float32)
        self.running_var = np.ones(dim, dtype=np.float32)

    def forward(self, x):
        n = x.shape[0]
        if self.training:
            mean = ops.summation(x, (0,)) / n
            xc = x - ops.broadcast_to(ops.reshape(mean, (1, self.dim)), x.shape)
            var = ops.summation(xc * xc, (0,)) / n
            m = self.momentum
            self.running_mean = (1 - m) * self.running_mean + m * mean.numpy()
            self.running_var = (1 - m) * self.running_var + m * var.numpy()
        else:
            mean, var = Tensor(self.running_mean, requires_grad=False), Tensor(self.running_var, requires_grad=False)
            xc = x - ops.broadcast_to(ops.reshape(mean, (1, self.dim)), x.shape)
        std = ops.broadcast_to(ops.reshape((var + self.eps) ** 0.5, (1, self.dim)), x.shape)
        return ops.broadcast_to(self.weight, x.shape) * (xc / std) + ops.broadcast_to(self.bias, x.shape)


class LayerNorm1d(Module):
    """샘플마다 특징 축으로 정규화. 학습·평가 동작이 같다(트랜스포머가 쓰는 쪽)."""

    def __init__(self, dim, eps=1e-5):
        super().__init__()
        self.dim, self.eps = dim, eps
        self.weight = Parameter(np.ones((1, dim)))
        self.bias = Parameter(np.zeros((1, dim)))

    def forward(self, x):
        n, d = x.shape
        mean = ops.broadcast_to(ops.reshape(ops.summation(x, (1,)) / d, (n, 1)), x.shape)
        xc = x - mean
        var = ops.broadcast_to(ops.reshape(ops.summation(xc * xc, (1,)) / d, (n, 1)), x.shape)
        return ops.broadcast_to(self.weight, x.shape) * xc / (var + self.eps) ** 0.5 + ops.broadcast_to(self.bias, x.shape)


class Dropout(Module):
    """학습 때만 p 확률로 0, 살아남은 값은 1/(1-p)배(기댓값 유지)."""

    def __init__(self, p=0.5):
        super().__init__()
        self.p = p

    def forward(self, x):
        if not self.training or self.p == 0:
            return x
        mask = (init.RNG.random(x.shape) > self.p).astype(np.float32) / (1 - self.p)
        return x * Tensor(mask, requires_grad=False)


class Conv(Module):
    """NCHW 입력을 받아 NHWC로 바꿔 ops.conv를 부르고 다시 NCHW로(needle HW4와 같은 규약)."""

    def __init__(self, cin, cout, kernel_size, stride=1, bias=True):
        super().__init__()
        k = kernel_size
        self.stride, self.padding = stride, k // 2
        self.weight = Parameter(init.kaiming_uniform(cin * k * k, cout * k * k, shape=(k, k, cin, cout)))
        b = 1 / math.sqrt(cin * k * k)
        self.bias = Parameter(init.rand(cout, low=-b, high=b)) if bias else None

    def forward(self, x):  # x: N C H W
        xh = ops.transpose(ops.transpose(x, (1, 2)), (2, 3))  # N H W C
        y = ops.conv(xh, self.weight, self.stride, self.padding)
        if self.bias is not None:
            y = y + ops.broadcast_to(ops.reshape(self.bias, (1, 1, 1, self.bias.shape[0])), y.shape)
        return ops.transpose(ops.transpose(y, (2, 3)), (1, 2))  # N C H W


class RNNCell(Module):
    """h' = tanh(x W_ih + h W_hh + b)."""

    def __init__(self, input_size, hidden_size):
        super().__init__()
        b = 1 / math.sqrt(hidden_size)
        self.W_ih = Parameter(init.rand(input_size, hidden_size, low=-b, high=b))
        self.W_hh = Parameter(init.rand(hidden_size, hidden_size, low=-b, high=b))
        self.bias = Parameter(init.rand(1, hidden_size, low=-b, high=b))
        self.hidden_size = hidden_size

    def forward(self, x, h):
        z = x @ self.W_ih + h @ self.W_hh
        return ops.tanh(z + ops.broadcast_to(self.bias, z.shape))


class LSTMCell(Module):
    """게이트 4개(i, f, g, o). 셀 상태 c는 '덧셈'으로만 갱신돼 기울기가 오래 산다."""

    def __init__(self, input_size, hidden_size):
        super().__init__()
        b = 1 / math.sqrt(hidden_size)
        self.W_ih = Parameter(init.rand(input_size, 4 * hidden_size, low=-b, high=b))
        self.W_hh = Parameter(init.rand(hidden_size, 4 * hidden_size, low=-b, high=b))
        bias = init.rand(1, 4 * hidden_size, low=-b, high=b).numpy().copy()
        bias[:, hidden_size:2 * hidden_size] += 1.0  # forget 게이트를 열어 두고 시작
        self.bias = Parameter(bias)
        self.hidden_size = hidden_size

    def forward(self, x, state):
        h, c = state
        n, H = h.shape[0], self.hidden_size
        z = x @ self.W_ih + h @ self.W_hh
        z = z + ops.broadcast_to(self.bias, z.shape)
        parts = ops.split(ops.reshape(z, (n, 4, H)), axis=1)
        i, f, g, o = ops.sigmoid(parts[0]), ops.sigmoid(parts[1]), ops.tanh(parts[2]), ops.sigmoid(parts[3])
        c = f * c + i * g
        return o * ops.tanh(c), c


class Embedding(Module):
    def __init__(self, num, dim):
        super().__init__()
        self.weight = Parameter(init.randn(num, dim))
        self.num = num

    def forward(self, idx):  # idx: numpy 정수 배열 (N, T)
        n, t = idx.shape
        one_hot = Tensor(np.eye(self.num, dtype=np.float32)[idx.reshape(-1)], requires_grad=False)
        return ops.reshape(one_hot @ self.weight, (n, t, self.weight.shape[1]))


def softmax_last(z):
    """마지막 축 softmax. logsumexp를 빼서 안정적으로 계산."""
    shape = z.shape
    lse = ops.logsumexp(z, axes=(len(shape) - 1,))
    return ops.exp(z - ops.broadcast_to(ops.reshape(lse, shape[:-1] + (1,)), shape))


class SelfAttention(Module):
    """단일 헤드 셀프 어텐션. causal=True면 미래 위치를 -inf로 가린다(10강)."""

    def __init__(self, dim, causal=False):
        super().__init__()
        self.q, self.k, self.v = Linear(dim, dim, bias=False), Linear(dim, dim, bias=False), Linear(dim, dim, bias=False)
        self.dim, self.causal = dim, causal
        self.last_weights = None

    def forward(self, x):  # x: N T D
        n, t, d = x.shape
        q, k, v = self.q(x), self.k(x), self.v(x)
        scores = (q @ ops.transpose(k)) / math.sqrt(d)  # N T T
        if self.causal:
            mask = np.triu(np.full((t, t), -1e9, dtype=np.float32), 1)
            scores = scores + Tensor(np.broadcast_to(mask, scores.shape), requires_grad=False)
        w = softmax_last(scores)
        self.last_weights = w.numpy()
        return w @ v


class GlobalAvgPool(Module):
    """N C H W → N C. 위치마다 같은 필터 출력을 평균내 '어디 있든' 같은 특징이 된다."""

    def forward(self, x):
        n, c, h, w = x.shape
        return ops.summation(x, (2, 3)) / (h * w)
