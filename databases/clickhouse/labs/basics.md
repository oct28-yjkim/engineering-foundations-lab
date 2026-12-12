# ClickHouse 실습

[과정 목차](../README.md) · [실습 환경](../../shared/environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 열을 필요한 만큼만 읽을 때의 차이

고정 폭 열 세 개에서 읽을 열의 폭만 합산해 압축 전 읽기량을 구합니다.

```bash
python3 - <<'PY'
width = dict(ts=8, sensor=4, payload=128)
for columns in [list(width),["ts","sensor"]]:
    print(sum(width[c] for c in columns)*1000, "bytes")
PY
```

<!-- lab: expect match=exact -->
```text
140000 bytes
12000 bytes
```

행 수를 두 배로 늘려 보세요. 실제 쿼리에서는 읽은 행과 바이트를 함께 확인합니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-query.md)
