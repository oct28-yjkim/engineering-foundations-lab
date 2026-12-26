# DL 시스템(CMU 10-414) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 미분 결과를 수치로 검산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 미분 결과를 수치로 검산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `-6.0 -6.0 True`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

제곱 오차를 미분한 값과 양쪽에서 조금씩 움직여 구한 기울기를 비교합니다.

```bash
python3 - <<'PY'
def loss(w):
    return (3*w-4)**2
w, h = 1.0, 1e-5
grad = 6*(3*w-4)
estimate = (loss(w+h)-loss(w-h))/(2*h)
print(grad, round(estimate, 5), abs(grad-estimate)<1e-6)
PY
```

<!-- lab: expect match=exact -->
```text
-6.0 -6.0 True
```

미분식의 6을 2로 바꾸면 합성함수 미분에서 빠진 계수를 검출합니다.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
