# LLM 논문 실험 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 길이가 다른 문장의 perplexity 합치기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 길이가 다른 문장의 perplexity 합치기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `5.054 3.004`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

각 문장의 토큰 수와 음의 로그 확률 합으로 전체 토큰 평균을 먼저 구합니다.

```bash
python3 - <<'PY'
from math import exp
rows = [(1,2.0),(9,9.0)]
macro = sum(exp(nll/n) for n,nll in rows)/len(rows)
corpus = exp(sum(t for _,t in rows)/sum(n for n,_ in rows))
print(round(macro,3), round(corpus,3))
PY
```

<!-- lab: expect match=exact -->
```text
5.054 3.004
```

첫 문장의 토큰 수와 손실 합을 각각 9배로 늘려도 두 계산이 다른지 확인하세요.

[01강에서 이어서 실습하기](../lessons/01-transformers-scaling.md)
