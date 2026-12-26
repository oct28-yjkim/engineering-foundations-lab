# 분산 시스템 성능 분석 실습

[과정 목차](../README.md) · [실습 준비](../README.md#실습-준비) · [Docker 실습](stack.md) · [검증 기록](validation.md)

이 예제는 Bash와 Python 3.10 이상으로 실행합니다. 두 조회를 동시에 시작해 모두 끝나면 응답한다고 가정합니다. 시간 단위는 밀리초입니다.

<a id="local-00"></a>

## 재고 조회를 줄이면 주문도 빨라질까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 재고 조회를 줄이면 주문도 빨라질까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 4줄과 순서대로 대조하세요. 첫 줄 `40 100 120`부터 마지막 줄 `10 30 50`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for stock, wait in [(40, 80), (10, 80), (40, 10), (10, 10)]:
    payment = wait + 20
    print(stock, payment, 10 + max(stock, payment) + 10)
PY
```

<!-- lab: expect match=exact -->
```text
40 100 120
10 100 120
40 30 60
10 30 50
```

세 열은 재고 조회, 결제 금액 조회, 전체 주문 시간입니다. 가운데의 `max`를 두 값의 합으로 바꾸면 두 호출을 순차로 처리하는 조건입니다. [00강](../lessons/00-orders.md)에서 실제 HTTP 호출로 비교합니다.
