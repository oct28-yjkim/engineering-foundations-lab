# Ceph 원리와 데몬 변경 (기본 Python) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 복제본이 같은 호스트에 몰렸을 때

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복제본이 같은 호스트에 몰렸을 때

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `1 False`부터 마지막 줄 `2 True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

복제 수를 고정하고 첫 번째 호스트가 사라진 뒤 남는 복제본 수를 계산합니다.

```bash
python3 - <<'PY'
hosts = {"osd0":"a", "osd1":"a", "osd2":"b", "osd3":"c"}
for replicas in [["osd0","osd1","osd2"],["osd0","osd2","osd3"]]:
    left = [r for r in replicas if hosts[r] != "a"]
    print(len(left), len(left)>=2)
PY
```

<!-- lab: expect match=exact -->
```text
1 False
2 True
```

예시의 최소 복제 수는 2입니다. 실제 클러스터 상태와 별개로 장애 도메인이 왜 중요한지 봅니다.

[00강에서 이어서 실습하기](../lessons/00-why-ceph.md)
