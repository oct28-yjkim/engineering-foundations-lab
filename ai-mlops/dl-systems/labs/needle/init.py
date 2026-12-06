"""가중치 초기화 (05강). 분산을 층마다 유지해야 깊은 망에서도 신호가 살아남는다."""
import math
import numpy as np
from .autograd import Tensor

RNG = np.random.default_rng(0)


def seed(s):
    global RNG
    RNG = np.random.default_rng(s)


def rand(*shape, low=0.0, high=1.0, requires_grad=False):
    return Tensor(RNG.uniform(low, high, shape), requires_grad=requires_grad)


def randn(*shape, mean=0.0, std=1.0, requires_grad=False):
    return Tensor(RNG.normal(mean, std, shape), requires_grad=requires_grad)


def zeros(*shape, requires_grad=False):
    return Tensor(np.zeros(shape), requires_grad=requires_grad)


def ones(*shape, requires_grad=False):
    return Tensor(np.ones(shape), requires_grad=requires_grad)


def xavier_uniform(fan_in, fan_out, gain=1.0, shape=None, **kw):
    a = gain * math.sqrt(6 / (fan_in + fan_out))
    return rand(*(shape or (fan_in, fan_out)), low=-a, high=a, **kw)


def kaiming_uniform(fan_in, fan_out, shape=None, **kw):
    """ReLU용: 분산 2/fan_in. 균등분포 U(-b, b)의 분산은 b²/3 → b = sqrt(6/fan_in)."""
    b = math.sqrt(2) * math.sqrt(3 / fan_in)
    return rand(*(shape or (fan_in, fan_out)), low=-b, high=b, **kw)


def kaiming_normal(fan_in, fan_out, shape=None, **kw):
    return randn(*(shape or (fan_in, fan_out)), std=math.sqrt(2 / fan_in), **kw)
