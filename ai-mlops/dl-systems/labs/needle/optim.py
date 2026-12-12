"""옵티마이저 (05강). 갱신은 그래프 밖(no_grad)에서 numpy로 한다."""
import numpy as np


class Optimizer:
    def __init__(self, params):
        self.params = list(params)

    def reset_grad(self):
        for p in self.params:
            p.grad = None


class SGD(Optimizer):
    """u ← βu + (1-β)∇, θ ← θ - lr·u. weight decay는 ∇에 λθ를 더한다."""

    def __init__(self, params, lr=0.01, momentum=0.0, weight_decay=0.0):
        super().__init__(params)
        self.lr, self.momentum, self.wd = lr, momentum, weight_decay
        self.u = {}

    def step(self):
        for p in self.params:
            if p.grad is None:
                continue
            g = p.grad.cached_data + self.wd * p.cached_data
            u = self.momentum * self.u.get(id(p), 0) + (1 - self.momentum) * g
            self.u[id(p)] = u
            p.cached_data = (p.cached_data - self.lr * u).astype(np.float32)


class Adam(Optimizer):
    """1차·2차 모멘트의 지수 평균 + 편향 보정. 축마다 학습률이 자동 조절된다."""

    def __init__(self, params, lr=0.001, beta1=0.9, beta2=0.999, eps=1e-8, weight_decay=0.0):
        super().__init__(params)
        self.lr, self.b1, self.b2, self.eps, self.wd = lr, beta1, beta2, eps, weight_decay
        self.t, self.m, self.v = 0, {}, {}

    def step(self):
        self.t += 1
        for p in self.params:
            if p.grad is None:
                continue
            g = p.grad.cached_data + self.wd * p.cached_data
            m = self.b1 * self.m.get(id(p), 0) + (1 - self.b1) * g
            v = self.b2 * self.v.get(id(p), 0) + (1 - self.b2) * g * g
            self.m[id(p)], self.v[id(p)] = m, v
            mh, vh = m / (1 - self.b1 ** self.t), v / (1 - self.b2 ** self.t)
            p.cached_data = (p.cached_data - self.lr * mh / (np.sqrt(vh) + self.eps)).astype(np.float32)
