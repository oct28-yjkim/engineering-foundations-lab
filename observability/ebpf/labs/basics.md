# eBPF 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 이벤트의 시작과 종료를 스레드별로 연결하기

두 작업의 시작과 종료가 교차할 때 소요 시간을 구하고 누락을 분리합니다.

```bash
python3 - <<'PY'
starts = {}
for t,tid,event in [(1,7,"in"),(3,8,"in"),(5,7,"out"),(9,8,"out"),(10,9,"out")]:
    if event == "in":
        starts[tid] = t
    else:
        begin = starts.pop(tid,None)
        print(tid, t-begin if begin is not None else "missing")
PY
```

<!-- lab: expect match=exact -->
```text
7 4
8 6
9 missing
```

시작 이벤트가 없는 경우 지연을 0으로 기록하면 분포가 달라집니다. 실제 추적에서는 누락 수도 기록합니다.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
