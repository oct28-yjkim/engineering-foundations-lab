# 개발자 셀프서비스 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 카탈로그 이름 만들기

서비스 이름이 같은 두 팀의 신청을 구별합니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 카탈로그 이름 만들기

1. **Skydive에 요청** “서비스 이름이 같은 두 팀의 신청을 구별합니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 팀 이름과 서비스 이름을 따로 보존할 이유를 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for team in ("books", "orders"):
    print(f"{team}-api")
PY
```

<!-- lab: expect match=exact -->
```text
books-api
orders-api
```

팀 이름과 서비스 이름을 따로 보존할 이유를 찾아보세요.

[01강 · 카탈로그와 배포 입력](../lessons/01-template.md)

<a id="local-02"></a>

## 빠진 단계 찾기

대장 등록과 권한 검사가 끝난 경우 재시도할 단계를 확인합니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 빠진 단계 찾기

1. **Skydive에 요청** “대장 등록과 권한 검사가 끝난 경우 재시도할 단계를 확인합니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 목표 상태가 바뀐 경우에는 완료 표시만으로 충분할까요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
steps = ["catalog", "access", "deployment"]
done = {"access", "catalog"}
print([s for s in steps if s not in done])
PY
```

<!-- lab: expect match=exact -->
```text
['deployment']
```

목표 상태가 바뀐 경우에는 완료 표시만으로 충분할까요?

[02강 · 누락된 쓰기](../lessons/02-resume.md)

<a id="local-03"></a>

## 대기 시간이 차지하는 비율

총 50분 중 승인에 40분을 썼습니다. 배포 실행만 빠르게 만들면 무엇이 남을까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 대기 시간이 차지하는 비율

1. **Skydive에 요청** “총 50분 중 승인에 40분을 썼습니다. 배포 실행만 빠르게 만들면 무엇이 남을까요? 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 실행 시간을 절반으로 줄이면 전체 소요 시간은 45분입니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
wait, run = 40, 10
print(wait * 100 // (wait + run))
PY
```

<!-- lab: expect match=exact -->
```text
80
```

실행 시간을 절반으로 줄이면 전체 소요 시간은 45분입니다.

[03강 · 완료율과 중앙값](../lessons/03-onboarding.md)
