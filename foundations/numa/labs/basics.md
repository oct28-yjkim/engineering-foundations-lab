# NUMA CPU·메모리 배치 실습

[Ubuntu 디스크 빌드와 부팅](../platform-build.md) · [과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-03"></a>

## 서비스가 실제로 쓸 CPU 범위 구하기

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
