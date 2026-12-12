# Databricks 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 같은 배치를 두 번 처리해도 합계 유지하기

이벤트 ID를 키로 사용해 재처리와 단순 추가를 비교합니다.

```bash
python3 - <<'PY'
batch = [("a",7), ("b",11)]
rows, table = [], {}
for _ in range(2):
    rows.extend(batch)
    table.update(batch)
    print(sum(v for _,v in rows), sum(table.values()))
PY
```

<!-- lab: expect match=exact -->
```text
18 18
36 18
```

두 번째 배치에서 a의 값만 바꾸면 갱신과 중복 제거를 구분할 수 있습니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-table.md)
