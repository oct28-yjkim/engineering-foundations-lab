"""합성 데이터셋과 DataLoader. 인터넷 다운로드 없이 매번 같은 데이터를 만든다."""
import numpy as np


def spirals(n_per_class=200, classes=3, noise=0.2, seed=0):
    """나선 k개. 선형 분류기로는 못 풀고 은닉층이 있어야 풀린다."""
    rng = np.random.default_rng(seed)
    X, y = [], []
    for c in range(classes):
        r = np.linspace(0.05, 1, n_per_class)
        t = np.linspace(c * 4, (c + 1) * 4, n_per_class) + rng.normal(0, noise, n_per_class)
        X.append(np.c_[r * np.sin(t), r * np.cos(t)])
        y.append(np.full(n_per_class, c))
    X, y = np.concatenate(X).astype(np.float32), np.concatenate(y)
    idx = rng.permutation(len(y))
    return X[idx], y[idx]


def bars(n=1200, size=8, noise=0.3, seed=0, positions=None):
    """8x8 흑백 이미지 4종: 가로줄, 세로줄, 대각선, 역대각선. 위치는 무작위.

    MLP는 위치가 바뀌면 다시 배워야 하지만 CNN은 같은 필터를 재사용한다(08강).
    positions=(lo, hi)면 가로·세로줄이 lo..hi-1 행·열에만 나온다(학습/평가 위치를 나누는 실험).
    """
    lo, hi = positions or (1, size - 1)
    rng = np.random.default_rng(seed)
    X = rng.normal(0, noise, (n, size, size, 1)).astype(np.float32)
    y = rng.integers(0, 4, n)
    for i in range(n):
        k = rng.integers(lo, hi)
        if y[i] == 0:
            X[i, k, :, 0] += 1
        elif y[i] == 1:
            X[i, :, k, 0] += 1
        elif y[i] == 2:
            X[i, np.arange(size), np.arange(size), 0] += 1
        else:
            X[i, np.arange(size), size - 1 - np.arange(size), 0] += 1
    return X, y


def parity(n=2000, length=12, seed=0):
    """0/1 수열과 '지금까지 1이 짝수 개인가' 라벨. 긴 의존성을 기억해야 한다(09강)."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 2, (n, length))
    y = np.cumsum(X, axis=1) % 2
    return X.astype(np.float32), y


def first_bit(n=1000, length=20, seed=0):
    """0/1 수열과 '맨 처음 값' 라벨. 뒤에 오는 잡음을 견디며 오래 기억해야 한다(09강)."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 2, (n, length))
    return X.astype(np.float32), X[:, 0].copy()


def reverse_task(n=2000, length=6, vocab=8, seed=0):
    """입력 수열을 뒤집어 출력. 어텐션이 "어디를 볼지"를 배워야 풀린다(10강)."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, vocab, (n, length))
    return X, X[:, ::-1].copy()


class DataLoader:
    def __init__(self, X, y, batch_size=64, shuffle=True, seed=0):
        self.X, self.y, self.bs, self.shuffle = X, y, batch_size, shuffle
        self.rng = np.random.default_rng(seed)

    def __iter__(self):
        idx = self.rng.permutation(len(self.y)) if self.shuffle else np.arange(len(self.y))
        for i in range(0, len(idx), self.bs):
            j = idx[i:i + self.bs]
            yield self.X[j], self.y[j]
