# CS25 트랜스포머 연구 강연 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 시퀀스 길이와 점수 행렬 비교

헤드 8개에서 모든 위치 쌍의 점수를 2바이트씩 저장한다고 가정합니다.

```bash
python3 - <<'PY'
for length in (512,1024,2048):
    print(length, 8*length**2*2//2**20, "MiB")
PY
```

<!-- lab: expect match=exact -->
```text
512 4 MiB
1024 16 MiB
2048 64 MiB
```

길이만 두 배로 늘릴 때 네 배가 됩니다. 행렬 전체를 저장하지 않는 구현의 메모리 사용량은 따로 측정합니다.

[01강에서 이어서 실습하기](../lessons/01-overview-of-transformers.md)
