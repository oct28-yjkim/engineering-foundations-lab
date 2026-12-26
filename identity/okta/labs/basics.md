# Okta 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 토큰의 대상과 만료 경계 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 토큰의 대상과 만료 경계 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `web 110 False`부터 마지막 줄 `api 101 True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서명 검증을 마친 뒤의 가상 클레임으로 만료 시각과 수신자 조건만 비교합니다.

```bash
python3 - <<'PY'
now = 100
for aud,exp in [("web",110),("api",100),("api",101)]:
    print(aud, exp, aud=="api" and now<exp)
PY
```

<!-- lab: expect match=exact -->
```text
web 110 False
api 100 False
api 101 True
```

실습용 조건식은 인증에 사용할 수 없습니다. 실제 검증은 강의에서 발급자와 서명까지 처리하는 라이브러리로 진행합니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-token.md)
