# Kubeflow 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 같은 학습 결과에 품질 기준만 다시 적용하기

학습 캐시 키에는 데이터 버전과 시드를 넣습니다. 평가 단계는 매번 새 기준을 읽습니다.

```bash
python3 - <<'PY'
cache = {}
for version, seed, threshold in [("v1",42,.95),("v1",42,1.1),("v2",42,.95)]:
    key = (version, seed)
    hit = key in cache
    score = cache.setdefault(key, .97)
    print(version, hit, score >= threshold)
PY
```

<!-- lab: expect match=exact -->
```text
v1 False True
v1 True False
v2 False True
```

두 번째 실행은 캐시가 있어도 실패합니다. LAB 04의 실제 실행 화면에서 이 두 상태를 구분합니다.

[강의에서 이어서 실습하기](README.md)
