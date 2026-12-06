"""Bounded, deterministic CPU learning labs; Python 3.10+ standard library only.

No packages, downloads, network, GPU, API, or file writes. These tiny trained
models are educational experiments, not reproductions of complete papers.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from typing import Callable, Sequence


SEED = 20261005


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(value: float, name: str = "value") -> float:
    require(isinstance(value, (int, float)) and not isinstance(value, bool),
            f"{name} must be numeric")
    require(math.isfinite(value), f"{name} must be finite")
    return float(value)


def positive_int(value: int, name: str) -> None:
    require(isinstance(value, int) and not isinstance(value, bool) and value > 0,
            f"{name} must be a positive integer")


class Value:
    """Scalar reverse-mode autodiff. No tensors or broadcasting.

    backward() resets intermediate gradients but ACCUMULATES leaf gradients.
    Call zero_grad(parameters) before each training backward pass. Values must
    not be mutated between forward and backward; no higher-order derivatives.
    """

    def __init__(self, data: float, parents: tuple[Value, ...] = ()):
        self.data = finite(data)
        self.grad = 0.0
        self.parents = parents
        self._backward: Callable[[], None] = lambda: None

    @staticmethod
    def as_value(other: float | Value) -> Value:
        return other if isinstance(other, Value) else Value(other)

    def __add__(self, other: float | Value) -> Value:
        other = self.as_value(other)
        out = Value(self.data + other.data, (self, other))

        def backward() -> None:
            self.grad += out.grad
            other.grad += out.grad

        out._backward = backward
        return out

    __radd__ = __add__

    def __mul__(self, other: float | Value) -> Value:
        other = self.as_value(other)
        left, right = self.data, other.data
        out = Value(left * right, (self, other))

        def backward() -> None:
            self.grad += right * out.grad
            other.grad += left * out.grad

        out._backward = backward
        return out

    __rmul__ = __mul__

    def __neg__(self) -> Value:
        return self * -1.0

    def __sub__(self, other: float | Value) -> Value:
        return self + -self.as_value(other)

    def __rsub__(self, other: float | Value) -> Value:
        return self.as_value(other) + -self

    def square(self) -> Value:
        return self * self

    def tanh(self) -> Value:
        result = math.tanh(self.data)
        out = Value(result, (self,))

        def backward() -> None:
            self.grad += (1.0 - result * result) * out.grad

        out._backward = backward
        return out

    def exp(self) -> Value:
        try:
            result = math.exp(self.data)
        except OverflowError as exc:
            raise ValueError("exp overflow") from exc
        out = Value(result, (self,))

        def backward() -> None:
            self.grad += result * out.grad

        out._backward = backward
        return out

    def log(self) -> Value:
        require(self.data > 0.0, "log requires a positive argument")
        before = self.data
        out = Value(math.log(before), (self,))

        def backward() -> None:
            self.grad += out.grad / before

        out._backward = backward
        return out

    def backward(self) -> None:
        # Iterative postorder traversal avoids dependence on recursion limits.
        order: list[Value] = []
        visited: set[int] = set()
        stack = [(self, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
            elif id(node) not in visited:
                visited.add(id(node))
                stack.append((node, True))
                stack.extend((parent, False) for parent in node.parents)
        if not self.parents:
            self.grad += 1.0
            return
        for node in order:
            if node.parents:
                node.grad = 0.0
        self.grad = 1.0
        for node in reversed(order):
            node._backward()
        for node in order:
            finite(node.grad, "gradient")


def zero_grad(parameters: Sequence[Value]) -> None:
    for parameter in parameters:
        parameter.grad = 0.0


def mean(values: Sequence[Value]) -> Value:
    require(bool(values), "mean requires nonempty values")
    return sum(values, Value(0.0)) * (1.0 / len(values))


def gradient_check(objective: Callable[[], Value], parameters: Sequence[Value],
                   epsilon: float = 1e-5) -> float:
    """Central differences on all supplied coordinates; restores parameters."""
    require(finite(epsilon) > 0, "epsilon must be positive")
    require(bool(parameters), "gradient check needs parameters")
    zero_grad(parameters)
    objective().backward()
    analytical = [parameter.grad for parameter in parameters]
    errors = []
    for parameter, derivative in zip(parameters, analytical):
        original = parameter.data
        try:
            parameter.data = original + epsilon
            plus = objective().data
            parameter.data = original - epsilon
            minus = objective().data
        finally:
            parameter.data = original
        numerical = (plus - minus) / (2.0 * epsilon)
        errors.append(abs(numerical - derivative))
    return max(errors)


class SGDM:
    """v[t] = momentum*v[t-1] + grad; parameter -= learning_rate*v[t]."""

    def __init__(self, parameters: Sequence[Value], learning_rate: float,
                 momentum: float = 0.0):
        self.parameters = list(parameters)
        require(bool(self.parameters), "optimizer needs parameters")
        require(all(isinstance(p, Value) and not p.parents for p in self.parameters),
                "optimizer parameters must be leaf Values")
        require(len({id(p) for p in self.parameters}) == len(self.parameters),
                "duplicate optimizer parameter")
        require(finite(learning_rate) > 0, "learning_rate must be positive")
        require(0 <= finite(momentum) < 1, "momentum must be in [0,1)")
        self.learning_rate = learning_rate
        self.momentum = momentum
        self.velocity = [0.0] * len(self.parameters)

    def step(self) -> None:
        for index, parameter in enumerate(self.parameters):
            grad = finite(parameter.grad, "gradient")
            velocity = self.momentum * self.velocity[index] + grad
            parameter.data = finite(parameter.data - self.learning_rate * velocity)
            self.velocity[index] = velocity


class Adam(SGDM):
    """Adam with per-step bias correction; no weight decay, AMSGrad, or clipping."""

    def __init__(self, parameters: Sequence[Value], learning_rate: float,
                 beta1: float = 0.9, beta2: float = 0.999, epsilon: float = 1e-8):
        super().__init__(parameters, learning_rate)
        require(0 <= finite(beta1) < 1 and 0 <= finite(beta2) < 1,
                "Adam betas must be in [0,1)")
        require(finite(epsilon) > 0, "Adam epsilon must be positive")
        self.beta1, self.beta2, self.epsilon = beta1, beta2, epsilon
        self.second = [0.0] * len(self.parameters)
        self.steps = 0

    def step(self) -> None:
        self.steps += 1
        for index, parameter in enumerate(self.parameters):
            grad = finite(parameter.grad, "gradient")
            self.velocity[index] = self.beta1 * self.velocity[index] + (1 - self.beta1) * grad
            self.second[index] = self.beta2 * self.second[index] + (1 - self.beta2) * grad * grad
            corrected_m = self.velocity[index] / (1 - self.beta1 ** self.steps)
            corrected_v = self.second[index] / (1 - self.beta2 ** self.steps)
            update = self.learning_rate * corrected_m / (math.sqrt(corrected_v) + self.epsilon)
            parameter.data = finite(parameter.data - update)


def train(objective: Callable[[], Value], optimizer: SGDM, steps: int) -> tuple[float, float]:
    positive_int(steps, "steps")
    initial = objective().data
    for _ in range(steps):
        zero_grad(optimizer.parameters)
        loss = objective()
        loss.backward()
        optimizer.step()
    return initial, objective().data


class MLP:
    def __init__(self, seed: int = SEED, hidden: int = 8):
        positive_int(hidden, "hidden")
        rng = random.Random(seed)
        self.hidden = [[Value(rng.uniform(-0.6, 0.6)) for _ in range(3)] for _ in range(hidden)]
        self.output = [Value(rng.uniform(-0.6, 0.6)) for _ in range(hidden + 1)]
        self.parameters = [p for row in self.hidden for p in row] + self.output

    def __call__(self, inputs: Sequence[float]) -> Value:
        require(len(inputs) == 2, "MLP expects exactly two features")
        x, y = [finite(value, "input") for value in inputs]
        hidden = [(row[0] * x + row[1] * y + row[2]).tanh() for row in self.hidden]
        return (sum((w * h for w, h in zip(self.output[:-1], hidden)), self.output[-1])).tanh()


def cross_correlation(signal: Sequence[float | Value], kernel: Sequence[float | Value],
                      bias: float | Value = 0.0) -> list[Value]:
    """Valid, stride-one 1D cross-correlation, the usual neural-network convention."""
    require(bool(kernel) and len(signal) >= len(kernel), "invalid signal/kernel lengths")
    x = [Value.as_value(value) for value in signal]
    w = [Value.as_value(value) for value in kernel]
    return [sum((x[start + k] * w[k] for k in range(len(w))), Value.as_value(bias))
            for start in range(len(x) - len(w) + 1)]


def cross_entropy(logits: Sequence[Value], target: int) -> Value:
    require(bool(logits), "logits must not be empty")
    require(isinstance(target, int) and not isinstance(target, bool) and 0 <= target < len(logits),
            "target is outside vocabulary")
    peak = max(value.data for value in logits)
    return sum(((value - peak).exp() for value in logits), Value(0.0)).log() + peak - logits[target]


class RNN:
    """Tiny Elman tanh RNN; full BPTT within each bounded sequence, reset h[0]=0."""

    def __init__(self, seed: int = SEED, vocabulary: int = 3, hidden: int = 4):
        positive_int(vocabulary, "vocabulary")
        positive_int(hidden, "hidden")
        self.vocabulary, self.hidden_size = vocabulary, hidden
        rng = random.Random(seed)

        def matrix(rows: int, columns: int) -> list[list[Value]]:
            return [[Value(rng.uniform(-0.4, 0.4)) for _ in range(columns)] for _ in range(rows)]

        self.input_weights = matrix(hidden, vocabulary)
        self.recurrent_weights = matrix(hidden, hidden)
        self.output_weights = matrix(vocabulary, hidden)
        self.hidden_bias = [Value(0.0) for _ in range(hidden)]
        self.output_bias = [Value(0.0) for _ in range(vocabulary)]
        self.parameters = ([p for row in self.input_weights for p in row]
                           + [p for row in self.recurrent_weights for p in row]
                           + [p for row in self.output_weights for p in row]
                           + self.hidden_bias + self.output_bias)

    def forward(self, tokens: Sequence[int]) -> list[list[Value]]:
        require(bool(tokens), "sequence must not be empty")
        require(all(isinstance(t, int) and not isinstance(t, bool) and 0 <= t < self.vocabulary
                    for t in tokens), "token is outside vocabulary")
        hidden = [Value(0.0) for _ in range(self.hidden_size)]
        outputs = []
        for token in tokens:
            hidden = [(self.input_weights[i][token] + self.hidden_bias[i]
                       + sum((weight * old for weight, old in zip(self.recurrent_weights[i], hidden)),
                             Value(0.0))).tanh() for i in range(self.hidden_size)]
            outputs.append([sum((w * h for w, h in zip(row, hidden)), bias)
                            for row, bias in zip(self.output_weights, self.output_bias)])
        return outputs

    def loss(self, tokens: Sequence[int]) -> Value:
        require(len(tokens) >= 2, "next-token training needs at least two tokens")
        return mean([cross_entropy(row, target)
                     for row, target in zip(self.forward(tokens[:-1]), tokens[1:])])


def rounded(value: float) -> float:
    # Significant digits retain a small nonzero finite-difference residual.
    return float(f"{finite(value):.9g}")


def result(lab: str, expected: dict, observed: dict, scope: list[str]) -> dict:
    return {"lab": lab, "status": "PASS", "seed": SEED,
            "expected": expected, "observed": observed, "scope": scope}


def backprop_lab() -> dict:
    model = MLP()
    examples = [((-1.0, -1.0), -1.0), ((-1.0, 1.0), 1.0),
                ((1.0, -1.0), 1.0), ((1.0, 1.0), -1.0)]

    def objective() -> Value:
        return mean([(model(inputs) - target).square() for inputs, target in examples])

    error = gradient_check(objective, model.parameters)
    initial_parameters = [p.data for p in model.parameters]
    initial, final = train(objective, SGDM(model.parameters, 0.05, 0.8), 300)
    correct = sum((model(inputs).data > 0) == (target > 0) for inputs, target in examples)
    heldout = [((x + dx, y + dy), label) for (x, y), label in examples
               for dx, dy in [(0.12, -0.08), (-0.1, 0.15)]]
    heldout_correct = sum((model(inputs).data > 0) == (target > 0) for inputs, target in heldout)
    changed = any(p.data != original for p, original in zip(model.parameters, initial_parameters))
    require(error < 1e-6 and final < initial * 0.1 and correct == 4 and heldout_correct == 8 and changed,
            "backprop learning/oracle gate failed")
    shared = Value(3.0)
    intermediate = shared * shared
    (intermediate + intermediate + shared).backward()
    require(shared.grad == 13.0, "shared graph gradient failed")
    return result("backprop", {"gradient_max_abs_error_lt": 1e-6, "train_correct": 4,
                               "heldout_correct": 8, "shared_gradient": 13},
                  {"steps": 300, "parameters": len(model.parameters), "initial_mse": rounded(initial),
                   "final_mse": rounded(final), "train_correct": correct, "heldout_correct": heldout_correct,
                   "gradient_max_abs_error": rounded(error), "shared_gradient": shared.grad,
                   "parameters_changed": changed},
                  ["Actual 2-8-1 tanh MLP training on all four XOR corners.",
                   "Eight fixed near-corner points are excluded from training, not a population estimate.",
                   "Scalar first-order reverse-mode autodiff; no tensor broadcasting or deep-network benchmark."])


def optimization_lab() -> dict:
    reports = {}
    for name, create in [("sgdm", lambda p: SGDM(p, 0.05, 0.8)),
                         ("adam", lambda p: Adam(p, 0.15))]:
        parameters = [Value(4.0), Value(-3.0)]

        def objective() -> Value:
            return (parameters[0] - 1.0).square() + 4.0 * (parameters[1] + 2.0).square()

        initial, final = train(objective, create(parameters), 100)
        require(final < initial * 0.01, f"{name} did not improve fixed objective")
        reports[name] = {"initial_loss": rounded(initial), "final_loss": rounded(final),
                         "point": [rounded(p.data) for p in parameters]}
    first = Value(1.0)
    first.grad = 2.0
    Adam([first], 0.1).step()
    first_expected = 1.0 - 0.1 * 2.0 / (2.0 + 1e-8)
    require(abs(first.data - first_expected) < 1e-12, "Adam bias correction failed")
    leaf = Value(2.0)
    graph = leaf.square()
    graph.backward()
    once = leaf.grad
    graph.backward()
    twice = leaf.grad
    zero_grad([leaf])
    graph.backward()
    require((once, twice, leaf.grad) == (4.0, 8.0, 4.0), "gradient accumulation contract failed")
    reports.update({"steps_per_optimizer": 100, "adam_first_update": rounded(first.data),
                    "accumulation_without_zero_grad": [once, twice], "after_zero_grad": leaf.grad})
    return result("optimization", {"objective_minimum": [1.0, -2.0], "final_loss_fraction_lt": 0.01,
                                   "accumulated_gradient": [4, 8], "reset_gradient": 4}, reports,
                  ["Actual parameter updates on one fixed anisotropic quadratic, not a neural-network optimizer ranking.",
                   "Learning rates differ and were chosen for this fixture; Adam is not claimed universally better.",
                   "SGDM and Adam equations include momentum and Adam bias correction; no scheduler or weight decay."])


def convolution_lab() -> dict:
    signals = [[1., 0., -1., 2., 0., 1.], [0., 1., 2., -1., 1., 0.],
               [-1., 2., 0., 1., -2., 1.], [2., -1., 1., 0., 1., -2.]]
    true_kernel = [0.5, -1.0, 0.25]
    true_bias = 0.1
    # Literal numeric teacher, independent of the autodiff correlation helper.
    targets = [[0.5 * x[i] - x[i + 1] + 0.25 * x[i + 2] + 0.1 for i in range(4)]
               for x in signals]
    kernel = [Value(-0.2), Value(0.3), Value(0.1)]
    bias = Value(0.0)
    parameters = kernel + [bias]

    def objective() -> Value:
        return mean([(prediction - target).square()
                     for x, row in zip(signals, targets)
                     for prediction, target in zip(cross_correlation(x, kernel, bias), row)])

    error = gradient_check(objective, parameters)
    initial, final = train(objective, SGDM(parameters, 0.08), 300)
    heldout = [0.2, -0.7, 1.3, 0.4, -0.9, 0.6]
    predictions = [p.data for p in cross_correlation(heldout, kernel, bias)]
    oracle = [0.5 * heldout[i] - heldout[i + 1] + 0.25 * heldout[i + 2] + 0.1 for i in range(4)]
    heldout_error = max(abs(a - b) for a, b in zip(predictions, oracle))
    parameter_error = max(abs(p.data - wanted) for p, wanted in zip(parameters, true_kernel + [true_bias]))
    # One-step right shift with zero fill keeps interior equivariance but crops a boundary.
    base = [v.data for v in cross_correlation([1., 2., 3., 4.], [1., -1.])]
    shifted = [v.data for v in cross_correlation([0., 1., 2., 3.], [1., -1.])]
    shifted_output = [0.0] + base[:-1]
    require(shifted[1:] == shifted_output[1:] and shifted[0] != shifted_output[0],
            "translation boundary counterexample failed")
    require(error < 1e-6 and final < 1e-8 and heldout_error < 1e-4 and parameter_error < 1e-4,
            "convolution learning/oracle gate failed")
    return result("convolution", {"gradient_max_abs_error_lt": 1e-6, "learned_kernel": true_kernel,
                                  "learned_bias": true_bias, "heldout_max_abs_error_lt": 1e-4,
                                  "full_finite_array_translation_equivariance": False},
                  {"steps": 300, "initial_mse": rounded(initial), "final_mse": rounded(final),
                   "learned_kernel": [rounded(p.data) for p in kernel], "learned_bias": rounded(bias.data),
                   "gradient_max_abs_error": rounded(error), "heldout_max_abs_error": rounded(heldout_error),
                   "shifted_input_output": shifted, "shifted_output": shifted_output},
                  ["Actual shared three-tap filter and bias training, with held-out signal.",
                   "Valid stride-one cross-correlation, not mathematical kernel-flipped convolution.",
                   "Interior shift relation does not imply exact equivariance at a cropped/zero-filled boundary.",
                   "One linear convolutional layer; no pooling/classification, LeNet, or full CNN paper reproduction."])


def sequence_lab() -> dict:
    model = RNN()
    training = [0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
    objective = lambda: model.loss(training)
    error = gradient_check(objective, model.parameters)
    initial_parameters = [p.data for p in model.parameters]
    initial, final = train(objective, Adam(model.parameters, 0.04), 100)
    # Held out by sequence/length, not by transition or vocabulary.
    heldout = [1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1]
    logits = model.forward(heldout[:-1])
    predictions = [max(range(3), key=lambda i: row[i].data) for row in logits]
    correct = sum(a == b for a, b in zip(predictions, heldout[1:]))
    heldout_ce = model.loss(heldout).data
    left = model.forward([0, 1, 2, 0])
    right = model.forward([0, 1, 1, 1])
    prefix_difference = max(abs(a.data - b.data) for lr, rr in zip(left[:2], right[:2])
                            for a, b in zip(lr, rr))
    changed = any(p.data != original for p, original in zip(model.parameters, initial_parameters))
    require(error < 1e-6 and final < initial * 0.1 and correct == 12
            and prefix_difference == 0.0 and changed, "sequence learning/causality gate failed")
    # One autonomous rollout is reported separately from teacher-forced metrics.
    rollout = [0]
    for _ in range(12):
        row = model.forward(rollout)[-1]
        rollout.append(max(range(3), key=lambda i: row[i].data))
    expected_rollout = [i % 3 for i in range(13)]
    require(rollout == expected_rollout, "bounded greedy rollout failed")
    return result("sequence", {"gradient_max_abs_error_lt": 1e-6, "heldout_teacher_forced_correct": 12,
                               "prefix_max_abs_difference": 0.0, "greedy_rollout": expected_rollout},
                  {"steps": 100, "parameters": len(model.parameters), "initial_cross_entropy": rounded(initial),
                   "final_cross_entropy": rounded(final), "heldout_cross_entropy": rounded(heldout_ce),
                   "heldout_teacher_forced_correct": correct, "gradient_max_abs_error": rounded(error),
                   "prefix_max_abs_difference": prefix_difference, "parameters_changed": changed,
                   "greedy_rollout": rollout},
                  ["Actual three-symbol/four-hidden-unit Elman RNN with full BPTT and reset initial state.",
                   "Teacher-forced heldout uses a different phase/length but the same deterministic transitions.",
                   "This first-order periodic fixture does not establish useful long-term memory or language generalization.",
                   "One bounded greedy rollout is not a robust generation evaluation. No LSTM/GRU, attention, or Transformer."])



# ---------------------------------------------------------------------------
# Readable step-by-step views for the lessons (--show NAME). Same seed and
# fixtures as the JSON labs; numbers are rounded for reading, not for grading.
# ---------------------------------------------------------------------------

def fmt(value: float, digits: int = 4) -> str:
    text = f"{finite(value):.{digits}f}"
    return "0." + "0" * digits if text.startswith("-") and float(text) == 0 else text


def fmt_list(values: Sequence[float], digits: int = 4) -> str:
    return "[" + ", ".join(fmt(v, digits) for v in values) + "]"


def show_chain() -> list[str]:
    w, x = Value(3.0), Value(2.0)
    u = w * x
    loss = u * u + u
    loss.backward()
    hand = (2 * u.data + 1) * x.data

    def at(weight: float) -> float:
        uu = weight * 2.0
        return uu * uu + uu

    numeric = (at(3.0 + 1e-5) - at(3.0 - 1e-5)) / 2e-5
    shared = Value(3.0)
    middle = shared * shared
    (middle + middle + shared).backward()
    return [
        "[순전파] w=3, x=2",
        f"  u = w*x       = {fmt(u.data, 1)}",
        f"  L = u*u + u   = {fmt(loss.data, 1)}",
        "[역전파] 출력에서 입력 쪽으로",
        f"  dL/du = 2u+1  = {fmt(u.grad, 1)}",
        f"  dL/dw = dL/du * x = {fmt(w.grad, 1)}",
        f"  dL/dx = dL/du * w = {fmt(x.grad, 1)}",
        f"[검산] 손미분 (2u+1)*x = {fmt(hand, 1)}, 중앙차분 = {fmt(numeric, 6)}",
        "[공유 노드] x=3, u=x*x, loss=u+u+x",
        "  u를 거치는 두 경로: 2 * (du/dx=6) = 12.0",
        "  직접 경로: 1.0",
        f"  자동미분 x.grad = {fmt(shared.grad, 1)}  (경로 기여를 더해야 13)",
    ]


def show_zero_grad() -> list[str]:
    leaf = Value(2.0)
    graph = leaf.square()
    lines = ["x=2, f=x*x, df/dx=4"]
    graph.backward()
    lines.append(f"  backward 1번          x.grad = {fmt(leaf.grad, 1)}")
    graph.backward()
    lines.append(f"  backward 2번(초기화 X) x.grad = {fmt(leaf.grad, 1)}  <- 누적됨")
    zero_grad([leaf])
    graph.backward()
    lines.append(f"  zero_grad 후 backward x.grad = {fmt(leaf.grad, 1)}")
    return lines


def xor_examples() -> list[tuple[tuple[float, float], float]]:
    return [((-1.0, -1.0), -1.0), ((-1.0, 1.0), 1.0), ((1.0, -1.0), 1.0), ((1.0, 1.0), -1.0)]


def show_xor() -> list[str]:
    model = MLP()
    examples = xor_examples()

    def objective() -> Value:
        return mean([(model(inputs) - target).square() for inputs, target in examples])

    optimizer = SGDM(model.parameters, 0.05, 0.8)
    lines = [f"2-8-1 tanh MLP, 파라미터 {len(model.parameters)}개, SGDM(lr=0.05, momentum=0.8)",
             "step  MSE"]
    for step in range(301):
        if step % 50 == 0:
            lines.append(f"{step:>4}  {fmt(objective().data)}")
        if step == 300:
            break
        zero_grad(model.parameters)
        objective().backward()
        optimizer.step()
    lines.append("입력       정답  예측")
    for (a, b), target in examples:
        lines.append(f"({a:+.0f},{b:+.0f})  {target:+.0f}   {fmt(model((a, b)).data, 3)}")
    return lines


def show_no_zero_grad() -> list[str]:
    curves = {}
    for reset in (True, False):
        model = MLP()
        examples = xor_examples()

        def objective() -> Value:
            return mean([(model(inputs) - target).square() for inputs, target in examples])

        optimizer = SGDM(model.parameters, 0.05, 0.8)
        curve = {}
        for step in range(301):
            if step in (0, 10, 20, 50, 100, 300):
                curve[step] = objective().data
            if step == 300:
                break
            if reset:
                zero_grad(model.parameters)
            objective().backward()
            optimizer.step()
        curves[reset] = (curve, max(abs(p.data) for p in model.parameters))
    lines = ["XOR MLP를 같은 시드로 두 번 학습: zero_grad 있음 / 없음", "step  있음     없음"]
    for step in curves[True][0]:
        lines.append(f"{step:>4}  {fmt(curves[True][0][step])}   {fmt(curves[False][0][step])}")
    lines.append(f"최대 |파라미터|  있음 {fmt(curves[True][1], 2)} / 없음 {fmt(curves[False][1], 2)}")
    return lines


def show_optim() -> list[str]:
    lines = ["목적함수 (x-1)^2 + 4(y+2)^2, 시작점 (4,-3), 최솟점 (1,-2)"]
    for name, create, state in [("SGDM lr=0.05 momentum=0.8", lambda p: SGDM(p, 0.05, 0.8), "속도 v 1개"),
                                ("Adam lr=0.15", lambda p: Adam(p, 0.15), "m, v 2개")]:
        parameters = [Value(4.0), Value(-3.0)]

        def objective() -> Value:
            return (parameters[0] - 1.0).square() + 4.0 * (parameters[1] + 2.0).square()

        optimizer = create(parameters)
        lines.append(f"[{name}] 파라미터마다 상태 {state}")
        lines.append("step       x        y     loss")
        for step in range(101):
            if step in (0, 1, 2, 5, 10, 20, 50, 100):
                lines.append(f"{step:>4}  {fmt(parameters[0].data):>7}  {fmt(parameters[1].data):>7}  "
                             f"{fmt(objective().data, 6)}")
            if step == 100:
                break
            zero_grad(parameters)
            objective().backward()
            optimizer.step()
    return lines


def show_conv() -> list[str]:
    signal = [1.0, 2.0, 3.0, 4.0]
    kernel = [Value(1.0), Value(-1.0)]
    outputs = cross_correlation(signal, kernel)
    sum(outputs, Value(0.0)).backward()
    base = [v.data for v in cross_correlation(signal, [1.0, -1.0])]
    shifted = [v.data for v in cross_correlation([0.0, 1.0, 2.0, 3.0], [1.0, -1.0])]
    moved = [0.0] + base[:-1]
    same = ["같음" if a == b else "다름" for a, b in zip(shifted, moved)]
    return [
        "x = [1, 2, 3, 4], k = [1, -1], valid, stride 1",
        "  y[0] = 1*1 + 2*(-1) = -1",
        "  y[1] = 2*1 + 3*(-1) = -1",
        "  y[2] = 3*1 + 4*(-1) = -1",
        f"y = {fmt_list([v.data for v in outputs], 1)}",
        f"d(sum y)/dk = {fmt_list([k.grad for k in kernel], 1)}  (k[0]: 1+2+3, k[1]: 2+3+4)",
        "파라미터 수 (입력 6 -> 출력 4): 공유 필터 3+1 = 4개, 완전 연결 6*4+4 = 28개",
        "[이동 비교] 입력을 오른쪽으로 1칸 밀고 왼쪽을 0으로 채움",
        f"  밀린 입력의 출력  = {fmt_list(shifted, 1)}",
        f"  원래 출력을 밀기  = {fmt_list(moved, 1)}",
        f"  위치별            = {same}  (경계 위치 0만 다름)",
    ]


def show_conv_train() -> list[str]:
    signals = [[1., 0., -1., 2., 0., 1.], [0., 1., 2., -1., 1., 0.],
               [-1., 2., 0., 1., -2., 1.], [2., -1., 1., 0., 1., -2.]]
    targets = [[0.5 * x[i] - x[i + 1] + 0.25 * x[i + 2] + 0.1 for i in range(4)] for x in signals]
    kernel = [Value(-0.2), Value(0.3), Value(0.1)]
    bias = Value(0.0)
    parameters = kernel + [bias]

    def objective() -> Value:
        return mean([(prediction - target).square()
                     for x, row in zip(signals, targets)
                     for prediction, target in zip(cross_correlation(x, kernel, bias), row)])

    optimizer = SGDM(parameters, 0.08)
    lines = ["정답 필터 [0.5, -1.0, 0.25], bias 0.1 / 학습 신호 4개, SGD lr=0.08",
             "step  kernel                       bias     MSE"]
    for step in range(301):
        if step in (0, 10, 50, 100, 300):
            lines.append(f"{step:>4}  {fmt_list([k.data for k in kernel]):<27}  {fmt(bias.data):>7}  "
                         f"{fmt(objective().data, 6)}")
        if step == 300:
            break
        zero_grad(parameters)
        objective().backward()
        optimizer.step()
    heldout = [0.2, -0.7, 1.3, 0.4, -0.9, 0.6]
    predictions = [p.data for p in cross_correlation(heldout, kernel, bias)]
    oracle = [0.5 * heldout[i] - heldout[i + 1] + 0.25 * heldout[i + 2] + 0.1 for i in range(4)]
    error = max(abs(a - b) for a, b in zip(predictions, oracle))
    lines.append(f"학습에 안 쓴 신호의 최대 오차 < 1e-4: {'예' if error < 1e-4 else '아니오'}")
    return lines


def dropout(values: Sequence[float], p: float, training: bool, rng: random.Random) -> list[float]:
    """Inverted dropout: zero with probability p and scale survivors by 1/(1-p) in training."""
    require(0 <= finite(p) < 1, "dropout p must be in [0,1)")
    if not training:
        return list(values)
    return [0.0 if rng.random() < p else v / (1 - p) for v in values]


def show_modes() -> list[str]:
    rng = random.Random(SEED)
    ones = [1.0] * 8
    first, second = dropout(ones, 0.5, True, rng), dropout(ones, 0.5, True, rng)
    lines = ["[Dropout p=0.5] 입력 8칸이 모두 1.0",
             f"  학습 모드 1회: {fmt_list(first, 1)}  평균 {fmt(sum(first) / 8, 2)}",
             f"  학습 모드 2회: {fmt_list(second, 1)}  평균 {fmt(sum(second) / 8, 2)}",
             f"  평가 모드    : {fmt_list(dropout(ones, 0.5, False, rng), 1)}"]
    eps, momentum = 1e-5, 0.1
    running_mean, running_var = 0.0, 1.0
    lines.append("[BatchNorm] 같은 값 2.0을 서로 다른 배치에 넣기 (eps=1e-5, momentum=0.1)")
    for name, batch in [("A", [0.0, 2.0, 4.0]), ("B", [2.0, 3.0, 4.0])]:
        mu = sum(batch) / len(batch)
        biased = sum((v - mu) ** 2 for v in batch) / len(batch)
        unbiased = sum((v - mu) ** 2 for v in batch) / (len(batch) - 1)
        normalized = (2.0 - mu) / math.sqrt(biased + eps)
        running_mean = (1 - momentum) * running_mean + momentum * mu
        running_var = (1 - momentum) * running_var + momentum * unbiased
        lines.append(f"  학습 모드, 배치 {name}={batch}: 평균 {fmt(mu, 2)}, 2.0 -> {fmt(normalized, 3)}")
    evaluated = (2.0 - running_mean) / math.sqrt(running_var + eps)
    lines.append(f"  평가 모드(누적 평균 {fmt(running_mean, 3)}, 누적 분산 {fmt(running_var, 3)}): "
                 f"어느 배치든 2.0 -> {fmt(evaluated, 3)}")
    return lines


def show_residual() -> list[str]:
    lines = ["층마다 f(h) = tanh(0.5*h), 입력 x = 1.0",
             "깊이  plain h=f(h)          residual h=h+f(h)",
             "      출력     dy/dx        출력     dy/dx"]
    for depth in (1, 5, 10, 20):
        row = []
        for skip in (False, True):
            x = Value(1.0)
            h = x
            for _ in range(depth):
                h = h + (h * 0.5).tanh() if skip else (h * 0.5).tanh()
            h.backward()
            row.append(f"{fmt(h.data):>8}  {x.grad:.2e}")
        lines.append(f"{depth:>4}  {row[0]}    {row[1]}")
    return lines


def show_rnn() -> list[str]:
    model = RNN()
    training = [0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
    optimizer = Adam(model.parameters, 0.04)
    lines = [f"Elman RNN: 어휘 3, 은닉 4, 파라미터 {len(model.parameters)}개, Adam lr=0.04",
             f"학습 시퀀스 {training}", "step  교차 엔트로피"]
    for step in range(101):
        if step % 20 == 0:
            lines.append(f"{step:>4}  {fmt(model.loss(training).data)}")
        if step == 100:
            break
        zero_grad(model.parameters)
        model.loss(training).backward()
        optimizer.step()
    heldout = [1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1]
    logits = model.forward(heldout[:-1])
    predictions = [max(range(3), key=lambda i: row[i].data) for row in logits]
    correct = sum(a == b for a, b in zip(predictions, heldout[1:]))
    rollout = [0]
    for _ in range(12):
        row = model.forward(rollout)[-1]
        rollout.append(max(range(3), key=lambda i: row[i].data))
    left, right = model.forward([0, 1, 2, 0]), model.forward([0, 1, 1, 1])
    difference = max(abs(a.data - b.data) for lr, rr in zip(left[:2], right[:2]) for a, b in zip(lr, rr))
    return lines + [
        "[teacher forcing] 매 시점 정답 토큰을 입력",
        f"  보류 시퀀스 {heldout}",
        f"  다음 토큰 예측 {predictions}",
        f"  맞힘 {correct}/12",
        "[생성] 자기 예측을 다음 입력으로",
        f"  {rollout}",
        "[인과성] [0,1,2,0]과 [0,1,1,1]은 앞 2개가 같음",
        f"  앞 2개 시점 출력 차이 = {fmt(difference, 1)}",
    ]


def show_vanish() -> list[str]:
    lines = ["마지막 시점 손실이 각 시점 은닉 상태 h_t에 주는 기울기 크기 |dL/dh_t|",
             "길이 12 시퀀스, 초기화 직후 RNN, W_h에 배율 s를 곱함"]
    tokens = [i % 3 for i in range(12)]
    for scale in (0.5, 1.0, 2.0, 8.0):
        model = RNN()
        for row in model.recurrent_weights:
            for weight in row:
                weight.data *= scale
        hidden = [Value(0.0) for _ in range(model.hidden_size)]
        states = []
        for token in tokens:
            hidden = [(model.input_weights[i][token] + model.hidden_bias[i]
                       + sum((w * h for w, h in zip(model.recurrent_weights[i], hidden)), Value(0.0))).tanh()
                      for i in range(model.hidden_size)]
            states.append(hidden)
        logits = [sum((w * h for w, h in zip(row, hidden)), b)
                  for row, b in zip(model.output_weights, model.output_bias)]
        cross_entropy(logits, 0).backward()
        norms = [math.sqrt(sum(h.grad * h.grad for h in state)) for state in states]
        lines.append(f"[s={scale:g}] t=12 -> t=1")
        lines.append("  " + " ".join(f"{n:.1e}" for n in reversed(norms)))
    return lines


def softmax(row: Sequence[float]) -> list[float]:
    peak = max(row)
    exps = [math.exp(v - peak) for v in row]
    total = sum(exps)
    return [v / total for v in exps]


def causal_attention(xs: Sequence[Sequence[float]]) -> tuple[list[list[float]], list[list[float]]]:
    """Single-head self-attention with Q=K=V=X and a causal mask (scale 1/sqrt(d))."""
    d = len(xs[0])
    weights, outputs = [], []
    for t, q in enumerate(xs):
        scores = [sum(a * b for a, b in zip(q, xs[j])) / math.sqrt(d) for j in range(t + 1)]
        probs = softmax(scores) + [0.0] * (len(xs) - t - 1)
        weights.append(probs)
        outputs.append([sum(probs[j] * xs[j][k] for j in range(len(xs))) for k in range(d)])
    return weights, outputs


def show_lm() -> list[str]:
    tokens = ["A", "B", "C", "D"]
    lines = ["[다음 토큰 정답 만들기] 시퀀스 A B C D", "위치  보는 문맥     정답"]
    for t in range(3):
        lines.append(f"{t:>3}   {' '.join(tokens[:t + 1]):<10}  {tokens[t + 1]}")
    model = RNN()
    training = [0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
    train(lambda: model.loss(training), Adam(model.parameters, 0.04), 100)
    heldout = [1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1]
    nll = model.loss(heldout).data
    lines += ["[NLL과 퍼플렉서티] 어휘 3개",
              f"  균등 추측: NLL = ln 3 = {fmt(math.log(3))}, PPL = {fmt(3.0, 2)}",
              f"  학습한 RNN(보류 시퀀스): NLL = {fmt(nll)}, PPL = exp(NLL) = {fmt(math.exp(nll))}"]
    xs = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [0.5, -1.0]]
    weights, outputs = causal_attention(xs)
    lines.append("[인과 마스크 어텐션] T=4, d=2, 행=쿼리 위치, 열=키 위치")
    for t, row in enumerate(weights):
        lines.append(f"  t={t}  {fmt_list(row, 3)}  합={fmt(sum(row), 3)}")
    changed = [row[:] for row in xs]
    changed[3] = [9.0, 9.0]
    _, outputs2 = causal_attention(changed)
    difference = max(abs(a - b) for r1, r2 in zip(outputs[:3], outputs2[:3]) for a, b in zip(r1, r2))
    lines.append(f"  마지막 토큰만 바꿨을 때 t=0..2 출력 차이 = {fmt(difference, 1)}")
    wrong = softmax([sum(a * b for a, b in zip(xs[1], xs[j])) / math.sqrt(2) for j in range(4)])
    lines.append(f"  잘못된 마스크(softmax 뒤에 미래 칸만 0) t=1 합 = {fmt(sum(wrong[:2]), 3)}")
    return lines


SHOWS: dict[str, Callable[[], list[str]]] = {
    "chain": show_chain, "zero-grad": show_zero_grad, "xor": show_xor,
    "no-zero-grad": show_no_zero_grad, "optim": show_optim,
    "conv": show_conv, "conv-train": show_conv_train, "modes": show_modes,
    "residual": show_residual, "rnn": show_rnn, "vanish": show_vanish,
    "lm": show_lm}


LABS: dict[str, Callable[[], dict]] = {"backprop": backprop_lab, "optimization": optimization_lab,
                                    "convolution": convolution_lab, "sequence": sequence_lab}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", choices=[*LABS, "all"], default="all")
    parser.add_argument("--show", choices=list(SHOWS),
                        help="print a readable step-by-step view used by the lessons")
    args = parser.parse_args(argv)
    if args.show:
        print("\n".join(SHOWS[args.show]()))
        return 0
    try:
        for name in LABS if args.lab == "all" else [args.lab]:
            print(json.dumps(LABS[name](), ensure_ascii=False, allow_nan=False, sort_keys=True))
    except (ValueError, ArithmeticError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
