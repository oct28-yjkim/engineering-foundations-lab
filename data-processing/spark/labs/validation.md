# Spark·Databricks 추가분의 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-06 강의 표준 재작성 후 실측 (Ubuntu 24.04, PySpark 4.3.0)

`python3 scripts/lab_run.py data-processing/spark`로 `lab_up` → 강의 [00](../lessons/00-overview-first-job.md)~[07](../lessons/07-research-capstone.md)의 bash 블록 40개 → `lab_check` → `lab_down`을 한 번에 실행해 **통과**했다(약 7분 18초). OpenJDK 21.0.13, PySpark 4.3.0(`pyspark[connect]`, pandas<3), Python 3.13.

| 강의 | 블록 | 실행한 것 |
| --- | --- | --- |
| 00 개요·첫 작업 | 4 | 설치 확인, 첫 집계, 실행 단위(작업·스테이지·태스크) REST 조회, 드라이버 힙 |
| 01 실행 모델 | 6 | 지연 실행, 좁은·넓은 변환의 스테이지 수, 파티션·태스크 수, AQE 병합 |
| 02 SQL·Catalyst | 6 | 계획 4단계, 술어 푸시다운, 열 가지치기, Python UDF와 Arrow(시간은 출력 예시) |
| 03 셔플·조인 | 6 | SortMerge·Broadcast 조인 전환, 셔플 쓰기 양, 스큐 조인 분할 |
| 04 메모리·I/O | 5 | 통합 메모리 계산 = 실측, 스필, 캐시, 파티션 정리·작은 파일, 정렬 푸시다운 |
| 05 Structured Streaming | 4 | 파일 소스, 체크포인트 재시작, 워터마크, 상태 |
| 06 운영 | 6 | Standalone(마스터 1·워커 2), Spark Connect, 이벤트 로그·History Server, REST 6066 노출 확인 |
| 07 연구 캡스톤 | 3 | 데이터 누수 검사, 격리 행, 결정적 ID 규칙 |
| 08 테이블·쓰기 | 5 | 출력 파일 수 12·3·24, 쓰는 중 `_temporary`·실패 시 빈 폴더, static 덮어쓰기가 지운 날짜 2개, 관리형·외부 `DROP`, 버킷 조인 `Exchange` 0 (2026-12-09 추가) |

기기마다 조금 바뀌는 크기 값(스필 MiB, 셔플 쓰기 KiB, 캐시 MiB)은 [lab.yaml](lab.yaml) `runner.masks`로 가리고 0은 그대로 비교한다. `test_*.py` 70개 통과.

### 이전 기록: 2026-12-06 PySpark 4.0.4

강의 표준 재작성 전, [labs/README.md](README.md)의 `spark_runner.py --lab all --explain`(배치 `PASS`, 스트리밍 재시작 3행 → 6행)과 단위 테스트·`offline_lab.py`를 PySpark 4.0.4로 통과했다. 4.0 계열은 2026-11-23에 지원이 끝나 4.3.0으로 올렸다.

아래는 2026-10-04 Windows에서 PySpark 없이 한 첫 검증 기록이다.

검증일: 2026-10-04. Windows, CPython 3.12.14. 아래는 이 저장소에서 수행한 검증이며 학습자가 앞으로 수행할 과제와 구분한다.

| 검사 | 결과 | 의미와 한계 |
| --- | --- | --- |
| CPU 실험 4개, 일반 실행 | PASS | skew/집계, version merge, watermark, 가상 budget의 모형 계약 |
| 같은 CPU 실험의 `python -O` 실행 | PASS | 핵심 검사가 최적화로 제거되는 `assert`에 의존하지 않음 |
| `test_offline_lab.py` | 40개 PASS | 모형의 정상·경계·음성 입력; 실제 Spark/Delta 검증 아님 |
| `test_runner_contract.py` | 30개 PASS | 경로·버전·환경·파일·mock streaming·실패 처리; JVM 미사용 |
| `spark_runner.py --help` | PASS | 설치 없는 CLI 사용법 확인 |
| Python 3.10 문법으로 AST 파싱 | 4개 파일 PASS | 문법 검사이며 Python 3.10 런타임 실행을 대신하지 않음 |
| PySpark 미설치 상태의 실제 실행 요청 | 예상대로 ERROR, exit 1 | run directory 생성 없이 사전 조건 실패; 엔진 성공으로 세지 않음 |
| 기존 LLM paper lab 회귀 테스트 | 50개 PASS | 기존 CPU 모형 테스트와의 회귀 확인 |
| Delta SQL | 정적 검토만 | source/target conflict guard, tombstone, EXCEPT ALL 정답 검사를 검토; 관리형 SQL 미실행 |

재현 명령은 저장소 루트 기준이다. Python 3.10 문법 호환성과 실제 Python 3.10 런타임 실행은 별도 항목이며, 이 검증의 실제 Python은 3.12.14다.

```text
python -B data-processing/spark/labs/offline_lab.py --lab all
python -B -O data-processing/spark/labs/offline_lab.py --lab all
python -B -m unittest discover -s data-processing/spark/labs -p "test_*.py" -v
python -B data-processing/spark/labs/spark_runner.py --help
python -B -m unittest discover -s ai-models/llm-paper-lab/labs -p "test_*.py" -v
```

일부 Windows 제한 sandbox에서 Python 임시 폴더의 전용 ACL 때문에 파일쓰기 테스트가 접근 거부되었다. 이를 테스트 통과로 처리하지 않고, 승인된 일반 사용자 실행 범위에서 최종 전체 70개 테스트를 실행해 통과했다. 파일쓰기 테스트는 전용 `lab-workspaces/spark-contract-tests` 아래 자신이 만든 대상만 사용한다. 시스템 권한이나 ACL을 완화하지 않았다. Python 3.10/3.11의 junction 감지와 접근 거부 경계는 mock 계약으로도 확인했다.

## 아직 검증하지 않은 것

- (해결) 실제 배치·정상 스트리밍 재시작은 위 2026-12-06 기록에서 실행했다. 강제 종료 뒤 복구, Kafka 소스, YARN·Kubernetes 배포는 아직 미실행이다.
- 실제 Delta engine, Databricks SQL·Runtime, Unity Catalog 권한, Photon, Auto Loader, cloud 비용과 복구는 미검증이다.
- Spark/Delta upstream 소스 경로·고정 ref 확인은 빌드나 upstream 테스트 성공이 아니다.
- 계정, cluster, warehouse, table, catalog 또는 기타 원격 리소스를 생성하지 않았다. 제품 설치·학습용 cloud/model API 실행·결제도 수행하지 않았다. 공식 문서·소스 확인을 위한 웹 조회는 실습 실행과 별개다.

실제 엔진 실습의 [준비·출력·범위](README.md)와 [Databricks SQL 사용 조건](../../databricks/labs/README.md)을 따른 뒤, 성공·실패·skip을 구분한 새 검증 기록을 작성한다.
