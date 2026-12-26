# Kubeflow 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 같은 학습 결과에 품질 기준만 다시 적용하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 같은 학습 결과에 품질 기준만 다시 적용하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `v1 False True`부터 마지막 줄 `v2 False True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

학습 캐시 키에는 데이터 버전과 시드를 넣습니다. 평가 단계는 매번 새 기준을 읽습니다.

```bash
python3 - <<'PY'
cache = {}
for version, seed, threshold in [("v1",42,.95),("v1",42,1.1),("v2",42,.95)]:
    key = (version, seed)
    hit = key in cache
    score = cache.setdefault(key, .97)
    print(version, hit, score >= threshold)
PY
```

<!-- lab: expect match=exact -->
```text
v1 False True
v1 True False
v2 False True
```

두 번째 실행은 캐시가 있어도 실패합니다. LAB 04의 실제 실행 화면에서 이 두 상태를 구분합니다.

[강의에서 이어서 실습하기](README.md)
