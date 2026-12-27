# 공용 AI 플랫폼 운영 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 사용 가능한 모델

승인 목록과 가동 중인 목록에 모두 들어 있는 모델을 찾습니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 사용 가능한 모델

1. **Skydive에 요청** “승인 목록과 가동 중인 목록에 모두 들어 있는 모델을 찾습니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 실제 선택에서는 남은 예산도 확인합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
approved = {"primary", "backup"}
available = {"external", "backup"}
print(sorted(approved & available))
PY
```

<!-- lab: expect match=exact -->
```text
['backup']
```

실제 선택에서는 남은 예산도 확인합니다.

[01강 · 모델 선택 또는 보류](../lessons/01-fallback.md)

<a id="local-02"></a>

## 청구 건수 세기

재전송된 알림이 있어도 독립된 호출은 몇 건인지 셉니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 청구 건수 세기

1. **Skydive에 요청** “재전송된 알림이 있어도 독립된 호출은 몇 건인지 셉니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 시도 이름이 같은 다른 팀을 구분하려면 어떤 정보가 더 필요할까요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
attempts = ["a", "b", "b", "b"]
print(len(attempts), len(set(attempts)))
PY
```

<!-- lab: expect match=exact -->
```text
4 2
```

시도 이름이 같은 다른 팀을 구분하려면 어떤 정보가 더 필요할까요?

[02강 · 팀별 사용액](../lessons/02-ledger.md)

<a id="local-03"></a>

## 누락된 추적 구간

게이트웨이는 기록됐지만 모델과 도구가 관측되지 않았습니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 누락된 추적 구간

1. **Skydive에 요청** “게이트웨이는 기록됐지만 모델과 도구가 관측되지 않았습니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 실행 누락과 기록 누락을 구분할 증거를 먼저 정하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
required = {"gateway", "model", "tool"}
print(sorted(required - {"gateway"}))
PY
```

<!-- lab: expect match=exact -->
```text
['model', 'tool']
```

실행 누락과 기록 누락을 구분할 증거를 먼저 정하세요.

[03강 · 누락 단계 확인](../lessons/03-trace.md)
