# vLLM 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 스트림의 첫 토큰 지연과 토큰 간격 분리

요청 직후부터 잰 도착 시각입니다. 역할만 전달한 빈 델타와 종료 이벤트를 제외합니다.

```bash
python3 - <<'PY'
events = [(8, ""), (80, "A"), (110, "B"), (150, "C"), (151, None)]
times = [t for t, text in events if text]
print("first_ms", times[0])
print("gaps_ms", [b-a for a,b in zip(times,times[1:])])
PY
```

<!-- lab: expect match=exact -->
```text
first_ms 80
gaps_ms [30, 40]
```

첫 내용의 시각만 90으로 바꿔 보세요. 실제 SSE 청크 하나에 여러 토큰이 포함되면 간격은 청크 단위로 해석합니다.

[강의에서 이어서 실습하기](README.md)
