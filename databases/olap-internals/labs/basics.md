# OLAP 내부 구조(CMU 15-721) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 블록 최솟값과 최댓값으로 읽기 생략하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 블록 최솟값과 최댓값으로 읽기 생략하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `3 15`부터 마지막 줄 `2 15`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 범위 필터를 흩어진 값과 정렬한 값에 적용합니다.

```bash
python3 - <<'PY'
values = [1,9,2,8,3,7,4,6]
for row in [values, sorted(values)]:
    blocks = [row[i:i+2] for i in range(0,len(row),2)]
    keep = [b for b in blocks if max(b)>=7 and min(b)<=8]
    print(len(keep), sum(x for b in keep for x in b if 7<=x<=8))
PY
```

<!-- lab: expect match=exact -->
```text
3 15
2 15
```

두 실행의 합계가 같아야 합니다. 블록 크기를 4로 늘리면 건너뛸 수 있는 비율이 어떻게 변하나요?

[00강에서 이어서 실습하기](../lessons/00-overview.md)
