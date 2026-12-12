# GCP 운영 심화 · 무중단 배포와 장애 복구 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-08"></a>

## 교체 중 유지할 정상 인스턴스 계산

최소 3개가 준비된 상태에서 기존 인스턴스를 하나씩 줄입니다.

```bash
python3 - <<'PY'
for old,new in [(3,0),(3,1),(2,1),(2,2)]:
    print(old, new, "remove" if old+new-1>=3 else "wait")
PY
```

<!-- lab: expect match=exact -->
```text
3 0 wait
3 1 remove
2 1 wait
2 2 remove
```

새 인스턴스 중 준비되지 않은 것은 new에 포함하지 않습니다. 최소 수를 4로 바꿔 순서를 다시 정하세요.

[08강에서 이어서 실습하기](../lessons/08-rollout.md)
