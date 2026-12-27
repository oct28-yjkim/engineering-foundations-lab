# Kubernetes 운영 심화 준비 예제

[과정 안내](../README.md) · [실습 결과 확인](validation.md)

Bash와 Python 3.9 이상에서 아래 예제를 하나씩 실행하세요. 각 예제는 저장소 파일 없이도 실행됩니다.

<a id="local-01"></a>

## 노드별 요청량 빼기

두 노드가 각각 2,000m를 제공합니다. 이미 예약한 양이 다르면 800m를 놓을 수 있는 노드가 달라집니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 노드별 요청량 빼기

1. **Skydive에 요청** “두 노드가 각각 2,000m를 제공합니다. 이미 예약한 양이 다르면 800m를 놓을 수 있는 노드가 달라집니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 총 여유보다 파드 하나가 들어갈 자리가 있는지 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for used in (1400, 1200):
    print(2000 - used, 2000 - used >= 800)
PY
```

<!-- lab: expect match=exact -->
```text
600 False
800 True
```

총 여유보다 파드 하나가 들어갈 자리가 있는지 보세요.

[01강 · 배치 후보](../lessons/01-placement.md)

<a id="local-02"></a>

## 여러 복제본의 CPU 이용률

요청량이 다른 두 파드가 CPU를 각각 200m 씁니다. 요청 합계에 대한 사용량 비율을 구하세요.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 여러 복제본의 CPU 이용률

1. **Skydive에 요청** “요청량이 다른 두 파드가 CPU를 각각 200m 씁니다. 요청 합계에 대한 사용량 비율을 구하세요. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 개별 비율의 단순 평균과 왜 다른지 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
requests = [250, 750]
usage = [200, 200]
print(sum(usage) * 100 // sum(requests))
PY
```

<!-- lab: expect match=exact -->
```text
40
```

개별 비율의 단순 평균과 왜 다른지 설명해 보세요.

[02강 · 추가 배치 가능 수](../lessons/02-scaling.md)

<a id="local-03"></a>

## 교체할 수 있는 파드 수

최소 3개를 준비 상태로 유지합니다. 준비 수가 5에서 3으로 줄면 여유도 줄어듭니다.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 교체할 수 있는 파드 수

1. **Skydive에 요청** “최소 3개를 준비 상태로 유지합니다. 준비 수가 5에서 3으로 줄면 여유도 줄어듭니다. 답을 보여 주기 전에 내가 예상한 결과부터 물어봐 줘.”
2. **직접 실습** 아래 블록을 실행하고 한 가지 입력만 바꿔 다시 확인합니다.
3. **결과 확인** 이 값은 단순 차이입니다. 다음에는 대체할 자리까지 셉니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
python3 - <<'PY'
for ready in (5, 4, 3):
    print(ready, max(0, ready - 3))
PY
```

<!-- lab: expect match=exact -->
```text
5 2
4 1
3 0
```

이 값은 단순 차이입니다. 다음에는 대체할 자리까지 셉니다.

[03강 · 대체 파드 준비](../lessons/03-drain.md)
