"""계산 그래프와 역방향 자동미분 (03·04강)."""
import contextlib
import numpy as np

DTYPE = np.float32
_GRAD_ENABLED = [True]
# 노드가 몇 개 만들어졌는지 센다(10강 메모리 실험에서 사용).
STATS = {"nodes": 0}


@contextlib.contextmanager
def no_grad():
    """그래프를 만들지 않는 구간. 평가·옵티마이저 갱신에 사용."""
    old = _GRAD_ENABLED[0]
    _GRAD_ENABLED[0] = False
    try:
        yield
    finally:
        _GRAD_ENABLED[0] = old


class Op:
    """연산 하나. compute는 numpy 배열을, gradient는 Tensor를 다룬다."""

    def __call__(self, *args):
        return Tensor.make_from_op(self, args)

    def compute(self, *args):
        raise NotImplementedError

    def gradient(self, out_grad, node):
        """out_grad(= 출력의 adjoint)를 받아 입력마다 adjoint 기여분을 돌려준다."""
        raise NotImplementedError

    def gradient_as_tuple(self, out_grad, node):
        g = self.gradient(out_grad, node)
        return g if isinstance(g, tuple) else (g,)


class Tensor:
    """값(cached_data)과 만든 연산(op), 입력(inputs)을 기억하는 그래프 노드."""

    def __init__(self, array, requires_grad=True, dtype=DTYPE):
        if isinstance(array, Tensor):
            array = array.cached_data
        self.op = None
        self.inputs = []
        self.cached_data = np.asarray(array, dtype=dtype)
        self.requires_grad = requires_grad
        self.grad = None

    @classmethod
    def make_from_op(cls, op, inputs):
        t = cls.__new__(cls)
        t.op = op
        t.inputs = list(inputs)
        t.grad = None
        t.requires_grad = _GRAD_ENABLED[0] and any(x.requires_grad for x in inputs)
        t.cached_data = op.compute(*[x.cached_data for x in inputs])
        if not t.requires_grad:  # 미분이 필요 없으면 그래프를 끊어 메모리를 아낀다
            t.op, t.inputs = None, []
        else:
            STATS["nodes"] += 1
        return t

    # --- 기본 속성 ---
    def numpy(self):
        return self.cached_data

    @property
    def data(self):
        return self.detach()

    @data.setter
    def data(self, value):
        self.cached_data = np.asarray(value.cached_data if isinstance(value, Tensor) else value, dtype=DTYPE)

    def detach(self):
        return Tensor(self.cached_data, requires_grad=False)

    @property
    def shape(self):
        return self.cached_data.shape

    @property
    def ndim(self):
        return self.cached_data.ndim

    def is_leaf(self):
        return self.op is None

    def __repr__(self):
        return f"Tensor({self.cached_data!r})"

    # --- 역전파 ---
    def backward(self, out_grad=None):
        if out_grad is None:
            out_grad = Tensor(np.ones(self.shape), requires_grad=False)
        compute_gradient_of_variables(self, out_grad)

    # --- 연산자 오버로딩: ops.py를 늦게 불러와 순환 import를 피한다 ---
    def __add__(self, other):
        from . import ops
        return ops.add(self, other) if isinstance(other, Tensor) else ops.add_scalar(self, other)

    __radd__ = __add__

    def __mul__(self, other):
        from . import ops
        return ops.multiply(self, other) if isinstance(other, Tensor) else ops.mul_scalar(self, other)

    __rmul__ = __mul__

    def __sub__(self, other):
        return self + (-other)

    def __rsub__(self, other):
        return (-self) + other

    def __neg__(self):
        from . import ops
        return ops.negate(self)

    def __truediv__(self, other):
        from . import ops
        return ops.divide(self, other) if isinstance(other, Tensor) else ops.div_scalar(self, other)

    def __pow__(self, p):
        from . import ops
        return ops.power_scalar(self, p)

    def __matmul__(self, other):
        from . import ops
        return ops.matmul(self, other)

    def sum(self, axes=None):
        from . import ops
        return ops.summation(self, axes)

    def reshape(self, shape):
        from . import ops
        return ops.reshape(self, shape)

    def broadcast_to(self, shape):
        from . import ops
        return ops.broadcast_to(self, shape)

    def transpose(self, axes=None):
        from . import ops
        return ops.transpose(self, axes)

    @property
    def T(self):
        return self.transpose()


def find_topo_sort(node_list):
    """출력에서 출발한 DFS 후위 순회 = 입력이 항상 먼저 오는 위상 정렬."""
    visited, order = set(), []

    def dfs(n):
        if id(n) in visited:
            return
        visited.add(id(n))
        for x in n.inputs:
            dfs(x)
        order.append(n)

    import sys
    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))
    for n in node_list:
        dfs(n)
    return order


def compute_gradient_of_variables(output, out_grad):
    """역위상 순서로 걸으며 adjoint를 누적한다.

    node_to_grads[v] = v를 쓰는 모든 후속 노드에서 온 부분 adjoint 목록.
    v_bar = 합. 각 입력 k에는 v.op.gradient(v_bar, v)[k]를 보탠다.
    gradient가 Tensor 연산으로 계산되므로 grad도 그래프가 된다(그래프 확장, 04강).
    """
    node_to_grads = {id(output): [out_grad]}
    for node in reversed(find_topo_sort([output])):
        grads = node_to_grads.pop(id(node), None)
        if not grads:
            continue
        v_bar = grads[0]
        for g in grads[1:]:
            v_bar = v_bar + g
        node.grad = v_bar
        if node.op is None:
            continue
        for x, g in zip(node.inputs, node.op.gradient_as_tuple(v_bar, node)):
            if x.requires_grad:
                node_to_grads.setdefault(id(x), []).append(g)
