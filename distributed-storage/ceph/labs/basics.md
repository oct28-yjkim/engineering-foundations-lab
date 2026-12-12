# Ceph 원리와 데몬 변경 (기본 Python) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 복제본이 같은 호스트에 몰렸을 때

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
