# OpenStack 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 플레이버를 수용할 컴퓨트 호스트 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 플레이버를 수용할 컴퓨트 호스트 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `['node3']`부터 마지막 줄 `[]`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

호스트별 잔여 vCPU와 메모리 GiB가 두 조건을 모두 만족하는지 검사합니다.

```bash
python3 - <<'PY'
hosts = {"node1":(8,3), "node2":(2,16), "node3":(4,8)}
for cores,ram in [(4,8),(4,9)]:
    print([n for n,(cpu,mem) in hosts.items() if cpu>=cores and mem>=ram])
PY
```

<!-- lab: expect match=exact -->
```text
['node3']
[]
```

클러스터 전체 합계가 충분해도 한 VM이 올라갈 호스트가 없을 수 있습니다. 디스크 조건을 추가해 보세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-vm.md)
