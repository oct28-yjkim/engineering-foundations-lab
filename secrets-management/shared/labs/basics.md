# Vault·OpenBao 실습

[과정 목차](README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 임대 만료와 갱신 시각 확인하기

예시 발급 시각 0초와 최대 수명 90초를 두고 갱신 요청이 실제로 연장할 수 있는 범위를 계산합니다.

```bash
python3 - <<'PY'
expiry = 40
for now in (30,60,91):
    if now >= expiry:
        print(now, "expired")
        break
    expiry = min(now+40,90)
    print(now, expiry)
PY
```

<!-- lab: expect match=exact -->
```text
30 70
60 90
91 expired
```

실제 갱신 가능 여부와 남은 시간은 서버 응답으로 확인합니다. 이 실습에서는 비밀 값이나 계정이 필요 없습니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-secret.md)
