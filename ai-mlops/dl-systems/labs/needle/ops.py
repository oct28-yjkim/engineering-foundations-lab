"""연산 정의. 각 Op = compute(numpy로 순방향) + gradient(Tensor로 역방향).

gradient 안에서도 Tensor 연산만 쓰므로, 미분 결과 자체가 다시 미분 가능한 그래프가 된다.
예외: Conv·MaxPool 같은 무거운 연산은 numpy로 직접 계산한 값을 상수 Tensor로 돌려준다(2차 미분 불가).
"""
import numpy as np
from .autograd import Op, Tensor


def _const(a):
    return Tensor(a, requires_grad=False)


class EWiseAdd(Op):
    def compute(self, a, b):
        return a + b

    def gradient(self, g, node):
        return g, g


class AddScalar(Op):
    def __init__(self, s):
        self.s = s

    def compute(self, a):
        return (a + self.s).astype(a.dtype)

    def gradient(self, g, node):
        return g


class EWiseMul(Op):
    def compute(self, a, b):
        return a * b

    def gradient(self, g, node):
        a, b = node.inputs
        return g * b, g * a


class MulScalar(Op):
    def __init__(self, s):
        self.s = s

    def compute(self, a):
        return (a * self.s).astype(a.dtype)

    def gradient(self, g, node):
        return g * self.s


class PowerScalar(Op):
    def __init__(self, p):
        self.p = p

    def compute(self, a):
        return np.power(a, self.p).astype(a.dtype)

    def gradient(self, g, node):
        a = node.inputs[0]
        return g * self.p * a ** (self.p - 1)


class EWiseDiv(Op):
    def compute(self, a, b):
        return a / b

    def gradient(self, g, node):
        a, b = node.inputs
        return g / b, -g * a / (b * b)


class DivScalar(Op):
    def __init__(self, s):
        self.s = s

    def compute(self, a):
        return (a / self.s).astype(a.dtype)

    def gradient(self, g, node):
        return g / self.s


class Negate(Op):
    def compute(self, a):
        return -a

    def gradient(self, g, node):
        return -g


class Transpose(Op):
    """axes=None이면 마지막 두 축을 바꾼다(needle 규약)."""

    def __init__(self, axes=None):
        self.axes = axes

    def _perm(self, nd):
        perm = list(range(nd))
        i, j = self.axes if self.axes else (nd - 2, nd - 1)
        perm[i], perm[j] = perm[j], perm[i]
        return perm

    def compute(self, a):
        return np.transpose(a, self._perm(a.ndim))

    def gradient(self, g, node):
        return transpose(g, self.axes)


class Reshape(Op):
    def __init__(self, shape):
        self.shape = tuple(shape)

    def compute(self, a):
        return np.reshape(a, self.shape)

    def gradient(self, g, node):
        return reshape(g, node.inputs[0].shape)


class BroadcastTo(Op):
    """복사해 늘린 축은 역방향에서 합쳐야 한다(같은 값이 여러 곳에 쓰였으므로)."""

    def __init__(self, shape):
        self.shape = tuple(shape)

    def compute(self, a):
        return np.broadcast_to(a, self.shape).copy()

    def gradient(self, g, node):
        in_shape = node.inputs[0].shape
        lead = len(self.shape) - len(in_shape)
        axes = tuple(range(lead)) + tuple(
            i + lead for i, d in enumerate(in_shape) if d == 1 and self.shape[i + lead] != 1)
        out = summation(g, axes) if axes else g
        return reshape(out, in_shape)


class Summation(Op):
    def __init__(self, axes=None):
        self.axes = (axes,) if isinstance(axes, int) else axes

    def compute(self, a):
        return np.sum(a, axis=self.axes).astype(a.dtype)

    def gradient(self, g, node):
        in_shape = node.inputs[0].shape
        keep = list(in_shape)
        for ax in (self.axes if self.axes is not None else range(len(in_shape))):
            keep[ax] = 1
        return broadcast_to(reshape(g, keep), in_shape)


class MatMul(Op):
    def compute(self, a, b):
        return a @ b

    def gradient(self, g, node):
        a, b = node.inputs
        ga, gb = g @ transpose(b), transpose(a) @ g
        # 배치 matmul에서 브로드캐스트된 앞쪽 축은 합친다
        if len(ga.shape) > len(a.shape):
            ga = summation(ga, tuple(range(len(ga.shape) - len(a.shape))))
        if len(gb.shape) > len(b.shape):
            gb = summation(gb, tuple(range(len(gb.shape) - len(b.shape))))
        return ga, gb


class Log(Op):
    def compute(self, a):
        return np.log(a)

    def gradient(self, g, node):
        return g / node.inputs[0]


class Exp(Op):
    def compute(self, a):
        return np.exp(a)

    def gradient(self, g, node):
        return g * node  # d/dx e^x = e^x, 이미 계산된 출력을 재사용


class Sin(Op):
    def compute(self, a):
        return np.sin(a)

    def gradient(self, g, node):
        return g * cos(node.inputs[0])


class Cos(Op):
    def compute(self, a):
        return np.cos(a)

    def gradient(self, g, node):
        return -g * sin(node.inputs[0])


class ReLU(Op):
    def compute(self, a):
        return np.maximum(a, 0)

    def gradient(self, g, node):
        return g * _const(node.inputs[0].cached_data > 0)


class Tanh(Op):
    def compute(self, a):
        return np.tanh(a)

    def gradient(self, g, node):
        return g * (1 - node * node)


class Sigmoid(Op):
    def compute(self, a):
        return (1 / (1 + np.exp(-a))).astype(a.dtype)

    def gradient(self, g, node):
        return g * node * (1 - node)


