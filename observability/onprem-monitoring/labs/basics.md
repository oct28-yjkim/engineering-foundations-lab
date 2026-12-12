# 온프레미스 모니터링 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 중복 수집한 시계열 식별하기

같은 시각에 두 수집기가 보고한 대상별 상태를 비교합니다.

```bash
python3 - <<'PY'
rows = [("a","db",1),("b","db",1),("a","api",1),("b","api",0)]
grouped = {}
for replica,job,up in rows:
    grouped.setdefault(job,set()).add(up)
for job,values in sorted(grouped.items()):
    print(job, sorted(values))
PY
```

<!-- lab: expect match=exact -->
```text
api [0, 1]
db [1]
```

api 값이 다를 때는 두 수집기의 대상 주소와 오류를 대조하세요. 단순 합산은 대상 수를 부풀립니다.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
