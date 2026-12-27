# 추가 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [03강 메모리 제한과 외부 집계](../lessons/03-query-execution.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py databases/clickhouse 03`를 실행했습니다. 기본 실행 대상 8개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639266)

**LAB 3-5**　같은 600 MB 한도에서 디스크 사용을 끄면 241 오류가 발생했습니다. 외부 집계를 켜면 결과가 일치했고 디스크에 쓴 조각은 35개였습니다.

2026-12-15 · WSL2 · `run.py ch`

- [08. 접수 서버는 균등한데 왜 한 샤드만 바쁠까?](../lessons/08-cluster-operations.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
