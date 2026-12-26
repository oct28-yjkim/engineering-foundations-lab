# Terraform 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 계획에서 교체와 단순 갱신 구별하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 계획에서 교체와 단순 갱신 구별하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['b', 'c']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장된 계획의 actions 배열을 본뜬 입력에서 교체가 필요한 주소만 고릅니다.

```bash
python3 - <<'PY'
changes = {"a":["update"],"b":["delete","create"],"c":["create","delete"],"d":["delete"]}
print([name for name,actions in changes.items() if set(actions)=={"create","delete"}])
PY
```

<!-- lab: expect match=exact -->
```text
['b', 'c']
```

교체 두 건의 순서는 서로 다릅니다. 삭제만 있는 d도 검토하려면 조건을 어떻게 바꿔야 하나요?

[01강에서 이어서 실습하기](../lessons/01-language-values.md)