class LogSumExp(Op):
    """log Σ exp(z). 최댓값을 빼서 overflow를 막는다(수치 안정)."""

    def __init__(self, axes=None):
        self.axes = (axes,) if isinstance(axes, int) else axes

    def compute(self, z):
        m = np.max(z, axis=self.axes, keepdims=True)
        out = np.log(np.sum(np.exp(z - m), axis=self.axes, keepdims=True)) + m
        return np.squeeze(out, axis=self.axes) if self.axes is not None else out.reshape(())

    def gradient(self, g, node):
        z = node.inputs[0]
        keep = list(z.shape)
        for ax in (self.axes if self.axes is not None else range(len(keep))):
            keep[ax] = 1
        # d/dz = softmax(z) = exp(z - lse)
        sm = exp(z - broadcast_to(reshape(node, keep), z.shape))
        return broadcast_to(reshape(g, keep), z.shape) * sm


class Stack(Op):
    def __init__(self, axis):
        self.axis = axis

    def __call__(self, tensors):
        return Tensor.make_from_op(self, list(tensors))

    def compute(self, *arrays):
        return np.stack(arrays, axis=self.axis)

    def gradient(self, g, node):
        return tuple(Slice(self.axis, i)(g) for i in range(len(node.inputs)))


class Slice(Op):
    """axis 방향 i번째 조각(그 축은 사라짐)."""

    def __init__(self, axis, i):
        self.axis, self.i = axis, i

    def compute(self, a):
        return np.take(a, self.i, axis=self.axis)

    def gradient(self, g, node):
        n = node.inputs[0].shape[self.axis]
        z = _const(np.zeros(g.shape, dtype=g.cached_data.dtype))
        return Stack(self.axis)([g if k == self.i else z for k in range(n)])


class Conv(Op):
    """NHWC 2D 합성곱. im2col(strides 뷰) + 행렬곱 한 번으로 계산한다(08강).

    역방향은 numpy로 직접 계산해 상수 Tensor로 돌려준다(2차 미분 미지원).
    """

    def __init__(self, stride=1, padding=0):
        self.stride, self.padding = stride, padding

    @staticmethod
    def im2col(x, k, s):
        n, h, w, c = x.shape
        ns, hs, ws, cs = x.strides
        ho, wo = (h - k) // s + 1, (w - k) // s + 1
        cols = np.lib.stride_tricks.as_strided(
            x, shape=(n, ho, wo, k, k, c), strides=(ns, hs * s, ws * s, hs, ws, cs))
        return cols, ho, wo

    def compute(self, x, w):
        p, s = self.padding, self.stride
        x = np.pad(x, ((0, 0), (p, p), (p, p), (0, 0)))
        k, _, cin, cout = w.shape
        cols, ho, wo = self.im2col(x, k, s)
        n = x.shape[0]
        out = cols.reshape(n * ho * wo, k * k * cin) @ w.reshape(k * k * cin, cout)
        return out.reshape(n, ho, wo, cout)

    def gradient(self, g, node):
        x, w = (t.cached_data for t in node.inputs)
        p, s = self.padding, self.stride
        xp = np.pad(x, ((0, 0), (p, p), (p, p), (0, 0)))
        k, _, cin, cout = w.shape
        cols, ho, wo = self.im2col(xp, k, s)
        n = x.shape[0]
        gm = g.cached_data.reshape(n * ho * wo, cout)
        gw = (cols.reshape(n * ho * wo, -1).T @ gm).reshape(w.shape)
        gcols = (gm @ w.reshape(-1, cout).T).reshape(n, ho, wo, k, k, cin)
        gx = np.zeros_like(xp)
        for i in range(k):  # col2im: 겹친 창의 기울기를 원래 위치에 더한다
            for j in range(k):
                gx[:, i:i + s * ho:s, j:j + s * wo:s, :] += gcols[:, :, :, i, j, :]
        gx = gx[:, p:p + x.shape[1], p:p + x.shape[2], :]
        return _const(gx), _const(gw)


# 함수형 이름 (needle 과제와 같은 이름)
def add(a, b): return EWiseAdd()(a, b)
def add_scalar(a, s): return AddScalar(s)(a)
def multiply(a, b): return EWiseMul()(a, b)
def mul_scalar(a, s): return MulScalar(s)(a)
def power_scalar(a, p): return PowerScalar(p)(a)
def divide(a, b): return EWiseDiv()(a, b)
def div_scalar(a, s): return DivScalar(s)(a)
def negate(a): return Negate()(a)
def transpose(a, axes=None): return Transpose(axes)(a)
def reshape(a, shape): return Reshape(shape)(a)
def broadcast_to(a, shape): return BroadcastTo(shape)(a)
def summation(a, axes=None): return Summation(axes)(a)
def matmul(a, b): return MatMul()(a, b)
def log(a): return Log()(a)
def exp(a): return Exp()(a)
def sin(a): return Sin()(a)
def cos(a): return Cos()(a)
def relu(a): return ReLU()(a)
def tanh(a): return Tanh()(a)
def sigmoid(a): return Sigmoid()(a)
def logsumexp(a, axes=None): return LogSumExp(axes)(a)
def stack(tensors, axis=0): return Stack(axis)(tensors)
def split(a, axis=0): return tuple(Slice(axis, i)(a) for i in range(a.shape[axis]))
def conv(x, w, stride=1, padding=0): return Conv(stride, padding)(x, w)

__all__ = [n for n in list(globals()) if n.islower() and not n.startswith("_") and n not in ("np",)]
