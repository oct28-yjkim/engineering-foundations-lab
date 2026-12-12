# NATS 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 단일 토큰 구독 패턴으로 메시지 고르기

점으로 나눈 제목에서 한 칸만 대체하는 별표를 구현합니다.

```bash
python3 - <<'PY'
def matches(pattern, subject):
    p, s = pattern.split("."), subject.split(".")
    return len(p)==len(s) and all(a=="*" or a==b for a,b in zip(p,s))
for topic in ["lab.a.temp","lab.a.b.temp","lab.a.load"]:
    print(topic, matches("lab.*.temp",topic))
PY
```

<!-- lab: expect match=exact -->
```text
lab.a.temp True
lab.a.b.temp False
lab.a.load False
```

패턴에 별표를 한 칸 더 넣고 두 번째 메시지가 선택되는지 봅니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-message.md)
