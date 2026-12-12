# ML 논문 실험 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 불균형 데이터의 정확도와 재현율 비교

양성이 하나인 평가셋에서 두 예측기의 결과를 비교합니다.

```bash
python3 - <<'PY'
truth = [0,0,0,0,1]
for y in ([0,0,0,0,0],[1,0,0,0,1]):
    pairs = list(zip(truth,y))
    print(sum(a==b for a,b in pairs)/len(y), sum(a*b for a,b in pairs)/sum(truth))
PY
```

<!-- lab: expect match=exact -->
```text
0.8 0.0
0.8 1.0
```

정확도가 같은데도 양성 검출 결과가 달라집니다. 거짓 양성의 비용을 추가해 선택해 보세요.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
