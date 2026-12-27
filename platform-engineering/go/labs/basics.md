# Go 인프라 프로그래밍 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. Go 설치 전에 입력과 기대 결과부터 정해 보는 예제입니다. 본 강의는 Go로 실행합니다.

<a id="local-01"></a>

## 목표값의 경계

Go CLI에 넣을 입력값을 고르기 전에 허용 경계를 계산해 봅니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 목표값의 경계

1. **Skydive에 요청** “Go CLI에 넣을 입력값을 고르기 전에 허용 경계를 계산해 봅니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 목표 0과 값이 생략된 경우를 구분하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
print([v for v in (-1, 0, 10, 11) if 0 <= v <= 10])
PY
```

<!-- lab: expect match=exact -->
```text
[0, 10]
```

목표 0과 값이 생략된 경우를 구분하세요.

[01강 · 추가·제거 개수](../lessons/01-plan.md)

<a id="local-02"></a>

## 작업 묶음 계산

같은 시간이 걸리는 작업 7개를 작업자 3개가 나눠 받습니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 작업 묶음 계산

1. **Skydive에 요청** “같은 시간이 걸리는 작업 7개를 작업자 3개가 나눠 받습니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 이 값은 가정한 최소 묶음 수입니다. Go 고루틴 실행 순서까지 정해지지는 않습니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
from math import ceil
print(ceil(7 / 3))
PY
```

<!-- lab: expect match=exact -->
```text
3
```

이 값은 가정한 최소 묶음 수입니다. Go 고루틴 실행 순서까지 정해지지는 않습니다.

[02강 · 완료 건수와 오류](../lessons/02-pool.md)

<a id="local-03"></a>

## 없는 키와 값 0

메모리에 0을 기록한 상태와 한 번도 기록하지 않은 상태를 비교합니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 없는 키와 값 0

1. **Skydive에 요청** “메모리에 0을 기록한 상태와 한 번도 기록하지 않은 상태를 비교합니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** Go의 맵 조회에서도 두 번째 반환값으로 존재 여부를 읽습니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
state = {"east": 0}
for k in ("east", "west"):
    print(state.get(k, 0), k in state)
PY
```

<!-- lab: expect match=exact -->
```text
0 True
0 False
```

Go의 맵 조회에서도 두 번째 반환값으로 존재 여부를 읽습니다.

[03강 · 필요한 경우에만 쓰기](../lessons/03-reconcile.md)
