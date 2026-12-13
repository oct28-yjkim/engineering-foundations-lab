# 창고 두 곳의 도구 이름 세어 보기

- **목적** · 원래 도구 이름과 별칭을 각각 몇 개로 구분할 수 있는지 확인합니다.
- **관련 강의** · [00. 같은 이름의 재고 조회 도구](../lessons/00-virtual-tools.md)
- **구조** · 로컬 Python 프로세스 한 개에서 [창고 두 곳](../lessons/00-virtual-tools.md#2-구조)을 표로 표현합니다.
- **제약** · Bash와 Python 3만 사용합니다. 서버를 실행하지 않으며 비용은 없습니다.

<a id="local-00"></a>

<a id="00-이름으로만-구분하면-창고가-몇-곳으로-보일까요"></a>

## 00. 서로 다른 이름은 몇 개일까요?

아래 코드에서 각 쌍의 첫 값은 도구 이름, 두 번째 값은 별칭입니다. 파이썬 집합은 같은 값을 한 번만 셉니다. 두 줄의 출력이 어떻게 달라질지 예상한 뒤 Bash에서 실행하세요.

```bash
python3 - <<'PY'
tools = [("lookup_inventory", "seoul_stock"), ("lookup_inventory", "busan_stock")]
print("original", len({name for name, alias in tools}))
print("alias", len({alias for name, alias in tools}))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
original 1
alias 2
```

`original 1`은 두 창고가 같은 이름을 쓴다는 뜻입니다. `alias 2`는 서로 다른 두 별칭을 앱에 보여 줄 수 있다는 뜻입니다. [강의 실습](../lessons/00-virtual-tools.md#5-lab)에서는 두 별칭이 각각 어느 경로로 이어지는지 확인합니다.
