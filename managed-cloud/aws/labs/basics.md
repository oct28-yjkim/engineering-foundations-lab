# AWS 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 계정과 리전이 맞는 실행만 고르기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 계정과 리전이 맞는 실행만 고르기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

연습용 대상으로 정한 계정과 리전을 함께 대조합니다.

```bash
python3 - <<'PY'
target = ("lab","ap-northeast-2")
for item in [("prod","ap-northeast-2"),("lab","us-east-1"),target]:
    print(item==target)
PY
```

<!-- lab: expect match=exact -->
```text
False
False
True
```

실제 실행 전에는 강의에서 조회한 계정과 리전으로 두 값을 확인합니다.

[00강에서 이어서 실습하기](../lessons/00-account-guardrails.md)

<a id="local-01"></a>

## 위임 세션과 원래 호출 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 위임 세션과 원래 호출 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `assumed-role Reader demo`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

가상 ARN의 리소스 부분에서 역할 이름과 세션 이름을 구분합니다.

```bash
python3 - <<'PY'
arn = "arn:aws:sts::000000000000:assumed-role/Reader/demo"
kind,role,session = arn.split(":",5)[-1].split("/")
print(kind,role,session)
PY
```

<!-- lab: expect match=exact -->
```text
assumed-role Reader demo
```

세션 이름만 바꾸고 같은 역할인지 확인합니다. 이 문자열만으로 실제 권한을 판단할 수는 없습니다.

[01강에서 이어서 실습하기](../lessons/01-iam.md)

<a id="local-02"></a>

## 서브넷별 기본 경로 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 서브넷별 기본 경로 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `public igw`부터 마지막 줄 `private nat`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 라우팅 테이블에서 기본 경로가 가리키는 대상을 추출합니다.

```bash
python3 - <<'PY'
routes = {"public":{"0.0.0.0/0":"igw"},"private":{"0.0.0.0/0":"nat"}}
for subnet,table in routes.items():
    print(subnet,table.get("0.0.0.0/0","none"))
PY
```

<!-- lab: expect match=exact -->
```text
public igw
private nat
```

private의 기본 경로를 빼고 내부 대역 경로가 남아 있는지 대조합니다.

[02강에서 이어서 실습하기](../lessons/02-network.md)

<a id="local-03"></a>

## 업그레이드 전 노드 그룹 비교하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 업그레이드 전 노드 그룹 비교하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `{'green': 2}`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

노드 그룹의 원하는 개수와 실제 준비된 개수 차이를 확인합니다.

```bash
python3 - <<'PY'
groups = [("blue",3,3),("green",3,1)]
print({name:wanted-ready for name,wanted,ready in groups if wanted!=ready})
PY
```

<!-- lab: expect match=exact -->
```text
{'green': 2}
```

green의 준비 수를 3으로 바꾸고 차이가 사라진 뒤 교체를 검토합니다.

[03강에서 이어서 실습하기](../lessons/03-eks.md)

<a id="local-04"></a>

## 복원본 데이터 검산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복원본 데이터 검산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[(3, 20)]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

키와 금액을 함께 비교해 복원 시점 이후 빠진 데이터를 찾습니다.

```bash
python3 - <<'PY'
before = {1:30,2:40,3:20}
restored = {1:30,2:40}
print(sorted(before.items()-restored.items()))
PY
```

<!-- lab: expect match=exact -->
```text
[(3, 20)]
```

복원본의 2번 값을 50으로 바꾸면 존재하는 행의 값 차이도 드러납니다.

[04강에서 이어서 실습하기](../lessons/04-rds.md)

<a id="local-05"></a>

## 연속 임계 초과만 알림으로 묶기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 연속 임계 초과만 알림으로 묶기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `4`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

1분별 평균을 받아 2분 연속 80 이상인 첫 시각을 구합니다.

```bash
python3 - <<'PY'
values = [81,50,84,88]
for end in range(2,len(values)+1):
    if min(values[end-2:end])>=80:
        print(end)
        break
PY
```

<!-- lab: expect match=exact -->
```text
4
```

누락 표본이 있으면 정상 값처럼 채워도 되는지 먼저 정해야 합니다.

[05강에서 이어서 실습하기](../lessons/05-cloudwatch.md)

<a id="local-06"></a>

