# Databricks 운영 런북 — 증상별 진단 순서와 관측 위치

[코스 개요](README.md) · [학습 순서](learning-path.md) · [07 운영과 장애 훈련](lessons/07-research-capstone.md) · [공통 운영 계약](../../operations/README.md) · [장애 보고서 틀](../../foundations/templates/incident-report.md)

이 문서는 강의에서 재현한 장애를 **운영 중에 만났을 때** 따라갈 순서를 모은 것입니다. 각 카드의 "재현"은 로컬 LAB에서 같은 증상을 만들어 보는 강의 링크입니다.

<a id="basic-lab"></a>

## 1. 공통 진단 순서

1. **쓰기를 멈출지 정한다.** 잘못된 데이터가 계속 들어가면 해당 작업 일정을 일시 정지합니다. 읽기만 느린 문제면 멈추지 않습니다.
2. **정답을 확인한다.** 행 수, 고유 키 수, 합계, 거절되어야 할 사용자처럼 독립적인 기대값과 비교해 "무엇이 얼마나 틀렸나"를 숫자로 적습니다.
3. **장부를 대조한다.** 커밋 기록(`DESCRIBE HISTORY`, `_delta_log`), 체크포인트, 카탈로그 권한, 작업 실행 기록 중 어디가 정답과 어긋나는지 봅니다.
4. **원인을 하나로 좁힌다.** 경쟁 가설을 적고, 각각을 배제하는 증거를 하나씩 찾습니다.
5. **복구하고 다시 2번을 한다.** RESTORE, 키 기준 정리, 권한 수정, 재처리 뒤 같은 정답 검사를 다시 실행합니다.
6. **재발 방지를 남긴다.** 검사 태스크, 권한 분리, 런북 갱신. [사후 분석 틀](lessons/07-research-capstone.md#lab-7-4-사후-분석-작성)으로 기록합니다.

## 2. 증상 카드

| 증상 | 경쟁 가설 | 먼저 볼 것 | 복구 | 재현 |
| --- | --- | --- | --- | --- |
| 행 수가 늘었다 | 체크포인트 교체 / 멱등 없는 재시도 / 원천 중복 | `count(*)` vs `count(DISTINCT 키)`, 히스토리의 `txn` 앱 ID·버전 | 중복 직전 버전 RESTORE 또는 키 기준 DELETE | [LAB 7-1](lessons/07-research-capstone.md#lab-7-1-장애-훈련-체크포인트-삭제로-생긴-중복), [LAB 6-1](lessons/06-delivery-recovery.md#lab-6-1-쓰기-후-실패--재시도가-중복을-만든다) |
| 백필했는데 안 들어왔다 | 같은 앱 ID의 작은 txnVersion / 필터 오류 | 마지막 `txn app=… v=…` | 백필 전용 앱 ID, `replaceWhere` | [LAB 6-2](lessons/06-delivery-recovery.md#lab-6-2-멱등-쓰기와-백필-함정) |
| 특정 사용자만 403 | 사슬 한 칸 누락 / 그룹 미가입 / 소유자 변경 | 카탈로그 → 스키마 → 테이블 순 `SHOW GRANTS` | 빠진 권한 하나만 추가 | [LAB 7-2](lessons/07-research-capstone.md#lab-7-2-장애-훈련-어제-받은-테이블이-403이에요) |
| 옛 버전·복제본이 안 읽힌다 | VACUUM / 보존 기간 단축 / 원본 삭제 | 히스토리의 VACUUM, `SHOW TBLPROPERTIES` | 깊은 복제·백업에서 복원, 보존 기간 재설정 | [LAB 6-5](lessons/06-delivery-recovery.md#lab-6-5-vacuum이-시간-여행과-복제를-함께-깬다) |
| 쓰기 작업이 간헐적으로 실패 | 동시 쓰기 충돌 / 스키마 불일치 | 오류 이름(`DELTA_CONCURRENT_*`, `DELTA_METADATA_MISMATCH`), 겹친 시각 커밋 | 재시도(멱등 보장 시), 쓰기 범위 분리 | [LAB 2-4](lessons/02-delta-transactions.md#lab-2-4-두-쓰기가-부딪히면), [LAB 2-6](lessons/02-delta-transactions.md#lab-2-6-스키마-강제와-진화-변경-데이터-피드) |
| 쿼리가 느려졌다 | 작은 파일 / 클러스터링 키와 조건 불일치 / 대기열 / 캐시 | `DESCRIBE DETAIL`의 `numFiles`, 쿼리 프로필 files read·대기 시간 | OPTIMIZE, 클러스터링 키 조정, 웨어하우스 크기·최대 클러스터 수 | [LAB 5-1](lessons/05-performance-cost.md#lab-5-1-작은-파일-문제-만들기), [LAB 5-3](lessons/05-performance-cost.md#lab-5-3-리퀴드-클러스터링으로-8개--1개) |
| 비용이 늘었다 | 사용량 증가 / 유휴 / 재시도 / 크기 변경 | `system.billing.usage` 시간대별, 웨어하우스 자동 중지 설정 | 자동 중지 단축, 재시도 원인 제거 | [LAB 5-4](lessons/05-performance-cost.md#lab-5-4-업무-단위당-비용-계산) |
| 파이프라인은 성공인데 골드가 오래됨 | 원천 도착 지연 / 품질 규칙에 걸려 격리 / 잘못된 이벤트 시간 | 파이프라인 이벤트 로그, 격리 테이블 행 수 | 원천 확인, 규칙 수정 후 해당 범위 재처리 | [LAB 4-5](lessons/04-ingestion-streaming.md#lab-4-5-선언형-파이프라인-브론즈--실버격리--골드) |

## 3. 실제 Databricks에서 보는 위치

| 보고 싶은 것 | 화면 | SQL·API |
| --- | --- | --- |
| 쿼리별 시간 분해(대기·컴파일·실행), 읽은 파일·바이트 | 쿼리 기록 → 쿼리 프로필 | `system.query.history` |
| 테이블 변경 이력 | 카탈로그 탐색기 → 기록 | `DESCRIBE HISTORY t` |
| 권한 | 카탈로그 탐색기 → 권한 | `SHOW GRANTS ON TABLE t` |
| 누가 무엇을 했나 | — | `system.access.audit` |
| 작업 실행·재시도·종료 상태 | 작업 실행 화면(타임라인, Repair run) | `system.lakeflow.job_run_timeline`, `databricks jobs get-run` |
| 비용 | 계정 콘솔 사용량 | `system.billing.usage` × `system.billing.list_prices` |

시스템 테이블은 계정 관리자가 접근을 열어 줘야 보이고, 몇 분~몇 시간 늦게 반영됩니다. 장애 대응 중 실시간 판단은 히스토리·작업 실행 화면으로 하고, 시스템 테이블은 사후 분석과 추세에 씁니다. [시스템 테이블 문서](https://docs.databricks.com/aws/en/admin/system-tables/)

## 4. 정기 점검

| 주기 | 점검 | 명령 |
| --- | --- | --- |
| 매 적재 | 고유 키 수 = 행 수, 합계가 원천과 일치 | 적재 작업의 마지막 검증 태스크 |
| 매일 | 실패·재시도한 작업, 오래된 골드 테이블 | `system.lakeflow.job_run_timeline` |
| 매주 | 파일 수가 급증한 테이블, 자동 중지가 긴 웨어하우스 | `DESCRIBE DETAIL`, 웨어하우스 설정 |
| 매달 | 권한 변경 검토, 보존 기간·VACUUM 설정, 복구 훈련 1회 | `system.access.audit`, LAB 6-5 같은 훈련 |

## 5. 하지 않는 것

- 운영 테이블에서 `retentionDurationCheck`를 끄고 VACUUM 하지 않습니다(LAB 6-5는 실습 전용).
- 체크포인트 폴더를 "용량 정리"로 지우거나 다른 스트림에 복사하지 않습니다.
- 원인을 확정하기 전에 RESTORE부터 하지 않습니다. RESTORE는 그 사이의 정상 쓰기도 되돌립니다.
