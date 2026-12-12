# Cilium Gateway API 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 경로 접두사를 세그먼트 단위로 비교하기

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
