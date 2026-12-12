# Terragrunt 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 의존 모듈의 변경 영향 추적하기

변경 집합에서 시작해 그 출력을 참조하는 모듈을 반복해 찾습니다.

```bash
python3 - <<'PY'
deps = {"db":{"net"},"api":{"db"},"docs":set()}
changed = {"net"}
while True:
    more = {m for m,refs in deps.items() if refs & changed} - changed
    if not more: break
    changed.update(more)
print(sorted(changed))
PY
```

<!-- lab: expect match=exact -->
```text
['api', 'db', 'net']
```

시작 집합을 db로 바꿉니다. 실행 전제인 net과 변경 영향을 받을 api가 어떻게 구분되는지 확인하세요.

[01강에서 이어서 실습하기](../lessons/01-evaluation-composition.md)
