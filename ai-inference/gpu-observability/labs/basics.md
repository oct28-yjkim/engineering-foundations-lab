# GPU 관측 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 실험 조건의 차이 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 실험 조건의 차이 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['batch', 'driver']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 실행 원장에서 바뀐 변수를 골라냅니다.

```bash
python3 - <<'PY'
base = dict(gpu="A", driver="v1", batch=8, seed=7)
test = dict(base, batch=16, driver="v2")
print(sorted(k for k in base if base[k] != test[k]))
PY
```

<!-- lab: expect match=exact -->
```text
['batch', 'driver']
```

드라이버를 v1으로 되돌리면 배치만 달라집니다. 한 번에 바꾸는 조건을 하나로 좁히세요.

[00강에서 이어서 실습하기](00-prepare.md)

<a id="local-01"></a>

## 종료 후에도 남는 메모리 계산

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 종료 후에도 남는 메모리 계산

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `peak 2000 remaining 0`부터 마지막 줄 `peak 2000 remaining 400`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

순서대로 유휴, 할당 직후, 작업 중, 종료 후에 읽은 MiB 표본을 사용합니다.

```bash
python3 - <<'PY'
for values in ([300,800,2300,300], [300,800,2300,700]):
    print("peak", max(values)-values[0], "remaining", values[-1]-values[0])
PY
```

<!-- lab: expect match=exact -->
```text
peak 2000 remaining 0
peak 2000 remaining 400
```

두 번째 결과는 추가 관측이 필요합니다. 같은 프로세스가 살아 있는지와 다른 작업이 시작됐는지 구분합니다.

[01강에서 이어서 실습하기](01-baseline.md)

<a id="local-02"></a>

## 복사와 연산의 중첩 시간 구하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복사와 연산의 중첩 시간 구하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `overlap_ms 0 finish_ms 30`부터 마지막 줄 `overlap_ms 6 finish_ms 24`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

작업 시작·종료 시각으로 두 구간이 겹친 시간을 계산합니다.

```bash
python3 - <<'PY'
copy = (0, 12)
for compute in [(12,30), (6,24)]:
    overlap = max(0, min(copy[1], compute[1])-max(copy[0], compute[0]))
    print("overlap_ms", overlap, "finish_ms", compute[1])
PY
```

<!-- lab: expect match=exact -->
```text
overlap_ms 0 finish_ms 30
overlap_ms 6 finish_ms 24
```

연산 시작을 20ms로 미루면 중첩은 0이고 빈 구간이 생깁니다.

[02강에서 이어서 실습하기](02-cuda-load.md)

<a id="local-03"></a>

## 길이에 따른 패딩 비용 재기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 길이에 따른 패딩 비용 재기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `248 padding 104`부터 마지막 줄 `152 padding 8`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

문장 4개를 두 개씩 묶고 각 묶음에서 가장 긴 길이로 맞춥니다.

```bash
python3 - <<'PY'
lengths = [8, 64, 12, 60]
for order in [lengths, sorted(lengths)]:
    slots = sum(2*max(order[i:i+2]) for i in (0,2))
    print(slots, "padding", slots-sum(order))
PY
```

<!-- lab: expect match=exact -->
```text
248 padding 104
152 padding 8
```

같은 문장이라도 배치 순서에 따라 필요한 슬롯이 바뀝니다. 처리량과 함께 패딩 비율을 기록하세요.

[03강에서 이어서 실습하기](03-embedding.md)

<a id="local-04"></a>

## 실패한 요청을 분리해 처리량 구하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 실패한 요청을 분리해 처리량 구하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `requests/s 0.6 tokens/s 24.0 errors 1`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

관측 구간 5초 동안 HTTP 상태와 생성 토큰 수를 모았습니다.

```bash
python3 - <<'PY'
rows = [(200,40), (503,0), (200,60), (200,20)]
ok = [n for status,n in rows if status == 200]
print("requests/s", len(ok)/5, "tokens/s", sum(ok)/5, "errors", len(rows)-len(ok))
PY
```

<!-- lab: expect match=exact -->
```text
requests/s 0.6 tokens/s 24.0 errors 1
```

마지막 요청을 503으로 바꾸면 성공 요청 수와 유효 토큰 수가 함께 줄어듭니다.

[04강에서 이어서 실습하기](04-serving.md)

<a id="local-05"></a>

## 관측 중단과 실제 0을 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 관측 중단과 실제 0을 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `missing [30]`부터 마지막 줄 `mean 40.0`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

15초 간격으로 수집한 GPU 사용률에서 빠진 시각을 찾습니다.

```bash
python3 - <<'PY'
samples = {0:0, 15:80, 45:40}
print("missing", [t for t in range(0,46,15) if t not in samples])
print("mean", sum(samples.values())/len(samples))
PY
```

<!-- lab: expect match=exact -->
```text
missing [30]
mean 40.0
```

30초 표본에 0을 명시하면 평균은 30으로 내려갑니다. 수집 실패를 임의의 0으로 채우면 생기는 편향입니다.

[05강에서 이어서 실습하기](05-metrics.md)

<a id="local-06"></a>

## 공유 GPU의 물리 메모리 중복 합산 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 공유 GPU의 물리 메모리 중복 합산 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `72 48`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 작업이 같은 GPU의 전체 용량을 각각 보고했습니다. 물리 장치 식별자로 한 번씩만 합산합니다.

```bash
python3 - <<'PY'
rows = [("gpu-a",24), ("gpu-a",24), ("gpu-b",24)]
print(sum(size for _,size in rows), sum(dict(rows).values()))
PY
```

<!-- lab: expect match=exact -->
```text
72 48
```

이 계산은 물리 GPU별 용량을 구할 때만 씁니다. 분할 인스턴스 용량을 볼 때는 인스턴스 식별자와 부모 GPU를 구분하세요.

[06강에서 이어서 실습하기](06-sharing.md)

<a id="local-07"></a>

## 프로파일러의 반복 호출 합산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 프로파일러의 반복 호출 합산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `('copy', 8) ('gemm', 10)`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

한 번의 호출 시간과 누적 시간으로 정렬했을 때 최적화 우선순위를 비교합니다.

```bash
python3 - <<'PY'
from collections import Counter
trace = [("copy",8),("gemm",5),("gemm",5)]
total = Counter()
for op, us in trace:
    total[op] += us
print(max(trace, key=lambda x:x[1]), total.most_common(1)[0])
PY
```

<!-- lab: expect match=exact -->
```text
('copy', 8) ('gemm', 10)
```

구간이 겹치면 누적 시간이 벽시계 시간보다 길어질 수 있습니다. 타임라인에서 두 호출의 중첩을 확인하세요.

[07강에서 이어서 실습하기](07-profiling.md)

<a id="local-08"></a>

## 복구 조건을 연속 표본에 적용하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복구 조건을 연속 표본에 적용하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `recovered 5`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

오류가 없고 지연이 110ms 이내인 표본이 연속 두 번 나올 때만 복구로 판단합니다.

```bash
python3 - <<'PY'
rows = [(310,2),(105,0),(150,0),(103,0),(100,0)]
streak = 0
for minute,(ms,errors) in enumerate(rows, 1):
    streak = streak+1 if ms <= 110 and not errors else 0
    if streak == 2:
        print("recovered", minute)
        break
PY
```

<!-- lab: expect match=exact -->
```text
recovered 5
```

3분 시점의 지연을 100ms로 바꾸면 복구 판정이 앞당겨집니다. 처리량도 평소 수준인지 따로 봅니다.

[08강에서 이어서 실습하기](08-recovery.md)
