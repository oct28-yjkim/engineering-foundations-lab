# 워크로드 신원과 접근 회수 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 환경별 주체 비교

두 연습용 주체 중 승인된 운영 주체를 골라 봅니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 환경별 주체 비교

1. **Skydive에 요청** “두 연습용 주체 중 승인된 운영 주체를 골라 봅니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 실제 인증에서는 주체 외에 발급자와 대상도 검증해야 합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for env in ("stage", "prod"):
    print(env, f"books/{env}" == "books/prod")
PY
```

<!-- lab: expect match=exact -->
```text
stage False
prod True
```

실제 인증에서는 주체 외에 발급자와 대상도 검증해야 합니다.

[01강 · 역할 발급 판단](../lessons/01-claims.md)

<a id="local-02"></a>

## 허용할 동작 선택

역할에 정의된 세 가지 요청의 교집합을 확인합니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 허용할 동작 선택

1. **Skydive에 요청** “역할에 정의된 세 가지 요청의 교집합을 확인합니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 조회 한 건과 목록 조회를 구분합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
allowed = {"get", "patch"}
asked = {"get", "delete", "list"}
print(sorted(allowed & asked))
PY
```

<!-- lab: expect match=exact -->
```text
['get']
```

조회 한 건과 목록 조회를 구분합니다.

[02강 · 조회와 변경 판정](../lessons/02-scope.md)

<a id="local-03"></a>

## 세션 만료 계산

만료 시각이 15분이면 14분과 15분에 허용 여부가 달라집니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 세션 만료 계산

1. **Skydive에 요청** “만료 시각이 15분이면 14분과 15분에 허용 여부가 달라집니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 그룹에서 빠진 시각과 이미 발급된 세션의 만료를 분리하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for minute in (14, 15):
    print(minute, minute < 15)
PY
```

<!-- lab: expect match=exact -->
```text
14 True
15 False
```

그룹에서 빠진 시각과 이미 발급된 세션의 만료를 분리하세요.

[03강 · 마지막 허용 시점](../lessons/03-revocation.md)
