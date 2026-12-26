# NUMA CPU·메모리 배치 실습

[Ubuntu 디스크 빌드와 부팅](../platform-build.md) · [과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-03"></a>

## 서비스가 실제로 쓸 CPU 범위 구하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 서비스가 실제로 쓸 CPU 범위 구하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `[2, 4] [2]`부터 마지막 줄 `[3] [3]`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

상위 그룹이 허용한 CPU와 서비스가 요청한 CPU의 교집합에서 로컬 노드 후보를 고릅니다.

```bash
python3 - <<'PY'
allowed = {2,3,4,5}
local = {0,1,2,3}
for request in [{0,2,4},{0,1},{3}]:
    effective = allowed & request
    print(sorted(effective), sorted(effective & local))
PY
```

<!-- lab: expect match=exact -->
```text
[2, 4] [2]
[] []
[3] [3]
```

빈 교집합은 배치 계획을 다시 검토할 신호입니다. 실제 적용 범위는 서비스의 cpuset.cpus.effective로 확인하세요.

[03강에서 이어서 실습하기](../lessons/03-service-placement.md)
