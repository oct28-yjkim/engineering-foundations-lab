# Cilium Gateway API 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 경로 접두사를 세그먼트 단위로 비교하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 경로 접두사를 세그먼트 단위로 비교하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `/api True True`부터 마지막 줄 `/apix True False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

단순 문자열 비교와 경로 요소 단위 비교를 같은 세 경로에 적용합니다.

```bash
python3 - <<'PY'
prefix = "/api"
for path in ["/api","/api/v1","/apix"]:
    print(path, path.startswith(prefix), path==prefix or path.startswith(prefix+"/"))
PY
```

<!-- lab: expect match=exact -->
```text
/api True True
/api/v1 True True
/apix True False
```

마지막 경로에서 두 판정이 다릅니다. 실제 HTTPRoute에 세 경로를 보내 응답을 비교하세요.

[01강에서 이어서 실습하기](../lessons/01-gateway-api-first-route.md)
