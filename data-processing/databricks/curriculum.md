# Databricks 모듈별 심화 과제 — 강의 위에 한 걸음 더

[코스 개요](README.md) · [학습 순서](learning-path.md) · [실습 환경](labs/README.md) · [평가](assessment.md)

강의 00~07을 마친 뒤 더 깊이 보고 싶은 영역을 골라 확장합니다. 14개 모듈(D01~D14)은 강의 하나에 두 개씩 붙어 있고, 각 모듈은 **강의 LAB을 출발점으로, 바꿀 변수 하나와 확인할 증거 하나**를 정해 둡니다. 순서대로 다 할 필요는 없습니다. 모듈 하나에 4~8시간을 잡습니다.

| 모듈 | 강의 | 주제 | 출발 LAB | 심화 과제 | 확인할 증거 |
| --- | --- | --- | --- | --- | --- |
| D01 | [01](lessons/01-lakehouse-runtime.md#d01) | 컨트롤·컴퓨트·스토리지 책임 | [LAB 0-1](lessons/00-overview-first-table.md#lab-0-1-세-층-띄우기) | `lab_down` 없이 UC 컨테이너만 멈추고 `spark_catalog`·`main` 쿼리를 각각 실행 | 어느 카탈로그가 실패하고 오류가 어디서 나는지 |
| D02 | [01](lessons/01-lakehouse-runtime.md#d02) | 런타임 차이 | [LAB 1-4](lessons/01-lakehouse-runtime.md#lab-1-4-같은-입력-다른-결과) | `spark.sql.ansi.enabled=false`로 같은 CAST·나눗셈·오버플로 5개 비교 | 결과가 바뀐 문장 목록과 이유 |
| D03 | [02](lessons/02-delta-transactions.md#d03) | 커밋·스냅샷·OCC | [LAB 2-4](lessons/02-delta-transactions.md#lab-2-4-두-쓰기가-부딪히면) | 파티션이 다른 두 MERGE, 같은 파티션 두 MERGE의 충돌 여부 비교 | `DELTA_CONCURRENT_*` 발생 조건 표 |
| D04 | [02](lessons/02-delta-transactions.md#d04) | MERGE·CDF·스키마 | [LAB 2-5](lessons/02-delta-transactions.md#lab-2-5-merge-계약-중복옛-버전삭제-표시) | delta-contract.sql에 같은 버전·다른 금액 행을 추가해 충돌 검사가 멈추는지 | 실패한 assert 이름, 테이블 미변경 |
| D05 | [03](lessons/03-unity-catalog.md#d05) | 권한 모델 | [LAB 3-3](lessons/03-unity-catalog.md#lab-3-3-권한을-한-층씩-주기) | 사용자 3명 × 테이블 2개 허용·거절 표를 만들고 `ucapi --as`로 전부 실행 | 기대 표와 실제 결과의 일치 |
| D06 | [03](lessons/03-unity-catalog.md#d06) | 자격 증명·경로 우회 | [LAB 3-5](lessons/03-unity-catalog.md#lab-3-5-uc를-거치지-않는-길) | 권한 회수 뒤에도 남는 접근 경로를 모두 나열 | 경로별 막는 방법(외부 위치·IAM) |
| D07 | [04](lessons/04-ingestion-streaming.md#d07) | 체크포인트 | [LAB 4-2](lessons/04-ingestion-streaming.md#lab-4-2-다시-실행해도-늘지-않는다) | 처리 도중 `kill`로 스트림을 끊고 다시 시작 | 커밋된 배치와 offsets·commits 파일 대응 |
| D08 | [04](lessons/04-ingestion-streaming.md#d08) | 선언형 파이프라인 | [LAB 4-5](lessons/04-ingestion-streaming.md#lab-4-5-선언형-파이프라인-브론즈--실버격리--골드) | 늦게 온 이벤트·잘못된 JSON을 섞어 격리·집계 결과 검산 | 격리 행 수와 골드 합계 |
| D09 | [05](lessons/05-performance-cost.md#d09) | 데이터 건너뛰기 | [LAB 5-3](lessons/05-performance-cost.md#lab-5-3-리퀴드-클러스터링으로-8개--1개) | 클러스터링 키가 아닌 열 조건, 함수로 감싼 조건의 `files_read` 비교 | 조건별 읽은 파일 수 표 |
| D10 | [05](lessons/05-performance-cost.md#d10) | 비용 | [LAB 5-4](lessons/05-performance-cost.md#lab-5-4-업무-단위당-비용-계산) | 자동 중지 1·5·10분, 재시도율 0·5·20%로 리포트당 비용 계산 | 가장 싼 설정과 그 조건 |
| D11 | [06](lessons/06-delivery-recovery.md#d11) | 작업·번들 | [LAB 6-6](lessons/06-delivery-recovery.md#lab-6-6-번들-yaml-배포-전-검토) | 검토 스크립트에 "prod인데 run_as 없음", "일정 UNPAUSED" 경고 추가 | 잘못된 YAML 3개에서 경고 출력 |
| D12 | [06](lessons/06-delivery-recovery.md#d12) | 복구 | [LAB 6-5](lessons/06-delivery-recovery.md#lab-6-5-vacuum이-시간-여행과-복제를-함께-깬다) | 같은 시나리오를 `DEEP CLONE`으로 반복 | VACUUM 뒤에도 사본이 읽히는지 |
| D13 | [07](lessons/07-research-capstone.md#d13) | 소스·논문 | [LAB 7-3](lessons/07-research-capstone.md#lab-7-3-소스에서-판정-줄-찾기) | [소스 지도](source-reading.md)의 `ConflictChecker`에서 LAB 2-4 오류가 던져지는 줄 찾기 | 고정 커밋 링크와 호출 경로 |
| D14 | [07](lessons/07-research-capstone.md#d14) | 미니 캡스톤 | [LAB 7-1](lessons/07-research-capstone.md#lab-7-1-장애-훈련-체크포인트-삭제로-생긴-중복) | [평가](assessment.md#미니-캡스톤)의 주문 흐름 하나를 처음부터 끝까지 | 정상 실행·장애 2개·복구 보고서 |

## 실험 기록 형식

모든 과제는 같은 틀로 남깁니다. **가설 → 버전(실행 지문) → 입력 → 바꾸는 변수 1개 → 기대 결과 → 실제 결과 → 반례 → 다음 질문.** 행 수 하나로 판정하지 말고 키별 값, 고유 키 수, 합계, 거절되어야 할 사용자를 함께 비교합니다. 자세한 원칙은 [공통 실험 방법](../../foundations/experiment-method.md)을 따릅니다.

## 다른 코스와 이어 보기

- [Apache Spark](../spark/README.md): D02·D09의 계획·셔플·AQE를 엔진 쪽에서.
- [Apache Kafka](../../streaming/kafka/README.md): D07의 체크포인트를 Kafka 오프셋 커밋과 비교.
- [PostgreSQL](../../databases/postgresql/README.md): D03의 OCC를 MVCC·행 잠금과 비교.
- 더 큰 통합 설계는 [거버넌스 Lakehouse 캡스톤](../../capstones/governed-lakehouse.md), CDC·서빙 중심은 [공통 데이터 캡스톤](../../capstones/data-pipeline-pg-kafka-ch.md).
