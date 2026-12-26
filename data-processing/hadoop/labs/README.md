# Hadoop 실습 환경

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 파일을 나누어 저장하고 부분 결과를 합치는 과정을 연결해 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 입력의 단어 수와 최종 빈도 합계를 대조합니다. 복제본 수와 실제 처리 건수를 구분하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md) · [검증 기록](validation.md)

한 PC의 Docker로 Hadoop 3.5.0 클러스터를 띄웁니다. 비용 $0, 외부 계정 불필요. 모든 명령은 **저장소 루트**에서 실행합니다.

```bash
source data-processing/hadoop/labs/env.sh
lab_up        # 컨테이너 7개 기동, DataNode 3·NodeManager 3 등록, 안전 모드 해제까지 대기 (처음엔 이미지 받기 포함 약 2분)
lab_check     # HDFS 쓰기·읽기(복제 2) + MapReduce wordcount
lab_down      # 컨테이너·네트워크·볼륨 삭제
```

## 클러스터 구성

**그림 0-1. 물리 구조: LAB 컨테이너와 랙**

```mermaid
flowchart TB
    subgraph MASTER["관리 노드"]
        NN["namenode<br/>NameNode :9870"]
        RM["resourcemanager<br/>ResourceManager :8088"]
        JHS["historyserver<br/>JobHistory :19888"]
    end
    subgraph R1["/rack1"]
        W1["worker1<br/>DataNode + NodeManager"]
        W2["worker2<br/>DataNode + NodeManager"]
    end
    subgraph R2["/rack2"]
        W3["worker3<br/>DataNode + NodeManager"]
    end
    CL["client<br/>게이트웨이: hdfs · yarn · mapred · spark-submit"]
    CL -->|"HDFS RPC :8020"| NN
    CL -->|"작업 제출 :8032"| RM
    NN -.->|"하트비트 응답"| W1
    RM -.->|"컨테이너 시작"| W3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class W1,W2,W3 proc
    class NN,RM,JHS ctrl
    class CL ext
```

| 설정 | 값 | 기본값과 다른 이유 |
| --- | --- | --- |
| 복제 계수 | 2 | 노드 3대에서 복제 부족·재복제를 관찰하려고(기본 3) |
| 죽은 노드 판정 | 60초(`recheck-interval` 15초) | 기본 10분 30초는 LAB에서 너무 김 |
| 재복제 속도 | multiplier 10, max-streams 10 | 디커미션이 1분 안에 끝나게(기본 2·2) |
| 노드 자원 | 메모리 2,048MB, vCPU 2 | 노트북 메모리에 맞춤 |
| 최소 할당 | 256MB | 컨테이너 올림 계산을 작은 숫자로 보려고(기본 1,024MB) |
| 큐 | default 60%(최대 100%), etl 40%(최대 50%), `user-limit-factor` 2 | 04 강의의 큐 비교 |
| MapReduce 메모리 | AM·맵·리듀스 512MB(-Xmx384m) | 노드당 컨테이너 4개 |
| 작업 제출 파일 복제 | 3 | 기본 10은 노드 3대에서 늘 복제 부족(07 강의) |
| 로그 | 콘솔 로그를 stderr로([log4j.properties](conf/log4j.properties)) | 이미지 기본값은 stdout이라 `hdfs dfs -cat > 파일`에 경고가 섞임 |

