# Hadoop LAB 검증 기록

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
| 확인일 | 2026-12-09 |
| OS | Ubuntu 24.04(클라우드 컨테이너, 커널 6.x) |
| Docker | 29.9, Compose v2 |
| Hadoop | `apache/hadoop:3.5.0`(다이제스트 고정, OpenJDK 17) |
| Spark(06 강의) | `apache/spark:4.3.0-java17`(다이제스트 고정, 내장 Hadoop 클라이언트 3.5.0) |
| 실행 방법 | `python3 scripts/lab_run.py data-processing/hadoop` (lab_up → 강의 00~07 → lab_check → lab_down) |

## 결과

처음부터(`lab_down` 뒤) 전체 실행, 약 15분(이미지가 캐시에 있을 때).

| 강의 | 실행 블록 | 통과 | 건너뜀 | 비고 |
| --- | --- | --- | --- | --- |
| 00 | 5 | 5 | 0 | 랙 토폴로지는 worker 이름 접두사만 비교 |
| 01 | 6 | 6 | 0 | 블록 7개, `.meta` 8,199바이트, 파일 체크섬 블록 크기 의존 |
| 02 | 7 | 7 | 0 | 노드 정지 후 죽은 노드 판정 45~90초 범위 검사(계산값 60초) |
| 03 | 6 | 6 | 0 | 새 클러스터에는 닫힌 edits 구간이 없어 LAB 3-1 예상 출력에서 뺌(전체 실행 후 수정, 단독 재검증) |
| 04 | 6 | 6 | 0 | default 큐 최대 동시 컨테이너는 정규식 비교 |
| 05 | 6 | 6 | 0 | 셔플 16,193,305B → 2,763B(컴바이너), 실패 시도 1 |
| 06 | 5 | 5 | 0 | 드라이버·실행기 호스트와 지역성 수는 실행마다 달라 정규식·접두사 비교 |
| 07 | 9 | 9 | 1 | `lab_down` 블록은 러너가 대신 실행해 skip |
| 합계 | 50 | 50 | 1 | |

단위 테스트: `python3 -B -m unittest discover -s labs -p 'test_*.py'` 7개 통과(말뭉치 결정성, Streaming 매퍼·리듀서·컴바이너, 랙 스크립트).

실행마다 바뀌는 값은 [lab.yaml](lab.yaml) `runner.masks`로 가립니다: 애플리케이션·작업·컨테이너·시도·블록 ID, 블록 풀·클러스터 ID, 컨테이너 IP, `/rack1` 쪽 복제본 노드(worker1·2 중 임의), 노드별 블록 수, `/` 전체 블록 수.

## 실측으로 확인한 사실(강의에 반영)

- 랙에 노드가 하나뿐인 `/rack2`(worker3)의 복제본이 손상되면 NameNode가 새 자리를 찾지 못해 복구가 멈춥니다. 로그는 `Failed to place enough replicas, still in need of 1 to reach 2`. 복제 2·랙 2에서 랙당 최대 복제본이 1이기 때문입니다. `-triggerBlockReport`로는 풀리지 않고, 손상 블록 파일을 지우고 DataNode를 재시작하면 회복됩니다(07강 LAB 7-6).
- 복제본 일부만 손상된 블록은 `fsck`에서 `HEALTHY`, 손상 0으로 보입니다. `dfsadmin -report`의 `Blocks with corrupt replicas`나 `hview.py blocks`의 `[CORRUPT]`로 확인합니다(07강).
- 공간 쿼터 10MB 폴더에 6바이트 파일을 쓰면 거부됩니다(`diskspace consumed = 256 MB` = 블록 128MB × 복제 2 예약). 이름 쿼터 3이면 파일은 2개만 들어갑니다(폴더 자신 포함)(07강 LAB 7-2).
- MapReduce 작업 제출 파일(job.jar·job.split)의 기본 복제 수 10 때문에 노드 3대 클러스터에서 작업이 남긴 스테이징 파일이 계속 복제 부족으로 잡혔습니다. `mapreduce.client.submit.file.replication=3`으로 낮춤(07강 LAB 7-1).
- 디커미션은 기본 재복제 속도(multiplier 2, max-streams 2)로 블록 166개에 약 2분 30초, LAB 값(10·10)으로 약 40초 걸렸습니다. 다시 넣으면 남는 복제본이 그 노드에서 지워져 블록 3개만 남았고, 밸런서는 디스크 사용률 차이가 1% 미만이라 "balanced"로 끝났습니다(07강 LAB 7-4).
- 이미지 기본 log4j는 콘솔 로그를 stdout으로 보내 `hdfs dfs -cat > 파일` 결과에 `Found Checksum error` 경고가 섞였습니다. LAB은 [log4j.properties](conf/log4j.properties)로 stderr에 보냅니다(02강).
- default 큐 동시 컨테이너가 4개에서 막힌 원인은 지역성이 아니라 `user-limit-factor` 1(사용자 한 명은 큐 용량 60%까지)이었습니다. 2로 올리자 6개(04강).
- Spark 4.3 기본 이벤트 로그는 zstd 압축이라 텍스트 도구로 읽으려면 `spark.eventLog.compress=false`가 필요합니다. cluster 모드 이벤트 로그 폴더 이름에는 시도 번호 `_1`이 붙습니다(06강).

## 확인하지 못한 것

- 다중 호스트(실제 네트워크·스위치·디스크 장애), NameNode HA(JournalNode·ZKFC) 전환, Kerberos·Ranger, 이레이저 코딩.
- Amazon EMR에서의 실행. README의 EMR 비용은 AWS 가격 목록 API 값이고, 이 코스 LAB을 EMR에서 돌려 보지는 않았습니다.
