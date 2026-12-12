# DL 시스템(CMU 10-414) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 미분 결과를 수치로 검산하기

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