## 비용 태그가 빠진 금액 모으기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 비용 태그가 빠진 금액 모으기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `{'lab': 12, 'untagged': 3}`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

표본 청구 행을 Project 태그로 묶고 미지정 금액도 포함합니다.

```bash
python3 - <<'PY'
from collections import Counter
cost = Counter()
for tags,amount in [({"Project":"lab"},5),({},3),({"Project":"lab"},7)]:
    cost[tags.get("Project","untagged")] += amount
print(dict(cost))
PY
```

<!-- lab: expect match=exact -->
```text
{'lab': 12, 'untagged': 3}
```

합계가 원본의 15와 같은지 확인한 뒤 미지정 항목의 담당자를 찾습니다.

[06강에서 이어서 실습하기](../lessons/06-cost.md)

<a id="local-07"></a>

## 복구 직후 재실패 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복구 직후 재실패 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `2 5`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

노드와 DB가 동시에 정상인 첫 시점과 계속 정상으로 유지된 시점을 구분합니다.

```bash
python3 - <<'PY'
samples = [(False,True),(True,True),(True,False),(True,True),(True,True)]
ok = [all(row) for row in samples]
print(ok.index(True)+1, next(i+1 for i in range(1,len(ok)) if ok[i-1] and ok[i]))
PY
```

<!-- lab: expect match=exact -->
```text
2 5
```

두 번째 표본만 보고 복구를 선언하면 바로 다음 실패를 놓칩니다.

[07강에서 이어서 실습하기](../lessons/07-incident-drills.md)

<a id="local-08"></a>

## 조직 계정과 역할 배포 대상 대조하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 조직 계정과 역할 배포 대상 대조하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['test']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

운영 대상에서 제외한 계정을 뺀 뒤 누락된 역할 배포를 찾습니다.

```bash
python3 - <<'PY'
accounts = {"dev","test","prod","archive"}
deployed = {"prod","dev"}
print(sorted(accounts-{"archive"}-deployed))
PY
```

<!-- lab: expect match=exact -->
```text
['test']
```

새 계정을 추가할 때 대상 목록에서 빠졌는지 같은 방식으로 검사합니다.

[08강에서 이어서 실습하기](../lessons/08-multi-account-iam.md)

<a id="local-09"></a>

## 왕복 경로가 모두 있는 연결 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 왕복 경로가 모두 있는 연결 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[('a', 'c')]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

허브에 등록한 두 방향의 전달 경로를 쌍으로 비교합니다.

```bash
python3 - <<'PY'
routes = {("a","b"),("b","a"),("a","c")}
print(sorted((src,dst) for src,dst in routes if (dst,src) not in routes))
PY
```

<!-- lab: expect match=exact -->
```text
[('a', 'c')]
```

c에서 a로 가는 반환 경로를 추가하고 다시 계산합니다.

[09강에서 이어서 실습하기](../lessons/09-transit-gateway.md)

<a id="local-10"></a>

## 두 단계 대상 그룹의 정상 교집합

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 두 단계 대상 그룹의 정상 교집합

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['az-b']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

요청이 첫 로드밸런서와 두 번째 대상 그룹을 모두 통과할 수 있는 가용 영역을 찾습니다.

```bash
python3 - <<'PY'
nlb = {"az-a","az-b"}
alb = {"az-b","az-c"}
print(sorted(nlb & alb))
PY
```

<!-- lab: expect match=exact -->
```text
['az-b']
```

이 예제는 영역 내 전달만 가정합니다. 교차 영역 설정이 다르면 실제 전달 경로를 다시 봅니다.

[10강에서 이어서 실습하기](../lessons/10-nlb-alb.md)

<a id="local-11"></a>

## 전환 비율과 관측 비율 비교하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 전환 비율과 관측 비율 비교하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `observed % 23.0 gap pp 3.0`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

응답 200개 중 새 주소를 받은 건수와 목표 가중치의 차이를 구합니다.

```bash
python3 - <<'PY'
old,new = 154,46
target = 20
print("observed %",100*new/(old+new),"gap pp",100*new/(old+new)-target)
PY
```

<!-- lab: expect match=exact -->
```text
observed % 23.0 gap pp 3.0
```

