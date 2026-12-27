# 서비스 신뢰성 엔지니어링 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 실패 허용량 계산

가상 주문 20만 건에서 1,000건당 한 건을 허용합니다. 이미 150건 실패했습니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 실패 허용량 계산

1. **Skydive에 요청** “가상 주문 20만 건에서 1,000건당 한 건을 허용합니다. 이미 150건 실패했습니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 예산 잔량과 현재 소진 속도는 서로 다른 값입니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
total, failed = 200000, 150
print(total // 1000 - failed)
PY
```

<!-- lab: expect match=exact -->
```text
50
```

예산 잔량과 현재 소진 속도는 서로 다른 값입니다.

[01강 · 즉시 호출 여부](../lessons/01-burn.md)

<a id="local-02"></a>

## 장애 중 적체량 계산

초당 도착 210건, 처리 200건이 1분 동안 계속됩니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 장애 중 적체량 계산

1. **Skydive에 요청** “초당 도착 210건, 처리 200건이 1분 동안 계속됩니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 앞으로 초당 20건씩 더 처리하면 30초가 필요합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
print(max(0, 210 - 200) * 60)
PY
```

<!-- lab: expect match=exact -->
```text
600
```

앞으로 초당 20건씩 더 처리하면 30초가 필요합니다.

[02강 · 남은 처리 여유](../lessons/02-reserve.md)

<a id="local-03"></a>

## 연속 성공 확인

성공 직후 실패하면 연속 기록을 다시 시작합니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 연속 성공 확인

1. **Skydive에 요청** “성공 직후 실패하면 연속 기록을 다시 시작합니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 마지막 성공 시각과 연속 성공 기준의 차이를 확인하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
streak = 0
for ok in [True, False, True, True]:
    streak = streak + 1 if ok else 0
    print(streak)
PY
```

<!-- lab: expect match=exact -->
```text
1
0
1
2
```

마지막 성공 시각과 연속 성공 기준의 차이를 확인하세요.

[03강 · 접수 재개 판단](../lessons/03-restore.md)
