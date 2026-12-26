# llm-d 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 워커별 대기열을 반영해 요청 나누기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 워커별 대기열을 반영해 요청 나누기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `gpu-b 20`부터 마지막 줄 `gpu-a 40`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

각 워커가 남은 토큰을 처리하는 시간이 가장 짧은 곳부터 세 요청을 보냅니다.

```bash
python3 - <<'PY'
queued = {"gpu-a": 30, "gpu-b": 0}
for tokens in [20, 40, 10]:
    target = min(queued, key=queued.get)
    queued[target] += tokens
    print(target, queued[target])
PY
```

<!-- lab: expect match=exact -->
```text
gpu-b 20
gpu-b 60
gpu-a 40
```

토큰 수 대신 요청 개수로만 배치하면 어떤 요청에서 선택이 바뀌는지 비교하세요.

[강의에서 이어서 실습하기](README.md)
