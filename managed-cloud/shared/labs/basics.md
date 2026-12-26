# 관리형 클라우드 공통 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 책임 범위에 빠진 작업 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 책임 범위에 빠진 작업 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['restore-test']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

운영할 작업 세 가지와 이미 담당자를 정한 업무를 대조합니다.

```bash
python3 - <<'PY'
tasks = {"patch","restore-test","quota"}
owners = {"patch":"provider","quota":"team"}
print(sorted(tasks-set(owners)))
PY
```

<!-- lab: expect match=exact -->
```text
['restore-test']
```

복구 훈련 담당자를 추가한 뒤 빈 목록이 되는지 확인합니다.

[00강에서 이어서 실습하기](../lessons/00-overview.md)

<a id="local-01"></a>

## 역할별 허용 작업 합치기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 역할별 허용 작업 합치기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['update']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 역할이 주는 권한을 합친 뒤 업무에 필요하지 않은 항목을 찾습니다.

```bash
python3 - <<'PY'
roles = {"reader":{"get","list"},"editor":{"get","update"}}
grants = set.union(*roles.values())
print(sorted(grants-{"get","list"}))
PY
```

<!-- lab: expect match=exact -->
```text
['update']
```

editor를 제외해 다시 확인합니다. 조건부 정책이나 명시적 거부는 이 예제의 범위 밖입니다.

[01강에서 이어서 실습하기](../lessons/01-iam.md)

<a id="local-02"></a>

## 네트워크 주소 중복 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 네트워크 주소 중복 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `10.0.1.0/24 True`부터 마지막 줄 `10.1.0.0/24 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기존 대역과 두 후보 대역의 교집합을 검사합니다.

```bash
python3 - <<'PY'
from ipaddress import ip_network
existing = ip_network("10.0.0.0/16")
for candidate in ["10.0.1.0/24","10.1.0.0/24"]:
    print(candidate, existing.overlaps(ip_network(candidate)))
PY
```

<!-- lab: expect match=exact -->
```text
10.0.1.0/24 True
10.1.0.0/24 False
```

두 번째 주소를 10.0.255.0/24로 바꾸면 기존 대역의 마지막 블록까지 포함되는지 확인할 수 있습니다.

[02강에서 이어서 실습하기](../lessons/02-network.md)

<a id="local-03"></a>

## 노드 한 대를 비울 여유 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 노드 한 대를 비울 여유 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `3 True`부터 마지막 줄 `5 True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

노드별로 이미 요청된 CPU를 제외하고 첫 노드의 파드를 옮길 공간이 있는지 봅니다.

```bash
python3 - <<'PY'
used = [3,3,2]
for capacity in (4,5):
    free = sum(capacity-n for n in used[1:])
    print(free, free>=used[0])
PY
```

<!-- lab: expect match=exact -->
```text
3 True
5 True
```

마지막 노드의 사용량을 3으로 올리세요. 이 계산은 CPU 1개짜리 파드만 가정합니다.

[03강에서 이어서 실습하기](../lessons/03-kubernetes.md)

<a id="local-04"></a>

## 복구 지점과 복구 시간을 따로 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복구 지점과 복구 시간을 따로 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `loss window 8 downtime 13`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

분 단위의 백업·장애·재개 시각으로 유실 가능 구간과 중단 구간을 나눕니다.

```bash
python3 - <<'PY'
backup, failed, restored = 10, 18, 31
print("loss window", failed-backup, "downtime", restored-failed)
PY
```

<!-- lab: expect match=exact -->
```text
loss window 8 downtime 13
```

복구 시각을 25분으로 앞당겨도 백업 이후 유실 가능 구간은 그대로입니다.

[04강에서 이어서 실습하기](../lessons/04-database.md)

<a id="local-05"></a>

## 전체 오류 비율 올바르게 구하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 전체 오류 비율 올바르게 구하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `1.0%`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

요청 수가 크게 다른 두 인스턴스의 성공·실패를 합칩니다.

```bash
python3 - <<'PY'
rows = [(10,2),(990,8)]
rate = sum(e for n,e in rows)/sum(n for n,e in rows)
print(f"{rate:.1%}")
PY
```

<!-- lab: expect match=exact -->
```text
1.0%
```

각 인스턴스의 오류율을 단순 평균한 값과 비교합니다.

[05강에서 이어서 실습하기](../lessons/05-observability.md)

<a id="local-06"></a>

## 예산을 넘기는 첫날 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 예산을 넘기는 첫날 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `4 65`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

샘플 비용의 누적액을 계산하고 예산에 도달하는 날을 찾습니다.

```bash
python3 - <<'PY'
from itertools import accumulate
for day,total in enumerate(accumulate([12,18,15,20]),1):
    if total>=50:
        print(day,total)
        break
PY
```

<!-- lab: expect match=exact -->
```text
4 65
```

기준을 40으로 낮추면 하루 일찍 알림을 받을 수 있습니다. 알림만으로 지출이 멈추지는 않습니다.

[06강에서 이어서 실습하기](../lessons/06-cost.md)

<a id="local-07"></a>

## 장애 전후 타임라인 구성하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 장애 전후 타임라인 구성하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['deploy', 'error', 'recovered'] 11`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서로 다른 기록을 같은 시간 단위로 정렬해 첫 이상 징후와 복구 사이를 계산합니다.

```bash
python3 - <<'PY'
events = [(23,"recovered"),(12,"error"),(10,"deploy")]
events.sort()
print([e for t,e in events], events[-1][0]-events[1][0])
PY
```

<!-- lab: expect match=exact -->
```text
['deploy', 'error', 'recovered'] 11
```

시간상 먼저 일어난 배포를 원인으로 확정하려면 영향받지 않은 비교군의 상태도 확인해야 합니다.

[07강에서 이어서 실습하기](../lessons/07-incident-response.md)
