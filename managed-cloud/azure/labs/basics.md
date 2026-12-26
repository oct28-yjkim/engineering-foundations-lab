# Azure 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 필요한 공급자가 등록됐는지 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 필요한 공급자가 등록됐는지 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['Network', 'Storage']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

연습용 구독에서 사용할 서비스와 등록 상태를 대조합니다.

```bash
python3 - <<'PY'
state = {"Compute":"Registered","Network":"Registering"}
need = ["Compute","Network","Storage"]
print([p for p in need if state.get(p)!="Registered"])
PY
```

<!-- lab: expect match=exact -->
```text
['Network', 'Storage']
```

등록 진행 중과 미등록을 따로 표시해 실제 준비 단계의 판단에 사용합니다.

[00강에서 이어서 실습하기](../lessons/00-subscription-guardrails.md)

<a id="local-01"></a>

## 리소스 그룹 경계 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 리소스 그룹 경계 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `True`부터 마지막 줄 `False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

역할 범위를 경로의 각 요소로 분리해 하위 리소스인지 판정합니다.

```bash
python3 - <<'PY'
scope = "/subscriptions/s/resourceGroups/lab"
for path in [scope+"/providers/db",scope+"2/providers/db"]:
    print(path==scope or path.startswith(scope+"/"))
PY
```

<!-- lab: expect match=exact -->
```text
True
False
```

이름만 비슷한 lab2가 포함되지 않는지 봅니다. 이 검사는 실제 역할 할당 여부를 확인하지 않습니다.

[01강에서 이어서 실습하기](../lessons/01-iam.md)

<a id="local-02"></a>

## 서브넷 경계 검사하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 서브넷 경계 검사하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `10.2.15.0/24 True`부터 마지막 줄 `10.2.16.0/24 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

VNet에 들어가는 두 후보 대역인지 확인합니다.

```bash
python3 - <<'PY'
from ipaddress import ip_network
vnet = ip_network("10.2.0.0/20")
for addr in ("10.2.15.0/24","10.2.16.0/24"):
    print(addr,ip_network(addr).subnet_of(vnet))
PY
```

<!-- lab: expect match=exact -->
```text
10.2.15.0/24 True
10.2.16.0/24 False
```

VNet 크기를 /19로 바꾼 뒤 결과가 달라지는 경계를 확인하세요.

[02강에서 이어서 실습하기](../lessons/02-network.md)

<a id="local-03"></a>

## 노드 풀에서 파드 슬롯 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 노드 풀에서 파드 슬롯 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `18`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

시스템 풀을 제외하고 사용자 풀에서 추가 파드를 수용할 공간을 계산합니다.

```bash
python3 - <<'PY'
pools = [("system",2,30,40),("user",3,30,72)]
for mode,nodes,limit,used in pools:
    if mode=="user": print(nodes*limit-used)
PY
```

<!-- lab: expect match=exact -->
```text
18
```

한 노드가 줄면 기존 사용량보다 한도가 작아집니다. CPU와 메모리 제약도 별도로 봅니다.

[03강에서 이어서 실습하기](../lessons/03-aks.md)

<a id="local-04"></a>

## 최신 복구 가능 시각 대조하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 최신 복구 가능 시각 대조하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `True`부터 마지막 줄 `False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 입력을 UTC로 맞춰 요청한 시점이 복구 범위 안에 있는지 확인합니다.

```bash
python3 - <<'PY'
from datetime import datetime as dt
start,end = map(dt.fromisoformat,["2026-01-02T00:00+00:00","2026-01-02T10:00+00:00"])
for stamp in ["2026-01-02T18:00+09:00","2026-01-02T20:00+09:00"]:
    print(start<=dt.fromisoformat(stamp)<=end)
PY
```

<!-- lab: expect match=exact -->
```text
True
False
```

한국 시각 19시로 바꾸고 예시의 종료 시각과 같은지 확인합니다.

[04강에서 이어서 실습하기](../lessons/04-postgresql.md)

<a id="local-05"></a>

## 관측 로그를 5분 단위로 묶기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 관측 로그를 5분 단위로 묶기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[(0, 5), (5, 7), (10, 1)]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

한 시간 안의 분과 오류 건수로 시간 구간을 만듭니다.

```bash
python3 - <<'PY'
from collections import Counter
buckets = Counter()
for minute,n in [(1,2),(4,3),(5,7),(11,1)]:
    buckets[minute//5*5] += n
print(sorted(buckets.items()))
PY
```

<!-- lab: expect match=exact -->
```text
[(0, 5), (5, 7), (10, 1)]
```

5분 표본이 앞 구간에 들어가지 않도록 경계를 확인합니다.

[05강에서 이어서 실습하기](../lessons/05-monitor.md)

<a id="local-06"></a>

## 리소스 그룹별 비용 변동 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 리소스 그룹별 비용 변동 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `a 2`부터 마지막 줄 `c 3`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

지난 기간과 이번 기간을 비교해 사라진 그룹과 새 그룹도 집계합니다.

```bash
python3 - <<'PY'
old,new = {"a":10,"b":5},{"a":12,"c":3}
for k in sorted(old.keys() | new.keys()):
    print(k,new.get(k,0)-old.get(k,0))
PY
```

<!-- lab: expect match=exact -->
```text
a 2
b -5
c 3
```

총비용은 같아도 세 그룹의 사용량은 달라졌습니다.

[06강에서 이어서 실습하기](../lessons/06-cost.md)

<a id="local-07"></a>

## 노드 복귀와 서비스 복귀 시각 나누기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 노드 복귀와 서비스 복귀 시각 나누기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `3 5 2`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

분 단위로 VM 정상 여부와 HTTP 응답을 관찰합니다.

```bash
python3 - <<'PY'
rows = [(0,False,503),(3,True,503),(5,True,200)]
node = next(t for t,ready,status in rows if ready)
service = next(t for t,ready,status in rows if ready and status==200)
print(node,service,service-node)
PY
```

<!-- lab: expect match=exact -->
```text
3 5 2
```

남은 2분을 설명하려면 파드 Ready 시각과 백엔드 등록 시각을 비교하세요.

[07강에서 이어서 실습하기](../lessons/07-incident-drills.md)
