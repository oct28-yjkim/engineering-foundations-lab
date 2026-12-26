# Istio 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 카나리 요청 수를 버전별로 세기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 카나리 요청 수를 버전별로 세기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `0.2 0.5`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

요청 기록에서 새 버전 비중과 그 버전의 오류 비율을 따로 구합니다.

```bash
python3 - <<'PY'
logs = [("v1",200)]*8 + [("v2",200),("v2",503)]
canary = [code for version,code in logs if version=="v2"]
print(len(canary)/len(logs), sum(x>=500 for x in canary)/len(canary))
PY
```

<!-- lab: expect match=exact -->
```text
0.2 0.5
```

전체 오류율은 10%입니다. 새 버전에만 문제가 있으면 전체 비율이 왜 작게 보이는지 확인하세요.

[01강에서 이어서 실습하기](../lessons/01-sidecar-traffic.md)
