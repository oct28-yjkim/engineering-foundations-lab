# Kafka 실습

[과정 목차](../README.md) · [실습 환경](local-lab.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 파티션별 소비 지연 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 파티션별 소비 지연 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `{0: 1, 1: 50, 2: 0} total 51`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

로그 끝 오프셋과 다음에 읽을 커밋 오프셋의 차이를 구합니다.

```bash
python3 - <<'PY'
end = {0:120,1:70,2:44}
committed = {0:119,1:20,2:44}
lag = {p:end[p]-committed[p] for p in end}
print(lag, "total", sum(lag.values()))
PY
```

<!-- lab: expect match=exact -->
```text
{0: 1, 1: 50, 2: 0} total 51
```

1번만 70까지 커밋하면 지연 합계가 1이 됩니다. 커밋 정보가 없는 파티션을 0으로 처리하면 왜 위험할까요?

[00강에서 이어서 실습하기](../lessons/00-overview-first-message.md)
