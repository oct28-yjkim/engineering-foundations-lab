# 분산 학습 인프라 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 워커 수를 바꿔 전체 배치 유지하기

샘플 128개마다 한 번 갱신하려고 합니다. 워커당 미니배치는 8개입니다.

```bash
python3 - <<'PY'
for workers in [2, 3, 4]:
    steps, remainder = divmod(128, 8*workers)
    print(workers, steps if remainder == 0 else "adjust batch")
PY
```

<!-- lab: expect match=exact -->
```text
2 8
3 adjust batch
4 4
```

워커가 3개일 때 정수 나눗셈만 쓰면 몇 개의 샘플이 빠지는지 계산하세요.

[00강에서 이어서 실습하기](../lessons/00-overview.md)

<a id="local-03"></a>

## LoRA 학습 결과에서 갱신된 가중치 구분하기

작은 행렬 두 개로 저랭크 보정값을 합성합니다. 원래 행렬이 그대로인지도 확인합니다.

```bash
python3 - <<'PY'
base = [[2, 0], [0, 2]]
a, b = [1, -1], [2, 3]
merged = [[w + b[i]*a[j] for j,w in enumerate(row)] for i,row in enumerate(base)]
print(merged)
print(base)
PY
```

<!-- lab: expect match=exact -->
```text
[[4, -2], [3, -1]]
[[2, 0], [0, 2]]
```

b의 두 원소를 0으로 설정한 뒤 병합 결과와 원본이 같아지는지 봅니다.

[03강에서 이어서 실습하기](../lessons/03-kuberay-lora.md)
