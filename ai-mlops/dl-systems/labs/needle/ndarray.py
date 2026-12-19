"""strides 기반 N차원 배열 (07강 "Hardware Acceleration"·HW3의 NDArray를 파이썬으로 축소).

메모리는 1차원 handle(평평한 list) 하나. shape·strides·offset 세 값만 바꿔서
reshape·permute·broadcast_to·슬라이싱을 데이터 복사 없이 표현한다.
연속 메모리가 필요한 연산(원소별 연산, matmul) 직전에만 compact()로 복사한다.
"""
import itertools
import math


def compact_strides(shape):
    """행 우선(C order) 연속 배열의 strides. 마지막 축이 1."""
    s, out = 1, []
    for d in reversed(shape):
        out.append(s)
        s *= d
    return tuple(reversed(out))


class NDArray:
    COPIES = 0  # compact()가 실제로 복사한 횟수

    def __init__(self, handle, shape, strides=None, offset=0):
        self.handle, self.shape = handle, tuple(shape)
        self.strides = tuple(strides) if strides is not None else compact_strides(shape)
        self.offset = offset

    @classmethod
    def arange(cls, *shape):
        return cls(list(range(math.prod(shape))), shape)

    def is_compact(self):
        return self.strides == compact_strides(self.shape) and self.offset == 0 and len(self.handle) == math.prod(self.shape)

    def _index(self, idx):
        return self.offset + sum(i * s for i, s in zip(idx, self.strides))

    def compact(self):
        if self.is_compact():
            return self
        NDArray.COPIES += 1
        data = [self.handle[self._index(i)] for i in itertools.product(*map(range, self.shape))]
        return NDArray(data, self.shape)

    def tolist(self):
        flat = self.compact().handle

        def build(dim, start):
            if dim == len(self.shape):
                return flat[start]
            step = math.prod(self.shape[dim + 1:])
            return [build(dim + 1, start + k * step) for k in range(self.shape[dim])]
        return build(0, 0)

    # --- 복사 없는 뷰 ---
    def reshape(self, shape):
        assert math.prod(shape) == math.prod(self.shape), "원소 수가 같아야 합니다"
        if not self.is_compact():
            raise ValueError("연속 메모리가 아니면 reshape 전에 compact()가 필요합니다")
        return NDArray(self.handle, shape)

    def permute(self, axes):
        return NDArray(self.handle, [self.shape[a] for a in axes], [self.strides[a] for a in axes], self.offset)

    def broadcast_to(self, shape):
        """크기 1인 축의 stride를 0으로: 같은 원소를 여러 번 가리킨다."""
        lead = len(shape) - len(self.shape)
        old_shape, old_strides = (1,) * lead + self.shape, (0,) * lead + self.strides
        strides = []
        for o, n, s in zip(old_shape, shape, old_strides):
            assert o == n or o == 1, f"브로드캐스트 불가: {self.shape} -> {shape}"
            strides.append(s if o == n else 0)
        return NDArray(self.handle, shape, strides, self.offset)

    def __getitem__(self, slices):
        """각 축에 slice(start, stop, step) → offset += start*stride, stride *= step."""
        slices = slices if isinstance(slices, tuple) else (slices,)
        slices = slices + (slice(None),) * (len(self.shape) - len(slices))
        shape, strides, offset = [], [], self.offset
        for sl, d, s in zip(slices, self.shape, self.strides):
            start, stop, step = sl.indices(d)
            offset += start * s
            shape.append(max(0, (stop - start + step - 1) // step))
            strides.append(s * step)
        return NDArray(self.handle, shape, strides, offset)

    def __add__(self, other):
        a, b = self.compact(), other.compact()
        assert a.shape == b.shape
        return NDArray([x + y for x, y in zip(a.handle, b.handle)], a.shape)

    def __repr__(self):
        return f"NDArray(shape={self.shape}, strides={self.strides}, offset={self.offset})"
