# 추가 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<a id="client-ack"></a>

## 2026-12-27 · [01강 커밋 응답과 재시도](../lessons/01-storage-wal.md#lab-client-ack)

WSL2의 전용 Docker Compose 프로젝트에서 PostgreSQL 18.7을 사용했습니다. `fsync`와 `synchronous_commit`은 모두 `on`이었습니다. 호스트 포트를 열지 않고 `python3 -B scripts/lab_run.py databases/postgresql 01 --no-down`으로 실행했습니다. 9개 블록이 모두 통과했고 출력 불일치와 건너뛴 블록은 없었습니다. 추가 대조 후 이 프로젝트의 컨테이너와 볼륨을 정리했습니다.

| 조건 | 클라이언트에서 본 내용 | 새 연결에서 대조한 결과 |
| --- | --- | --- |
| A는 커밋 전 세션 종료, B는 커밋 결과 출력만 숨김 | 양쪽 모두 `BEGIN`, `INSERT 0 1` | 최초 조회는 B만, 재시도에서 생성된 행은 A만 보임 |
| 재시도할 때만 B의 수량을 2로 변경 | `created` 결과는 여전히 A만 반환 | A와 B가 한 건씩 있고 두 수량 모두 1 |

별도 세션에서 고유 제약을 `DEFERRABLE INITIALLY DEFERRED`로 지정한 임시 테이블도 확인했습니다. B를 저장한 뒤 새 트랜잭션에서 같은 B를 넣으면 `INSERT 0 1`이 나왔지만 `COMMIT`은 SQLSTATE `23505`로 실패했습니다. 같은 세션에서 다시 센 행은 원래 한 건이었습니다.

LAB 1-5에서는 컨테이너를 강제 종료했습니다. LAB 1-6의 B는 psql이 받은 응답의 출력을 숨겼습니다. 실제 정전이나 네트워크 패킷 손실은 이번 검증에 포함되지 않습니다.

## 2026-12-27 · [01강 WAL과 강제 종료 복구](../lessons/01-storage-wal.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py databases/postgresql 01`를 실행했습니다. 기본 실행 대상 8개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639592)

**LAB 1-4·1-5**　실험 전후의 차이를 검사해 초기 통계와 무관하게 체크포인트를 확인합니다. 강제 종료 후에는 새로 시작한 컨테이너의 로그만 대조합니다.

2026-12-15 · WSL2 · `run.py pg`

- [08. 주문 3번은 사라졌는데 다음 번호는 왜 4번일까?](../lessons/08-objects-and-ownership.md)
- [09. 주문을 저장했는데 읽기 서버에는 왜 보이지 않을까?](../lessons/09-routing-and-replay.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
