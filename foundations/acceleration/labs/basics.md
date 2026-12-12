# 인프라 하드웨어 가속 실습

[Ubuntu 디스크 빌드와 부팅](../../numa/platform-build.md) · [과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 커널 설정에서 모듈과 내장 구분하기

설정 파일 형식의 세 줄에서 빌드 방법을 읽습니다.

```bash
python3 - <<'PY'
lines = ["CONFIG_NET=y","CONFIG_DUMMY=m","# CONFIG_TUN is not set"]
for line in lines:
    key, _, mode = line.removeprefix("# ").split()[0].partition("=")
    print(key, {"y":"built-in","m":"module","":"off"}[mode])
PY
```

<!-- lab: expect match=exact -->
```text
CONFIG_NET built-in
CONFIG_DUMMY module
CONFIG_TUN off
```

DUMMY를 y로 바꾸면 별도 모듈을 찾는 검사가 적절한지 생각해 보세요. 실제 빌드는 01강에서 진행합니다.

[01강에서 이어서 실습하기](../lessons/01-kernel.md)

<a id="local-02"></a>

## 물리 코어를 중복 선택하지 않기

소켓 번호와 코어 번호의 쌍을 키로 논리 CPU를 한 개씩 고릅니다.

```bash
python3 - <<'PY'
rows = [(0,0,0),(1,0,0),(2,0,1),(3,1,0)]
chosen = {}
for cpu,socket,core in rows:
    chosen.setdefault((socket,core),cpu)
print(list(chosen.values()))
PY
```

<!-- lab: expect match=exact -->
```text
[0, 2, 3]
```

코어 번호만 키로 쓰면 다른 소켓의 코어가 빠집니다. 실제 lscpu 표에서 같은 쌍을 찾아보세요.

[02강에서 이어서 실습하기](../lessons/02-cpu.md)
