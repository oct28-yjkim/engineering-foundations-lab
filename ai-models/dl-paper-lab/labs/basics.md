# DL 논문 실험 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 학습률에 따라 한 단계 손실 비교

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 학습률에 따라 한 단계 손실 비교

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `0.1 2.56 True`부터 마지막 줄 `1.2 7.84 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

시작점을 고정하고 같은 미분값으로 가중치를 한 번 갱신합니다.

```bash
python3 - <<'PY'
def loss(w):
    return (w-3)**2
w = 1.0
for lr in (.1,.5,1.2):
    new = w-lr*2*(w-3)
    print(lr, round(loss(new), 2), loss(new)<loss(w))
PY
```

<!-- lab: expect match=exact -->
```text
0.1 2.56 True
0.5 0.0 True
1.2 7.84 False
```

학습률 1.0에서 손실이 제자리인 이유를 새 가중치로 설명하세요.

[01강에서 이어서 실습하기](../lessons/01-backprop-optimization.md)
