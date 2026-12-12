# llm-d 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 워커별 대기열을 반영해 요청 나누기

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
