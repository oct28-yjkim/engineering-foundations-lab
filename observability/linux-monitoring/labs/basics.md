# Linux 모니터링 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 지연 기록에서 꼬리 찾기

요청 지연 20개에서 최근접 순위 방식으로 백분위수를 계산합니다.

```bash
python3 - <<'PY'
import math
ms = sorted([4]*18+[90,300])
for q in (.5,.95,.99):
    print(q, ms[math.ceil(len(ms)*q)-1])
PY
```

<!-- lab: expect match=exact -->
```text
0.5 4
0.95 90
0.99 300
```

가장 느린 값을 30으로 바꾸고 다시 정렬하세요. 중앙값과 p99가 어떻게 바뀌나요?

[00강에서 이어서 실습하기](../lessons/00-first-request.md)
