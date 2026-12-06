# Neo4j LAB 환경 준비 (Ubuntu · Amazon Linux)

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
mkdir -p ~/neo4j-lab/import && cd ~/neo4j-lab

docker run -d --name neo4j-lab \
  -p 127.0.0.1:7474:7474 -p 127.0.0.1:7687:7687 \
  -e NEO4J_AUTH=neo4j/neo4jlab-password \
  -e NEO4J_server_memory_heap_max__size=1G \
  -e NEO4J_server_memory_pagecache_size=512M \
  -v neo4j-lab-data:/data \
  -v "$HOME/neo4j-lab/import:/var/lib/neo4j/import" \
  neo4j:2026.10.2-community

docker logs -f neo4j-lab          # "Started." 이 보이면 Ctrl+C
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
alias cyp='docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password'
echo "alias cyp='docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password'" >> ~/.bashrc

cyp <<< "CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition;"

git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
cp ~/engineering-foundations-lab/databases/neo4j/labs/setup.cypher ~/neo4j-lab/
cyp < ~/neo4j-lab/setup.cypher
```

마지막에 `Category 5 / Product 200 / User 1000`, `BOUGHT 4000 / FOLLOWS 4996 / IN 200`이 나오면 준비 끝입니다.

강의의 Cypher 블록은 두 가지 방법으로 실행합니다.

| 방법 | 명령 | 언제 |
| --- | --- | --- |
| 대화형 셸 | `docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password` 후 붙여 넣기 | 기본 |
| 한 번에 | `cyp <<'EOF'` … `EOF` | 여러 문장을 스크립트로 |
| 웹 UI | 브라우저 `http://localhost:7474` | 결과를 그래프 그림으로 볼 때 |

## 4. 정리와 초기화

```bash
cyp < ~/neo4j-lab/setup.cypher          # 데이터만 처음 상태로 (인덱스·제약은 남음)
docker stop neo4j-lab                   # 중지 (데이터 보존)
docker start neo4j-lab                  # 다시 시작
docker rm -f neo4j-lab && docker volume rm neo4j-lab-data   # 완전 삭제
```

## 5. 파일과 검증 범위

| 파일 | 쓰는 곳 |
| --- | --- |
| [setup.cypher](setup.cypher) | 모든 강의: 사용자·상품·카테고리 그래프 생성 |

| 항목 | 결과 (2026-12-06) |
| --- | --- |
| setup.cypher와 00~05강의 Cypher 블록 | Neo4j 2026.10.2 Community 엔진(Java 21, 임베디드 모드)에서 강의마다 새 DB로 순서대로 실행해 통과 |
| 일부러 실패시키는 블록 | 오류가 나는 것 확인 |
| Docker 컨테이너·`docker` bash 명령, 웹 UI, 터미널 두 개 실습 | 저장소 검증 환경에 Docker가 없어 **미실행**. 명령은 공식 문서 기준 |

같은 엔진을 썼으므로 Cypher 결과는 컨테이너에서도 같아야 합니다. 실행 계획의 세부 숫자(db hits, 시간)는 환경에 따라 다릅니다.