DNS 응답 수와 실제 요청 수는 다를 수 있습니다. 캐시가 만료된 뒤 같은 기간을 비교하세요.

[11강에서 이어서 실습하기](../lessons/11-weighted-dns-cutover.md)

<a id="local-12"></a>

## 거부된 흐름과 바이트 수 집계하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 거부된 흐름과 바이트 수 집계하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `{'ACCEPT': 600, 'REJECT': 60}`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

샘플 흐름 로그의 마지막 두 열을 읽고 ACCEPT와 REJECT를 나눕니다.

```bash
python3 - <<'PY'
from collections import Counter
totals = Counter()
for line in ["eni-a 600 ACCEPT","eni-a 20 REJECT","eni-b 40 REJECT"]:
    interface,size,action = line.split()
    totals[action] += int(size)
print(dict(totals))
PY
```

<!-- lab: expect match=exact -->
```text
{'ACCEPT': 600, 'REJECT': 60}
```

전체 건수와 바이트 수는 다른 지표입니다. 인터페이스별로 키를 나눠 확인하세요.

[12강에서 이어서 실습하기](../lessons/12-flowlogs-reachability.md)

<a id="local-13"></a>

## 감사 기록의 중복 이벤트 제거하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 감사 기록의 중복 이벤트 제거하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[(5, 'start'), (9, 'stop')]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

가상의 변경 기록을 eventID로 중복 제거한 뒤 시간순으로 정렬합니다.

```bash
python3 - <<'PY'
rows = [("e2",9,"stop"),("e1",5,"start"),("e1",5,"start")]
events = {key:(time,action) for key,time,action in rows}
print(sorted(events.values()))
PY
```

<!-- lab: expect match=exact -->
```text
[(5, 'start'), (9, 'stop')]
```

같은 종류의 작업이라도 eventID가 다르면 별도 이벤트로 남겨야 합니다.

[13강에서 이어서 실습하기](../lessons/13-cloudtrail-investigation.md)

<a id="local-14"></a>

## 컨테이너 태스크 배포 수렴 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 컨테이너 태스크 배포 수렴 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서비스별 목표·실행 중·대기 중 태스크 수를 비교합니다.

```bash
python3 - <<'PY'
for desired,running,pending in [(2,1,1),(2,2,0)]:
    print(running==desired and pending==0)
PY
```

<!-- lab: expect match=exact -->
```text
False
True
```

개수 일치는 첫 조건입니다. 실제 배포에서는 이미지 리비전과 대상 그룹의 상태도 확인합니다.

[14강에서 이어서 실습하기](../lessons/14-ecs-fargate.md)

<a id="local-15"></a>

## 날짜 파티션 필터로 읽는 양 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 날짜 파티션 필터로 읽는 양 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `260 60`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

카탈로그에 기록된 날짜별 파일 크기 MiB를 사용합니다.

```bash
python3 - <<'PY'
sizes = {"01":80,"02":120,"03":60}
print(sum(sizes.values()),sum(v for k,v in sizes.items() if k>="03"))
PY
```

<!-- lab: expect match=exact -->
```text
260 60
```

필터를 02로 바꿔 추정치를 다시 구하고 실제 조회에서 스캔 바이트와 비교합니다.

[15강에서 이어서 실습하기](../lessons/15-glue-athena.md)

<a id="local-16"></a>

## DNS 전달 규칙의 가장 긴 접미사 고르기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** DNS 전달 규칙의 가장 긴 접미사 고르기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `db.example.test`부터 마지막 줄 `default`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

도메인 경계를 지키면서 두 전달 규칙 중 더 구체적인 것을 찾습니다.

```bash
python3 - <<'PY'
rules = ["example.test","db.example.test"]
for name in ["x.db.example.test","notexample.test"]:
    hits = [r for r in rules if name==r or name.endswith("."+r)]
    print(max(hits,key=len,default="default"))
PY
```

<!-- lab: expect match=exact -->
```text
db.example.test
default
```

두 번째 이름이 첫 규칙에 잡히지 않는 이유를 점 경계로 설명해 보세요.

[16강에서 이어서 실습하기](../lessons/16-route53-resolver.md)

<a id="local-17"></a>

## StackSet 배포가 빠진 계정·리전 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** StackSet 배포가 빠진 계정·리전 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[('b', 'west')]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 계정과 두 리전의 예상 조합에서 완료 목록을 뺍니다.

