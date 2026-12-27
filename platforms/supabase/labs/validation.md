# 추가 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [05강 Realtime 구독과 행 접근 정책](../lessons/05-realtime.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py platforms/supabase 05`를 실행했습니다. 기본 실행 대상 9개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639533)

**LAB 5-1**　두 구독과 복제 슬롯이 준비된 뒤에 한 번만 썼습니다. INSERT는 HTTP 201이었고 Alice는 1건, 연결된 Bob은 0건을 받았습니다.

2026-12-15 · WSL2 · `run.py su`

- [09. 같은 API로 산 주문이 다른 주소에서 늦게 보이는 이유](../lessons/09-routing-and-visibility.md)

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)
