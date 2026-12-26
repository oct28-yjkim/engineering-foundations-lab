# Apache Flink · 경계의 숫자 확인하기

- **목적** · 60초와 59초를 각각 어느 분에 넣을지 예상합니다.
- **관련 강의** · [주문 두 건의 시간 창](../lessons/00-windows.md)
- **구조** · 로컬 Python 한 프로세스에서 계산합니다.
- **제약** · 기록된 시각을 넣습니다. 실시간 작업은 실행하지 않습니다.

<a id="local-00"></a>

## 00. 정확히 60초라면

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 정확히 60초라면

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `59 0`부터 마지막 줄 `61 60`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

정오부터 지난 초를 60으로 나눕니다. 몫에 60을 곱하면 각 구간의 시작 시각을 초 단위로 얻습니다.

```bash
python3 - <<'PY'
for second in [59, 60, 61]:
    print(second, second // 60 * 60)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
59 0
60 60
61 60
```