```bash
python3 - <<'PY'
from itertools import product
targets = set(product(["a","b"],["east","west"]))
done = {("a","east"),("a","west"),("b","east")}
print(sorted(targets-done))
PY
```

<!-- lab: expect match=exact -->
```text
[('b', 'west')]
```

단순히 성공 횟수만 세면 중복 배포를 놓칠 수 있습니다.

[17강에서 이어서 실습하기](../lessons/17-cloudformation-stacksets.md)

<a id="local-18"></a>

## 빌드와 배포 아티팩트 대조하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 빌드와 배포 아티팩트 대조하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 빌드 파일을 배포했는지 SHA-256 지문을 비교합니다.

```bash
python3 - <<'PY'
from hashlib import sha256
expected = sha256(b"build v2").digest()
for content in [b"build v1", b"build v2"]:
    print(sha256(content).digest()==expected)
PY
```

<!-- lab: expect match=exact -->
```text
False
True
```

실제 파이프라인에서는 수정되지 않은 원본 바이트와 해당 빌드의 기록을 사용합니다.

[18강에서 이어서 실습하기](../lessons/18-codepipeline.md)

<a id="local-19"></a>

## 중복 전달된 메시지를 한 번만 반영하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 중복 전달된 메시지를 한 번만 반영하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `2 10`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

재시도된 이벤트의 고유 ID를 저장하고 반영할 금액을 합산합니다.

```bash
python3 - <<'PY'
seen, total = set(), 0
for key,amount in [("x",3),("y",7),("x",3)]:
    if key in seen: continue
    seen.add(key)
    total += amount
print(len(seen), total)
PY
```

<!-- lab: expect match=exact -->
```text
2 10
```

프로세스가 다시 시작되면 메모리의 ID는 사라집니다. 업무 데이터와 처리 기록을 함께 저장할 지점을 정하세요.

[19강에서 이어서 실습하기](../lessons/19-events-messaging.md)

<a id="local-20"></a>

## 요청당 비용과 고정 비용의 경계 구하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 요청당 비용과 고정 비용의 경계 구하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `200 -200`부터 마지막 줄 `400 200`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

예시 단가로 요청당 2원과 시간당 600원을 같은 한 시간에 비교합니다.

```bash
python3 - <<'PY'
for n in (200,300,400):
    print(n, 2*n-600)
PY
```

<!-- lab: expect match=exact -->
```text
200 -200
300 0
400 200
```

두 방식이 같은 품질과 응답 시간 목표를 만족할 때만 이 차이를 해석합니다.

[20강에서 이어서 실습하기](../lessons/20-bedrock-sagemaker.md)

<a id="local-21"></a>

## 캐시 적중과 원본 요청 분리하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 캐시 적중과 원본 요청 분리하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `0.75 1`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

차단된 요청은 캐시 적중률 분모에서 제외하고 통과한 요청으로만 계산합니다.

```bash
python3 - <<'PY'
states = ["Hit","Miss","Blocked","Hit","Hit"]
allowed = [x for x in states if x!="Blocked"]
print(allowed.count("Hit")/len(allowed),allowed.count("Miss"))
PY
```

<!-- lab: expect match=exact -->
```text
0.75 1
```

차단된 요청을 추가해도 이 예시의 적중률은 바뀌지 않습니다.

[21강에서 이어서 실습하기](../lessons/21-cloudfront-waf.md)

<a id="local-22"></a>

## 조직 단위별 기준 설정 누락 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 조직 단위별 기준 설정 누락 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `prod []`부터 마지막 줄 `test ['backup']`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

연습용 기준 두 가지가 적용된 조직 단위를 찾고 빠진 항목을 표시합니다.

```bash
python3 - <<'PY'
baseline = {"logs","backup"}
units = {"prod":{"logs","backup"},"test":{"logs"}}
for unit,enabled in units.items():
    print(unit,sorted(baseline-enabled))
PY
```

<!-- lab: expect match=exact -->
```text
prod []
test ['backup']
```

test의 설정에 backup을 포함한 뒤 두 줄이 모두 빈 목록인지 확인합니다.

[22강에서 이어서 실습하기](../lessons/22-control-tower-landing-zone.md)
