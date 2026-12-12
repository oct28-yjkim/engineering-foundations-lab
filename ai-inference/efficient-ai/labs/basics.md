# 효율적 AI (MIT 6.5940) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 8비트 양자화 오차 재기

같은 가중치를 대칭형 정수 범위에 맞춰 반올림하고 복원합니다.

```bash
python3 - <<'PY'
weights = [-1.0, -0.11, 0.4, 0.92]
for bits in (4, 8):
    scale = max(map(abs, weights)) / (2**(bits-1)-1)
    restored = [round(x/scale)*scale for x in weights]
    print(bits, round(max(abs(a-b) for a,b in zip(weights,restored)), 4))
PY
```

<!-- lab: expect match=exact -->
```text
4 0.0629
8 0.0016
```

가중치에 8.0을 하나 더 넣습니다. 큰 값 하나가 작은 값의 해상도에 미치는 영향을 봅니다.

[00강에서 이어서 실습하기](../lessons/00-overview-metrics.md)
