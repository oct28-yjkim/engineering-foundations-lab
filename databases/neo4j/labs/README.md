# Neo4j LAB 환경 준비 (Ubuntu · Amazon Linux)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 친구의 친구를 찾을 때 관계를 따라가는 경로 수와 사람 수가 어떻게 달라지는지 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 두 단계 경로의 끝을 적고 중복 제거 전후 인원 수를 대조합니다. 확장 플러그인은 따로 점검합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 **bash**에서 실행합니다. Neo4j는 Java 서버라서, Ubuntu와 Amazon Linux에서 똑같이 동작하는 **Docker 컨테이너**로 띄웁니다. 버전은 **Neo4j 2026.10.2 Community Edition**(2026-11 기준 최신)입니다.

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 2코어 | 4코어 |
| 메모리 | 4GB (Neo4j에 약 2GB) | 8GB |
| 디스크 | 10GB 여유 | SSD |
| OS | Ubuntu 24.04/26.04, Amazon Linux 2023 | (Ubuntu 22.04는 Neo4j 2026.05부터 지원 중단 예정 목록) |

EC2라면 `t3.large`(2 vCPU, 8GB)를 권장합니다. 온디맨드 서울 리전 기준 시간당 약 0.10달러 수준이고 실습 후 중지하면 EBS 요금만 남습니다. 정확한 금액은 [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/)에서 확인합니다. Community Edition은 무료이고 라이선스 동의가 필요 없습니다.

## 1. Docker 설치

```bash
# Ubuntu
sudo apt update && sudo apt install -y docker.io git
# Amazon Linux 2023
sudo dnf install -y docker git

sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
newgrp docker                     # 또는 로그아웃 후 다시 로그인
docker run --rm hello-world       # 동작 확인
```

## 2. Neo4j 컨테이너 시작

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
cd ~/engineering-foundations-lab
source databases/neo4j/labs/env.sh    # cyp, neo4j_run, neo4j_reset, lab_up/lab_check/lab_down
lab_up                                # 컨테이너 생성 → 준비 대기 → setup.cypher 적재
lab_check                             # OK: User 1000·FOLLOWS 4996, 쓰기·읽기 정상
```

`lab_up`이 실행하는 `docker run`은 아래와 같습니다(`neo4j_run` 함수). `~/neo4j-lab/import`·`backups` 폴더도 이때 만듭니다.

```bash
docker run -d --name neo4j-lab --label efl.course=neo4j \
  -p 127.0.0.1:7474:7474 -p 127.0.0.1:7687:7687 \
  -e NEO4J_AUTH=neo4j/neo4jlab-password \
  -e NEO4J_server_memory_heap_max__size=1G \
  -e NEO4J_server_memory_pagecache_size=512M \
  -v neo4j-lab-data:/data \
  -v "$HOME/neo4j-lab/import:/var/lib/neo4j/import" \
  neo4j:2026.10.2-community
```

| 옵션 | 뜻 |
| --- | --- |
| `-p 127.0.0.1:7474` | 웹 브라우저 UI (HTTP). 내 PC에서만 접속 |
| `-p 127.0.0.1:7687` | Bolt 프로토콜 (cypher-shell, 드라이버) |
| `NEO4J_AUTH` | 초기 사용자/비밀번호. 비밀번호는 8자 이상 (다음 LTS부터 기본 16자 이상) |
| `NEO4J_server_memory_*` | 설정 `server.memory.heap.max_size`, `server.memory.pagecache.size` (점 → `_`, 밑줄 → `__`) |
| `-v neo4j-lab-data:/data` | DB 파일을 Docker 볼륨에 보존 (컨테이너를 지워도 남음) |
| `-v .../import` | `LOAD CSV`로 읽을 파일을 두는 곳 |

EC2에서 내 PC 브라우저로 보려면 SSH 터널을 씁니다: `ssh -L 7474:localhost:7474 -L 7687:localhost:7687 ec2-user@<EC2 주소>` 후 내 PC에서 `http://localhost:7474`.

## 3. 접속 확인과 실습 데이터

```bash
cyp <<< "CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition;"
neo4j_reset        # 실습 데이터를 처음 상태로(setup.cypher, 인덱스·제약은 남음)
```

`neo4j_reset` 끝에 `Category 5 / Product 200 / User 1000`, `BOUGHT 4000 / FOLLOWS 4996 / IN 200`이 나오면 준비 끝입니다. `cyp`는 `docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password`를 줄인 함수입니다.

강의의 Cypher 블록은 두 가지 방법으로 실행합니다.

| 방법 | 명령 | 언제 |
| --- | --- | --- |
| 대화형 셸 | `docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password` 후 붙여 넣기 | 기본 |
| 한 번에 | `cyp <<'EOF'` … `EOF` (env.sh를 source한 셸) | 여러 문장을 스크립트로 |
| 웹 UI | 브라우저 `http://localhost:7474` | 결과를 그래프 그림으로 볼 때 |

## 4. 정리와 초기화

```bash
neo4j_reset                             # 데이터만 처음 상태로 (인덱스·제약은 남음)
docker stop neo4j-lab                   # 중지 (데이터 보존)
lab_up                                  # 다시 시작(멈춰 있으면 start)
lab_down                                # 완전 삭제: 컨테이너·볼륨·~/neo4j-lab
```

## 5. 파일과 검증 범위

| 파일 | 쓰는 곳 |
| --- | --- |
| [setup.cypher](setup.cypher) | 모든 강의: 사용자·상품·카테고리 그래프 생성 |
| [env.sh](env.sh) | `cyp`·`neo4j_run`·`neo4j_reset`과 표준 함수 `lab_up`·`lab_check`·`lab_down` |
| [lab.yaml](lab.yaml) | LAB 메타데이터(버전·검증 상태·CI) |

강의 전체 검증은 저장소 루트에서 공통 러너로 합니다([LAB 표준](../../../foundations/lab-standard.md)). 강의마다 `neo4j_reset`으로 데이터를 처음 상태로 돌린 뒤 `cypher`·`bash` 블록을 차례로 실행하고 **예상 출력**과 비교합니다. 학습자의 `~/neo4j-lab` 대신 `/tmp/efl-neo4j-lab`을 씁니다.

```bash
python3 scripts/lab_run.py databases/neo4j          # 00~05 전체(약 3분)
python3 scripts/lab_run.py databases/neo4j --list   # 건너뛰는 블록과 사유
```

| 항목 | 결과 (2026-12-06, Docker 29.9, `neo4j:2026.10.2-community`) |
| --- | --- |
| 00~05강 Cypher·bash 블록 | 러너로 전체 통과(05강 메모리 한도 재시작·LOAD CSV·dump/load 복원 포함) |
| 대화형 셸, 터미널 두 개 실습, 일부러 오래 도는 쿼리, GDS 플러그인 | `skip` 마커(사유는 `--list`로 확인) |

실행 계획의 세부 숫자(db hits, 시간)는 환경에 따라 다릅니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [06. 사과 두 개를 찾았는데 추천 결과에는 왜 하나만 남을까?](../lessons/06-routing-and-indexes.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