설정 파일은 [conf 폴더](https://github.com/oct28-yjkim/engineering-foundations-lab/tree/main/data-processing/hadoop/labs/conf)에 있고 컨테이너에 읽기 전용으로 마운트됩니다. 바꾼 뒤에는 해당 컨테이너를 `docker compose -f data-processing/hadoop/labs/compose.yaml up -d --force-recreate 서비스`로 다시 만드세요. 파일 하나를 바인드 마운트하므로 `sed -i`처럼 새 파일로 바꾸는 편집은 실행 중인 컨테이너에 보이지 않습니다.

## 환경 함수

| 함수 | 하는 일 | 예 |
| --- | --- | --- |
| `hx 명령` | 게이트웨이(client)에서 실행. 파이프·glob은 `hx bash -c '...'` | `hx hdfs dfs -ls /` |
| `hon 노드 명령` | 지정 컨테이너에서 실행 | `hon worker1 jps` |
| `hjmx 노드 'JMX 이름' [jq]` | 데몬 JMX 값 읽기 | `hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystemState' '.beans[0].NumLiveDataNodes'` |
| `hwait_dn N` | 살아 있는 DataNode가 N개가 될 때까지(최대 120초) | `hwait_dn 2` |
| `hwait_repl 경로 [초]` | 복제 부족·손상·과잉이 0이고 모든 블록이 정상일 때까지 | `hwait_repl /user/hadoop` |
| `hwait_admin 워커 상태 [초]` | DataNode 관리 상태가 될 때까지 | `hwait_admin worker2 Decommissioned` |
| `yrm 경로 [jq]` | ResourceManager REST | `yrm metrics '.clusterMetrics.totalMB'` |
| `ywatch 앱이름` | 앱이 끝날 때까지 상태 변화와 최대 동시 컨테이너 | `ywatch word count` |
| `hlog 노드 [패턴]` | 데몬 로그 | `hlog namenode reportBadBlocks` |
| `spark_up` | Spark 4.3.0 배포본을 client의 `/opt/spark`에 준비(06 강의) | |

## 도구와 작업 파일

| 파일 | 하는 일 |
| --- | --- |
| [tools/hview.py](tools/hview.py) | `blocks 경로`(블록별 복제본 노드·랙·손상), `nodes`(DataNode 상태·블록 수), `health [경로]`(fsck 요약), `ok 경로`(모든 블록 정상이면 0) |
| [tools/edits.py](tools/edits.py) | `hdfs oev` XML에서 경로 접두사로 연산 종류를 셈(03 강의) |
| [tools/sparklog.py](tools/sparklog.py) | Spark 이벤트 로그에서 실행기 호스트와 스테이지별 지역성(06 강의) |
| [jobs/gen_words.py](jobs/gen_words.py) | 고정 시드 단어 말뭉치(20만 줄 = 9,793,185바이트) |
| [jobs/wc_mapper.py](jobs/wc_mapper.py), [wc_reducer.py](jobs/wc_reducer.py) | Hadoop Streaming 단어 세기 |
| [jobs/flaky_mapper.py](jobs/flaky_mapper.py) | 첫 맵의 첫 시도만 실패(05 강의 재시도) |
| [jobs/sleep_mapper.sh](jobs/sleep_mapper.sh) | 몇 초 자고 호스트 이름을 내보내는 매퍼(04 강의 동시 컨테이너) |
| [jobs/spark_wordcount.py](jobs/spark_wordcount.py) | PySpark 단어 세기 + 드라이버·실행기 호스트 출력(06 강의) |
| [conf/rack.sh](conf/rack.sh) | 랙 스크립트: worker3 → `/rack2`, worker1·2 → `/rack1` |

단위 테스트(Docker 불필요): `python3 -B -m unittest discover -s data-processing/hadoop/labs -p 'test_*.py'`

## 웹 화면

| 화면 | 주소 |
| --- | --- |
| NameNode | http://127.0.0.1:9870 |
| ResourceManager | http://127.0.0.1:8088 |
| JobHistory | http://127.0.0.1:19888 |

포트는 127.0.0.1에만 엽니다. 워커 화면(DataNode 9864, NodeManager 8042)은 `hon worker1 curl -s localhost:9864/jmx`처럼 컨테이너 안에서 봅니다.

## 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `lab_up`이 DataNode 대기에서 멈춤 | 메모리 부족으로 컨테이너 종료 | `docker stats --no-stream`, 다른 컨테이너 정리. 노드당 힙 384MB + 컨테이너 최대 2GB |
| `Name node is in safe mode` | 시작 직후 블록 보고 대기 | `hx hdfs dfsadmin -safemode wait` |
| 작업이 ACCEPTED에서 안 넘어감 | NodeManager 미등록 또는 큐 AM 한도 | `hx yarn node -list`, `yrm scheduler` |
| 06 강의 `spark_up` 느림 | Spark 이미지 첫 다운로드 | 한 번만. 이후 `spark-dist` 볼륨 재사용(`lab_down`이면 삭제) |
| 강의를 다시 실행했더니 출력이 다름 | 앞 LAB이 만든 상태(블록 수 등) | `lab_down && lab_up` 후 00부터 |
