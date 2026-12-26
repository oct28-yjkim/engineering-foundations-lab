# ClickHouse 실습

[과정 목차](../README.md) · [실습 환경](../../shared/environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 열을 필요한 만큼만 읽을 때의 차이

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 열을 필요한 만큼만 읽을 때의 차이

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `140000 bytes`부터 마지막 줄 `12000 bytes`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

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
