# GCP 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 프로젝트 선택과 결제 연결 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 프로젝트 선택과 결제 연결 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `prod False`부터 마지막 줄 `lab-b True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

예시 프로젝트의 선택 상태와 결제 계정 연결 여부를 함께 확인합니다.

```bash
python3 - <<'PY'
billing = {"lab-a":False,"lab-b":True}
for active in ["prod","lab-a","lab-b"]:
    print(active,active.startswith("lab-") and billing.get(active,False))
PY
```

<!-- lab: expect match=exact -->
```text
prod False
lab-a False
lab-b True
```

실제 리소스 생성 전에는 대상 프로젝트 ID를 명시적으로 대조합니다.

[00강에서 이어서 실습하기](../lessons/00-project-guardrails.md)

<a id="local-01"></a>

## 역할 바인딩에서 서비스 계정만 추출하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 역할 바인딩에서 서비스 계정만 추출하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['worker@example.test']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

연습용 멤버 목록에서 사용자와 서비스 계정 항목을 구분합니다.

```bash
python3 - <<'PY'
members = ["user:a@example.test","serviceAccount:worker@example.test"]
print([m.split(":",1)[1] for m in members if m.startswith("serviceAccount:")])
PY
```

<!-- lab: expect match=exact -->
```text
['worker@example.test']
```

추출한 주체의 역할과 그 계정을 대신 사용할 수 있는 주체는 각각 확인해야 합니다.

[01강에서 이어서 실습하기](../lessons/01-iam.md)

<a id="local-02"></a>

## 보조 IP 대역 분할하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 보조 IP 대역 분할하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `8 10.8.0.0/24 10.8.7.0/24`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

예시 파드 주소 풀을 같은 크기의 여덟 부분으로 나눕니다.

```bash
python3 - <<'PY'
from ipaddress import ip_network
nets = list(ip_network("10.8.0.0/21").subnets(new_prefix=24))
print(len(nets),nets[0],nets[-1])
PY
```

<!-- lab: expect match=exact -->
```text
8 10.8.0.0/24 10.8.7.0/24
```

노드당 블록을 /25로 바꾸면 수용 가능한 블록 수가 두 배가 됩니다. 실제 예약 규칙은 별도로 확인합니다.

[02강에서 이어서 실습하기](../lessons/02-network.md)

<a id="local-03"></a>

## 존별 노드 수와 전체 수 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 존별 노드 수와 전체 수 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `2 0`부터 마지막 줄 `6 4`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

각 존에 노드를 두 개씩 두는 구성에서 한 존을 제외한 뒤 남는 노드 수를 구합니다.

```bash
python3 - <<'PY'
for zones in (1,3):
    per_zone = 2
    print(zones*per_zone,(zones-1)*per_zone)
PY
```

<!-- lab: expect match=exact -->
```text
2 0
6 4
```

전체 노드 수를 입력받는 설정과 존당 수를 입력받는 설정을 구분하세요.

[03강에서 이어서 실습하기](../lessons/03-gke.md)

<a id="local-04"></a>

## 애플리케이션 복제 수와 DB 연결 한도

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 애플리케이션 복제 수와 DB 연결 한도

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `90 True`부터 마지막 줄 `110 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

인스턴스별 연결 풀의 최댓값에 별도 관리 연결을 더합니다.

```bash
python3 - <<'PY'
limit,reserved = 100,10
for replicas in (4,5):
    maximum = replicas*20+reserved
    print(maximum, maximum<=limit)
PY
```

<!-- lab: expect match=exact -->
```text
90 True
110 False
```

여섯 개 복제본까지 늘려야 한다면 각각의 풀을 15 이하로 낮춰 다시 확인합니다.

[04강에서 이어서 실습하기](../lessons/04-cloud-sql.md)

<a id="local-05"></a>

## 로그에서 실패한 요청 ID만 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 로그에서 실패한 요청 ID만 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[1]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

JSON 로그를 읽고 같은 요청에 남은 여러 오류를 한 건으로 묶습니다.

```bash
python3 - <<'PY'
import json
rows = json.loads('[{"id":1,"status":500},{"id":1,"status":503},{"id":2,"status":200}]')
print(sorted({row["id"] for row in rows if row["status"]>=500}))
PY
```

<!-- lab: expect match=exact -->
```text
[1]
```

같은 요청의 재시도인지 독립 요청인지 구분하려면 요청 ID의 생성 지점을 확인합니다.

[05강에서 이어서 실습하기](../lessons/05-observability.md)

<a id="local-06"></a>

## 미연결 디스크 중 비용 확인 대상을 고르기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 미연결 디스크 중 비용 확인 대상을 고르기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[('a', 20)]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

연결 목록이 비어 있고 보존 표시가 없는 디스크를 분리합니다.

```bash
python3 - <<'PY'
disks = [("a",[],False,20),("b",["vm"],False,40),("c",[],True,90)]
print([(name,size) for name,users,keep,size in disks if not users and not keep])
PY
```

<!-- lab: expect match=exact -->
```text
[('a', 20)]
```

결과는 소유자 확인 대상입니다. 미연결 상태만으로 삭제 여부를 정하지 않습니다.

[06강에서 이어서 실습하기](../lessons/06-cost.md)

<a id="local-07"></a>

## 장애 구간의 요청 성공률 비교하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 장애 구간의 요청 성공률 비교하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `before 1.0 True`부터 마지막 줄 `after 1.0 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

정상·장애·복구 구간에서 성공 건수를 전체 요청 수로 나눕니다.

```bash
python3 - <<'PY'
for phase,ok,n in [("before",100,100),("during",60,100),("after",5,5)]:
    print(phase,ok/n,n>=50)
PY
```

<!-- lab: expect match=exact -->
```text
before 1.0 True
during 0.6 True
after 1.0 False
```

복구 구간의 비율이 100%여도 표본 50개를 요구하는 이번 실험의 종료 조건을 충족하지 못합니다.

[07강에서 이어서 실습하기](../lessons/07-incident-drills.md)
