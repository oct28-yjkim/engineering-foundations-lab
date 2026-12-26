# Databricks LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 실습 환경](README.md) · [코스 개요](../README.md)

## 실행 환경

| 항목 | 값 |
| --- | --- |
| 확인일 | 2026-12-06 |
| OS | Ubuntu 24.04.5 LTS(클라우드 컨테이너, 커널 6.x) |
| Java | OpenJDK 21 |
| Docker | 29.9.3 |
| Python 패키지 | pyspark 4.1.1, delta-spark 4.2.0(venv) |
| Maven jar | io.delta:delta-spark_2.13:4.2.0, io.unitycatalog:unitycatalog-spark_2.13:0.4.1 |
| Unity Catalog | unitycatalog/unitycatalog:v0.4.0(Docker Hub), `server.authorization=enable` |
| 실행 방법 | `python3 scripts/lab_run.py data-processing/databricks` (lab_up → 강의 00~07 → lab_check → lab_down) |

## 결과

| 강의 | 실행 블록 | 통과 | 건너뜀(유료·skip) | 비고 |
| --- | --- | --- | --- | --- |
| 00 | 6 | 6 | 1 | `lab_up` 블록은 러너가 이미 띄워 skip |
| 01 | 7 | 7 | 1 | Databricks 실행 지문 비교(paid) |
| 02 | 11 | 11 | 0 | 쓰기 충돌 `DELTA_CONCURRENT_APPEND.WITHOUT_HINT` 실측 |
| 03 | 6 | 6 | 0 | UC 권한 검사·자격 증명 발급·경로 우회 실측 |
| 04 | 8 | 8 | 1 | Auto Loader + Lakeflow(paid) |
| 05 | 6 | 6 | 1 | `system.billing`(paid). 리퀴드 클러스터링 경계는 regex 비교 |
| 06 | 7 | 7 | 1 | 번들 배포(paid) |
| 07 | 7 | 7 | 0 | LAB 7-3은 github.com에서 Delta v4.2.0 sparse clone(약 8MB) |
| 합계 | 58 | 58 | 5 | 전체 5분 34초(Maven·pip 캐시가 있을 때) |

단위 테스트: `python3 -B -m unittest discover -s labs -p 'test_*.py'` 6개 통과.

## 실측으로 확인한 사실(강의에 반영)

- Delta는 `count(*)`를 커밋 기록의 행 수 통계로 답해 파일을 열지 않습니다. 데이터 파일을 지운 뒤에도 `count(*)`는 성공하고 `sum(열)`은 `FAILED_READ_FILE.FILE_NOT_EXIST`로 실패합니다(05강 LAB 5-1, 06강 LAB 6-5).
- `txnAppId`·`txnVersion` 멱등 쓰기는 기록된 버전 **이하**를 모두 건너뜁니다. 더 작은 날짜로 백필하면 오류 없이 무시됩니다(06강 LAB 6-2, 소스 `DeltaCommand.scala:364`).
- 체크포인트를 지우고 다시 시작하면 같은 배치 번호(`v=0`)가 다른 앱 ID로 한 번 더 커밋됩니다(07강 LAB 7-1, 소스 `DeltaSink.scala:91·143`).
- OSS Delta의 얕은 복제는 원본 파일 경로를 참조하므로, 원본을 보존 기간 0으로 VACUUM 하면 복제본도 읽기에 실패합니다(06강 LAB 6-5). Databricks UC 관리형 테이블은 복제본이 참조하는 파일을 고려한다고 문서화되어 있어 동작이 다릅니다.
- OSS Delta 4.2.0에서는 `TRUNCATE TABLE`이 지원되지 않습니다(`DELETE FROM`으로 대체).
- 리퀴드 클러스터링 OPTIMIZE의 파일 경계·크기와 작은 파일 OPTIMIZE 결과 크기는 실행마다 몇 바이트~몇 % 다릅니다.

## 실행하지 않은 것

| 범위 | 이유 | 대신 확인한 것 |
| --- | --- | --- |
| 각 강의의 `paid tier=cloud` 블록(5개) | Databricks 작업 공간 없음 | 공식 문서의 명령·SQL 형식 |
| Photon, UC 관리형 테이블, 행 필터·열 마스크 | Databricks 전용 | 공식 문서 |
| `databricks bundle validate/deploy` | CLI 로그인 필요 | YAML 구조 검토 스크립트(LAB 6-6) |
| GitHub Actions 러너 | `ci: none`(Docker 이미지·Maven jar 다운로드와 Spark 서버 기동 시간) | 이 로컬 실행 기록 |

## 다시 검증할 때

버전을 바꾸면 [lab.yaml](lab.yaml)의 `versions`와 `status.verified_at`을 함께 고치고, `--fill`로 예상 출력을 갱신한 뒤 차이를 강의 본문 설명과 대조합니다.

```bash
python3 scripts/lab_run.py data-processing/databricks --fill
git diff --stat data-processing/databricks/lessons
```
