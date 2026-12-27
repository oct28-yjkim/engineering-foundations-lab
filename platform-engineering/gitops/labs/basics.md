# GitOps와 지속적 배포 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 산출물 식별자 비교

배포 후보 가운데 테스트와 승인을 모두 거친 항목을 골라 보세요.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 산출물 식별자 비교

1. **Skydive에 요청** “배포 후보 가운데 테스트와 승인을 모두 거친 항목을 골라 보세요. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 승인은 받았지만 테스트가 빠진 c를 구분하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
tested = {"a", "b"}
approved = {"b", "c"}
print(sorted(tested & approved))
PY
```

<!-- lab: expect match=exact -->
```text
['b']
```

승인은 받았지만 테스트가 빠진 c를 구분하세요.

[01강 · 배포 허용 여부](../lessons/01-promotion.md)

<a id="local-02"></a>

## 두 환경의 변경 범위

시험용 환경을 변경 목록에 포함시키지 않고 필요한 차이를 찾습니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 두 환경의 변경 범위

1. **Skydive에 요청** “시험용 환경을 변경 목록에 포함시키지 않고 필요한 차이를 찾습니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 새 구역이 추가될 때 비교 대상과 목표 버전을 따로 정하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
live = {"east": 2, "west": 1, "test": 1}
print([name for name in ("east", "west") if live[name] != 2])
PY
```

<!-- lab: expect match=exact -->
```text
['west']
```

새 구역이 추가될 때 비교 대상과 목표 버전을 따로 정하세요.

[02강 · 변경할 클러스터](../lessons/02-fleet.md)

<a id="local-03"></a>

## 비율의 분모 확인

실패가 한 번이어도 후보 요청 수에 따라 해석이 달라집니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 비율의 분모 확인

1. **Skydive에 요청** “실패가 한 번이어도 후보 요청 수에 따라 해석이 달라집니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 분모가 0일 때는 어떤 상태로 표시할지 생각해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for n in (20, 100):
    print(n, 100 / n)
PY
```

<!-- lab: expect match=exact -->
```text
20 5.0
100 1.0
```

분모가 0일 때는 어떤 상태로 표시할지 생각해 보세요.

[03강 · 진행·보류·중단](../lessons/03-gate.md)
