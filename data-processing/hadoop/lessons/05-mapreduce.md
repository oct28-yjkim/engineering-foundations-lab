# 05. MapReduce로 단어를 셀 때 무엇을 옮길까?

[← 이전: 04 YARN](04-yarn-resources.md) · [학습 순서](../learning-path.md) · [다음: 06 Spark on YARN →](06-spark-on-yarn.md)

20만 줄에서 단어를 세는데 원본 파일보다 더 많은 데이터가 서버 사이를 오갔습니다. 단어별로 횟수만 알면 되는데 어떤 정보를 그렇게 많이 보냈을까요?

가령 한 줄에 `hadoop`이 세 번 나오면, 단어를 읽는 **맵** 단계에서 `(hadoop, 1)`을 세 번 내보냅니다. 같은 단어끼리 모아 합산하는 **리듀스** 단계로 이 기록들을 옮기는 과정이 **셔플**입니다. 보내기 전에 `(hadoop, 3)`으로 합쳐도 최종 답은 같습니다. 이 일을 맡는 **컴바이너**를 켜고 끄면서 전송량과 최종 답을 나란히 확인해 봅니다.

[용어 사전](../glossary.md) · [공식 문서: MapReduce 튜토리얼](https://hadoop.apache.org/docs/r3.5.0/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html) · [Hadoop Streaming](https://hadoop.apache.org/docs/r3.5.0/hadoop-streaming/HadoopStreaming.html) · [mapred-default.xml](https://hadoop.apache.org/docs/r3.5.0/hadoop-mapreduce-client/hadoop-mapreduce-client-core/mapred-default.xml) · 논문: [Dean & Ghemawat, MapReduce (OSDI 2004)](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 맵 → 파티션·정렬·스필 → 셔플 → 병합 → 리듀스의 흐름을 그림과 카운터로 설명합니다.
- 입력 블록 수와 맵 태스크 수, 리듀스 태스크 수와 출력 파일 수의 관계를 확인합니다.
- 컴바이너가 셔플 양을 줄이는 조건과 효과를 숫자로 비교합니다.
- 정렬 버퍼가 작을 때 스필이 늘어나는 것을 카운터로 봅니다.
- 태스크 실패가 재시도로 흡수되는 과정을 확인합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 맵 태스크(map task) | 각자 맡은 서류 더미에서 단어 세기 | 입력 분할 하나를 읽어 `(키, 값)` 쌍을 내보내는 태스크 |
| 리듀스 태스크(reduce task) | 단어별 집계표 만들기 | 같은 키의 값을 모두 받아 합치는 태스크. 출력 파일 `part-*` 하나를 씀 |
| 파티셔너(partitioner) | 어느 집계 담당에게 보낼지 정하기 | 키 → 리듀스 번호. 기본 `hash(키) mod 리듀스 수` |
| 셔플(shuffle) | 서류를 담당자별로 배달 | 같은 키의 값이 한곳에 모이도록 각 리듀스 작업이 여러 맵 작업의 결과에서 자기 몫을 HTTP로 가져오는 단계 |
| 정렬(sort) | 배달 전에 단어 순으로 정리 | 맵 출력과 리듀스 입력을 키 순서로 정렬. 리듀서는 같은 키가 연달아 온다고 믿고 처리 |
| 스필(spill) | 책상이 차면 바닥에 내려놓기 | 맵 출력 정렬 버퍼(`mapreduce.task.io.sort.mb`, 기본 100MB)가 80% 차면 디스크에 쓰는 것. 여러 개면 나중에 병합 |
| 컴바이너(combiner) | 배달 전에 내 몫을 먼저 합산 | 전송량을 줄이려고 맵 작업이 같은 키의 값을 미리 합치는 기능. 합계나 최댓값처럼 합치는 순서를 바꿔도 결과가 같을 때 씁니다. |
| 카운터(counter) | 작업 계기판 | 프레임워크·사용자가 세는 숫자. `Map output records`, `Reduce shuffle bytes` 등 |
| Hadoop Streaming | 통역 붙인 외주 | 표준 입력·출력을 쓰는 아무 프로그램(Python 등)을 매퍼·리듀서로 쓰는 도구 |
| 태스크 시도(task attempt) | 같은 일의 n번째 도전 | 실패하면 같은 태스크를 다른 시도 번호로 다시 실행. 기본 최대 4번 |
| 투기 실행(speculative execution) | 느린 사람 일을 다른 사람도 동시에 | 유난히 느린 태스크의 사본을 다른 노드에서 돌려 먼저 끝난 쪽을 씀. 기본 켜짐 |
| 출력 커미터(output committer) | 완성품만 진열대에 올리는 직원 | 태스크 결과를 임시 폴더에 쓰고 성공한 시도만 최종 폴더로 옮기는 부품. `_SUCCESS` 생성 |

## 2. 구조

**그림 5-1. 물리 구조: 맵 10개·리듀스 2개가 노드에 놓이는 모습**

```mermaid
flowchart TB
    subgraph HDFSIN["HDFS 입력 /user/hadoop/l05/words.txt (블록 10개)"]
        B[("블록 0 ~ 9<br/>worker1·2·3에 복제")]
    end
    subgraph W1["worker1"]
        M1["맵 태스크들<br/>(블록이 있는 노드 우선)"]
        L1[("로컬 디스크<br/>맵 출력 · 파티션별 정렬")]
        SH1["셔플 서버<br/>NodeManager 보조 서비스 :13562"]
    end
    subgraph W2["worker2"]
        M2["맵 태스크들"]
        L2[("로컬 디스크")]
        R0["리듀스 0"]
    end
    subgraph W3["worker3"]
        M3["맵 태스크들"]
        R1["리듀스 1"]
    end
    OUT[("HDFS 출력<br/>part-00000 · part-00001 · _SUCCESS")]
    B -->|"로컬 읽기"| M1
    B -->|"로컬 읽기"| M2
    B -->|"로컬 읽기"| M3
    M1 -->|"스필·병합"| L1
    M2 -->|"스필·병합"| L2
    L1 --> SH1
    SH1 -->|"HTTP로 파티션 0 조각"| R0
    SH1 -->|"HTTP로 파티션 1 조각"| R1
    R0 -->|"쓰기"| OUT
    R1 -->|"쓰기"| OUT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class M1,M2,M3,R0,R1 proc
    class B,L1,L2,OUT store
    class SH1 ctrl
```

| 구성 요소 | 하는 일 | 위치 |
| --- | --- | --- |
| MRAppMaster | 입력 분할 목록으로 맵 태스크를 만들고 컨테이너에 배치, 실패 시 재시도 | YARN 컨테이너([04 강의](04-yarn-resources.md)) |
| 맵 태스크 | 입력 분할 읽기 → 매퍼 → 정렬 버퍼 → 스필 파일 → 하나로 병합 | 블록이 있는 노드 우선(데이터 지역성) |
| 셔플 서버 | 끝난 맵 출력을 리듀스 태스크에 HTTP로 제공 | NodeManager 안의 `mapreduce_shuffle` 보조 서비스 |
| 리듀스 태스크 | 모든 맵에서 자기 파티션 가져오기 → 병합 정렬 → 리듀서 → HDFS 출력 | 아무 노드 |
| 맵 출력 파일 | HDFS가 아니라 노드 로컬 디스크에 둠(작업이 끝나면 지움) | NodeManager 로컬 디렉터리 |

맵 출력이 HDFS가 아닌 로컬 디스크에 있다는 점이 중요합니다. 맵이 끝난 뒤 그 노드가 죽으면 맵 출력도 사라지므로, AM은 그 노드에서 끝났던 맵 태스크를 **다시 실행**합니다.

**그림 5-2. 논리 구조: 키·값이 단계마다 바뀌는 모습(단어 세기)**

```mermaid
flowchart LR
    IN["입력 줄<br/>hadoop spark hadoop"] -->|"매퍼"| MO["(hadoop,1) (spark,1) (hadoop,1)"]
    MO -->|"컴바이너 (선택)"| CO["(hadoop,2) (spark,1)"]
    CO -->|"파티셔너 hash mod 2"| P["파티션 0: hadoop<br/>파티션 1: spark"]
    P -->|"셔플 + 병합 정렬"| RI["리듀스 0 입력<br/>hadoop → [2, 3, 1, ...]"]
    RI -->|"리듀서"| RO["hadoop 444507"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class IN,RO store
```

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 맵 하나와 리듀스 하나 사이**

```mermaid
sequenceDiagram
    autonumber
    participant AM as MRAppMaster
    participant M as 맵 태스크
    participant D as 맵 노드 로컬 디스크
    participant S as 셔플 서버 (맵 노드)
    participant R as 리듀스 태스크
    AM->>M: 입력 분할 하나 배정
    loop 레코드마다
        M->>M: 매퍼 → (키, 값) → 정렬 버퍼 (파티션 번호 포함)
        Note over M: 버퍼 80% 차면 파티션·키로 정렬해 스필 (컴바이너 적용)
        M->>D: 스필 파일
    end
    M->>D: 스필 파일들을 파티션별로 병합한 출력 1개
    M-->>AM: 맵 완료
    AM-->>R: 맵 완료 이벤트 (위치)
    R->>S: 내 파티션 조각 요청 (HTTP)
    S-->>R: 정렬된 조각
    R->>R: 모든 조각 병합 정렬 → 리듀서 실행
    R->>AM: 커밋 요청 → 임시 출력을 최종 폴더로
```

**그림 5-4. 상태 변화: 태스크 시도와 커밋**

```mermaid
stateDiagram-v2
    state "실행 중 (임시 폴더에 출력)" as RUN
    state "커밋 대기" as COMMIT
    state "성공 (최종 폴더로 이동)" as OK
    state "실패 (다른 시도로 재실행)" as FAIL
    [*] --> RUN: 컨테이너 배정
    RUN --> COMMIT: 리듀서 끝남
    COMMIT --> OK: AM이 이 시도만 커밋 허락
    RUN --> FAIL: 예외 · 시간 초과 · 노드 손실
    FAIL --> RUN: 시도 번호 +1 (최대 4)
    OK --> [*]
```

1. 리듀스 태스크는 맵이 5% 끝나면(`mapreduce.job.reduce.slowstart.completedmaps` 기본 0.05) 미리 시작해 셔플을 시작합니다. 그러나 **리듀서 함수**는 모든 맵이 끝나야 실행됩니다. 같은 키의 마지막 값이 어느 맵에서 올지 모르기 때문입니다.
2. 태스크 출력은 `_temporary/시도ID/` 아래에 쓰이고, AM이 허락한 시도 하나만 최종 폴더로 옮겨집니다. 투기 실행으로 같은 태스크가 두 번 돌아도 결과 파일은 하나입니다. Spark도 HDFS에 쓸 때 같은 Hadoop 커미터를 씁니다([Spark 08 강의](../../spark/lessons/08-tables-writes.md)).

## 4. 기능 한눈에

| 하고 싶은 것 | 명령·설정 |
| --- | --- |
| Java 예제 실행 | `hadoop jar .../hadoop-mapreduce-examples-3.5.0.jar wordcount 입력 출력` |
| Python 매퍼·리듀서 | `mapred streaming -files m.py,r.py -mapper "python3 m.py" -reducer "python3 r.py" -input … -output …` |
| 컴바이너 지정 | Streaming `-combiner "python3 r.py"`, Java `job.setCombinerClass` |
| 리듀스 수 | `-numReduceTasks N` 또는 `-D mapreduce.job.reduces=N` |
| 정렬 버퍼 크기 | `-D mapreduce.task.io.sort.mb=100`(기본), 스필 기준 `mapreduce.map.sort.spill.percent=0.80` |
| 맵 출력 압축 | `-D mapreduce.map.output.compress=true`(기본 false) |
| 재시도 횟수 | `mapreduce.map.maxattempts`·`mapreduce.reduce.maxattempts`(기본 4) |
| 끝난 작업 카운터 | 작업 로그 끝부분, JobHistory 웹(`:19888`), `mapred job -history 작업폴더` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　중간 결과를 묶는 시점 → 네트워크 전송량과 최종 단어 빈도

1. **Skydive에 요청** “이 실습에서 ‘중간 결과를 묶는 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 입력 만들기: 20만 줄, 블록 10개’입니다.
3. **결과 확인** **네트워크 전송량과 최종 단어 빈도**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 블록 크기 128MB, 1GB 파일 하나를 입력으로 하면 맵 태스크는 기본 몇 개인가요? 1MB 파일 1,000개라면?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 5-1. 입력 만들기: 20만 줄, 블록 10개

[gen_words.py](../labs/jobs/gen_words.py)는 단어 20개를 지프 분포(앞 단어일수록 자주)로 뽑아 줄마다 8개씩 쓰는 결정적 생성기입니다. 클러스터 결과와 비교할 **정답**을 로컬에서 먼저 계산해 둡니다.

```bash
hx bash -c 'python3 /opt/efl/jobs/gen_words.py 200000 > /tmp/words.txt
hdfs dfs -rm -r -f -skipTrash /user/hadoop/l05 >/dev/null; hdfs dfs -mkdir -p /user/hadoop/l05
hdfs dfs -D dfs.blocksize=1048576 -put -f /tmp/words.txt /user/hadoop/l05/words.txt
hdfs dfs -stat "크기 %b, 블록 크기 %o" /user/hadoop/l05/words.txt
echo "블록 수: $(hdfs fsck /user/hadoop/l05/words.txt -files -blocks 2>/dev/null | grep -c "^[0-9]*\. ")"
python3 /opt/efl/jobs/wc_mapper.py < /tmp/words.txt | sort | python3 /opt/efl/jobs/wc_reducer.py > /tmp/oracle.tsv
sort -k2,2nr /tmp/oracle.tsv | head -3' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
크기 9793185, 블록 크기 1048576
블록 수: 10
hadoop	444507
spark	222394
yarn	147781
```

로컬 파이프라인 `매퍼 | sort | 리듀서`가 MapReduce의 축소판입니다. `sort`가 셔플·정렬 역할을 합니다. [wc_reducer.py](../labs/jobs/wc_reducer.py)는 같은 키가 연달아 온다는 정렬 보장에 기대 이전 키와만 비교합니다.

### LAB 5-2. 컴바이너 없이: 카운터 읽기

```bash
mrcount() { grep -E "Launched map tasks|(Data|Rack)-local map tasks|Map input records|Map output records|Map output bytes|Combine (input|output) records|Reduce shuffle bytes|Reduce input records|Reduce output records|Spilled Records" "$1" | sed 's/^[[:space:]]*//'; }
wc_job() {  # wc_job 출력이름 plain|combine [-D 옵션...]
  local out=$1 comb=""; [ "$2" = combine ] && comb="-combiner 'python3 wc_reducer.py'"; shift 2
  hx bash -c "hdfs dfs -rm -r -f -skipTrash /user/hadoop/l05/$out >/dev/null 2>&1
    mapred streaming -D mapreduce.job.name=$out $* -files /opt/efl/jobs/wc_mapper.py,/opt/efl/jobs/wc_reducer.py \
      -input /user/hadoop/l05/words.txt -output /user/hadoop/l05/$out \
      -mapper 'python3 wc_mapper.py' -reducer 'python3 wc_reducer.py' $comb -numReduceTasks 2" > /tmp/l05-$out.log 2>&1
}
wc_job plain plain && mrcount /tmp/l05-plain.log
```

예상 출력:

<!-- lab: expect -->
```text
Launched map tasks=10
Data-local map tasks=
Map input records=200000
Map output records=1600000
Map output bytes=12993185
Combine input records=0
Combine output records=0
Reduce shuffle bytes=16193305
Reduce input records=1600000
Reduce output records=20
Spilled Records=3200000
```

- `wc_job`은 같은 Streaming 명령을 이름·컴바이너·`-D` 옵션만 바꿔 실행하는 이 LAB의 셸 함수이고, `mrcount`는 작업 로그 끝의 카운터 중 이 강의에서 보는 줄만 고릅니다. `-D`·`-files` 같은 공통 옵션은 Streaming 옵션(`-input` 등)보다 앞에 둡니다.
- 맵 10개 = 블록 10개. `Data-local map tasks`는 자기 블록 복제본이 있는 노드에서 돈 맵 수입니다. 실측은 실행마다 9~10개였고, 나머지는 같은 랙 노드(`Rack-local`)에서 돌았습니다. ApplicationMaster가 블록 위치를 선호 위치로 요청하고 스케줄러가 잠시 기다려 주기 때문입니다([04 강의](04-yarn-resources.md) 3절).
- `Map output records` 1,600,000 = 20만 줄 × 단어 8개. 이 160만 쌍이 그대로 셔플됩니다(`Reduce shuffle bytes` 약 16MB, 입력 9.8MB보다 큼: 단어마다 `\t1`과 길이 정보가 붙음).
- `Spilled Records` 3,200,000 = 맵 쪽 스필 160만 + 리듀스 쪽 병합 160만. 레코드가 디스크를 두 번 거쳤습니다.

### LAB 5-3. 컴바이너를 켜면

```bash
wc_job combined combine && mrcount /tmp/l05-combined.log
```

예상 출력:

<!-- lab: expect -->
```text
Launched map tasks=10
Data-local map tasks=
Map input records=200000
Map output records=1600000
Map output bytes=12993185
Combine input records=1600000
Combine output records=200
Reduce shuffle bytes=2763
Reduce input records=200
Reduce output records=20
Spilled Records=400
```

- `Combine output records` 200 = 맵 10개 × 단어 20종. 맵마다 자기 몫을 먼저 합쳐 160만 쌍이 200쌍이 됐습니다.
- `Reduce shuffle bytes` 16,193,305 → 2,763(약 5,900분의 1). 네트워크로 옮기는 양이 줄어든 만큼 큰 작업에서는 시간이 크게 줄어듭니다.
- 컴바이너는 0번, 1번, 여러 번 실행될 수 있습니다(스필마다·병합 때). 그래서 결과가 실행 횟수와 상관없는 연산(합, 최댓값, 개수)에만 씁니다. 평균은 그대로 쓰면 틀립니다(합과 개수를 따로 넘겨야 함).

### LAB 5-4. 출력 파일과 파티션, 정답 대조

```bash
hx bash -c 'hdfs dfs -ls -C /user/hadoop/l05/combined
for p in 0 1; do echo "part-0000$p: $(hdfs dfs -cat /user/hadoop/l05/combined/part-0000$p | cut -f1 | tr "\n" " ")"; done
hdfs dfs -cat "/user/hadoop/l05/combined/part-*" | sort > /tmp/mr.tsv
diff <(sort /tmp/oracle.tsv) /tmp/mr.tsv && echo "MapReduce 결과 = 로컬 정답 (20개 단어)"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
/user/hadoop/l05/combined/_SUCCESS
/user/hadoop/l05/combined/part-00000
/user/hadoop/l05/combined/part-00001
part-00000: block container disk hadoop hdfs key queue rack shuffle spark task value
part-00001: map network node reduce replica sort split yarn
MapReduce 결과 = 로컬 정답 (20개 단어)
```

- 리듀스 2개라 출력 파일도 2개입니다. 어느 단어가 어느 파일에 갈지는 `hash(단어) mod 2`로 정해지고, 각 파일 안은 키 순서로 정렬돼 있습니다. 전체 정렬이 필요하면 리듀스 1개를 쓰거나 범위 파티셔너(`TotalOrderPartitioner`)를 씁니다.
- 컴바이너가 있어도 없어도 결과는 정답과 같습니다. 합은 나눠서 더해도 같기 때문입니다.

### LAB 5-5. 정렬 버퍼가 작으면 스필이 늘어난다

```bash
wc_job smallbuf plain -D mapreduce.task.io.sort.mb=1
for f in plain smallbuf; do
  b=$(grep -o 'FILE: Number of bytes written=[0-9]*' /tmp/l05-$f.log | cut -d= -f2)
  echo "$f: $(grep -o 'Spilled Records=[0-9]*' /tmp/l05-$f.log), 로컬 디스크 쓰기 약 $((b / 1000000))MB"
done
```

예상 출력:

<!-- lab: expect -->
```text
plain: Spilled Records=3200000, 로컬 디스크 쓰기 약 36MB
smallbuf: Spilled Records=4800000, 로컬 디스크 쓰기 약 52MB
```

- 맵 하나의 출력은 약 1.3MB인데 정렬 버퍼를 1MB로 줄이면 80%(약 0.8MB)에서 스필이 두 번 일어나고, 두 스필 파일을 다시 병합하느라 레코드를 한 번 더 씁니다. 스필 레코드 320만 → 480만, 로컬 디스크 쓰기 약 36MB → 약 52MB입니다.
- 운영에서 `Spilled Records`가 `Map output records`의 2배를 크게 넘으면 정렬 버퍼(`io.sort.mb`)를 키우거나 컴바이너·맵 출력 압축을 검토합니다.

### LAB 5-6. 일부러 실패하는 맵: 재시도

[flaky_mapper.py](../labs/jobs/flaky_mapper.py)는 0번 맵의 첫 시도(`attempt_..._m_000000_0`)에서만 종료 코드 3으로 실패합니다.

```bash
hx bash -c "hdfs dfs -rm -r -f -skipTrash /user/hadoop/l05/flaky >/dev/null 2>&1
  mapred streaming -D mapreduce.job.name=flaky -files /opt/efl/jobs/flaky_mapper.py,/opt/efl/jobs/wc_reducer.py \
    -input /user/hadoop/l05/words.txt -output /user/hadoop/l05/flaky \
    -mapper 'python3 flaky_mapper.py' -reducer 'python3 wc_reducer.py' -numReduceTasks 1" > /tmp/l05-flaky.log 2>&1
grep -E "Status : FAILED|subprocess failed|completed successfully|Failed map tasks|Launched map tasks" /tmp/l05-flaky.log | sed 's/^[[:space:]]*//' | cut -c1-110
hx bash -c 'hdfs dfs -cat /user/hadoop/l05/flaky/part-00000 | sort | diff - <(sort /tmp/oracle.tsv) && echo "재시도 후 결과 = 정답"'
```

예상 출력:

<!-- lab: expect -->
```text
2026-12-09 15:15:32 INFO  Job:1793 - Task Id : attempt_1796828737379_0014_m_000000_0, Status : FAILED
Error: java.lang.RuntimeException: PipeMapRed.waitOutputThreads(): subprocess failed with code 3
2026-12-09 15:15:49 INFO  Job:1765 - Job job_1796828737379_0014 completed successfully
Failed map tasks=1
Launched map tasks=11
재시도 후 결과 = 정답
```

- 0번 맵의 시도 `_0`이 실패하자 AM이 시도 `_1`을 새 컨테이너에서 실행했습니다. 맵이 10개인데 `Launched map tasks=11`, `Failed map tasks=1`입니다.
- 실패한 시도의 출력은 커밋되지 않으므로 결과에 중복이 없습니다. 같은 태스크가 4번(`maxattempts`) 실패하면 작업 전체가 실패합니다.
- 매퍼가 외부 시스템(DB 쓰기, API 호출)을 건드리면 재시도·투기 실행 때 그 부수 효과는 되돌려지지 않습니다. MapReduce가 보장하는 것은 HDFS 출력 파일뿐입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 단계마다 디스크를 거침 | 맵 출력 → 로컬 디스크, 리듀스 출력 → HDFS. 여러 단계 작업은 매번 HDFS에 쓰고 다시 읽음 | 반복·여러 단계 처리는 Spark([06 강의](06-spark-on-yarn.md))가 메모리·셔플 재사용으로 유리 |
| 리듀서는 모든 맵이 끝나야 시작 | 같은 키의 마지막 값이 어디서 올지 모름 | 맵이 하나라도 느리면 전체가 늦음 → 투기 실행, 입력 크기 고르게 |
| 키 쏠림(스큐) | 한 키가 많으면 그 리듀스만 오래 걸림. LAB 입력은 `hadoop`이 전체의 약 28% | 컴바이너로 줄이고, 그래도 크면 키에 소금(salt)을 붙여 나눈 뒤 두 번 집계 |
| 컴바이너는 결합·교환 법칙이 맞을 때만 | 실행 횟수가 정해지지 않음 | 합·최댓값·개수는 가능, 평균·중앙값은 그대로 불가 |
| 작은 파일 = 맵 태스크 폭증 | 기본 입력 형식은 파일마다 최소 분할 하나 | `CombineTextInputFormat`, 입력 파일 합치기([03 강의](03-namenode-metadata.md) LAB 3-5) |
| 부수 효과는 재시도에서 중복 | 출력 커미터는 HDFS 파일만 관리 | 외부 쓰기는 멱등하게(같은 키로 덮어쓰기) |
| Streaming은 텍스트 줄 단위 | 키·값을 탭으로 구분한 문자열로 주고받음 | 이진 데이터·복잡한 타입은 Java API나 Spark |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `PipeMapRed.waitOutputThreads(): subprocess failed with code N` | Streaming 매퍼·리듀서 프로그램이 오류로 종료 | `yarn logs -applicationId ID -log_files stderr`에서 Python 예외 |
| `Unrecognized option: -files` | 공통 옵션(`-D`, `-files`)을 Streaming 옵션 뒤에 씀 | 명령에서 `-files`를 `-input` 앞으로 |
| 리듀스 하나만 유난히 오래 걸림 | 키 쏠림 | 리듀스별 `Reduce input records`(JobHistory 태스크 화면) |
| `Spilled Records`가 매우 큼 | 정렬 버퍼 부족 | LAB 5-5처럼 `io.sort.mb`와 맵 출력 크기 비교 |
| `Too many fetch-failures` | 셔플 서버(맵 노드)에 접속 실패, 노드 손실 | 그 노드의 NodeManager 상태, AM이 그 맵을 재실행했는지 |
| 결과에 같은 키가 두 줄 | 리듀서가 정렬 보장 없이 처리(파티셔너·비교기 불일치) | 키 형식(앞뒤 공백), 사용자 파티셔너 |

## 확인 문제

1. 블록 크기 128MB, 1GB 파일 하나를 입력으로 하면 맵 태스크는 기본 몇 개인가요? 1MB 파일 1,000개라면?
2. LAB 5-3에서 컴바이너 출력이 200개인 이유는?
3. "각 사용자별 평균 체류 시간"을 컴바이너로 그대로 계산하면 왜 틀리나요? 어떻게 바꾸나요?
4. 맵 태스크가 다 끝난 뒤 그 노드가 죽었습니다. 무엇이 다시 실행되고 왜인가요?
5. LAB 5-6에서 실패한 시도가 남긴 출력이 결과에 섞이지 않는 이유는?

<details><summary>답 보기</summary>

1. 1GB ÷ 128MB = 8개입니다. 1MB 파일 1,000개는 파일마다 분할이 하나라 1,000개입니다.
2. 맵 태스크 10개가 각자 자기 입력의 20종 단어를 합쳐 단어마다 한 줄씩 내보냈기 때문입니다(10 × 20).
3. 평균의 평균은 전체 평균이 아니기 때문입니다(묶음 크기가 다름). 컴바이너는 (합, 개수)를 내보내고 리듀서가 합의 합 ÷ 개수의 합으로 평균을 계산하게 바꿉니다.
4. 그 노드에서 끝났던 맵 태스크가 다시 실행됩니다. 맵 출력은 HDFS가 아니라 그 노드의 로컬 디스크에 있어서, 아직 셔플로 가져가지 않은 리듀스가 받을 수 없기 때문입니다.
5. 태스크 출력은 시도별 임시 폴더에 쓰이고, AM이 허락한 성공 시도만 최종 폴더로 옮겨지기(커밋) 때문입니다.

</details>

---

[← 이전: 04 YARN](04-yarn-resources.md) · [학습 순서](../learning-path.md) · [다음: 06 Spark on YARN →](06-spark-on-yarn.md)
