# 15-721 OLAP 내부 구조 LAB 환경 준비 (Ubuntu · Amazon Linux)

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 **저장소 루트에서 bash**로 실행합니다. 두 엔진을 씁니다.

- **DuckDB 2.0**(CLI + Python 패키지): 프로세스 안에서 도는 분석 엔진. 대부분의 LAB.
- **ClickHouse 26.8**(Docker): 서버형 분석 엔진. 실행 시간·읽은 행·메모리를 서버가 직접 재 줍니다.
- **olap.py**: 표준 라이브러리만 쓰는 축소판 실험(실행 모델, 해시 테이블, morsel, WCOJ, 조인 순서 등 15개 명령).

## 준비물

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 2코어 (AVX2 필요, ClickHouse 공식 이미지 조건) | 4코어 (06강 병렬 비교) |
| 메모리 | 4GB | 8GB (07강 큰 쪽 build 실험이 약 350MiB, ClickHouse 서버 자체 1GB 안팎) |
| 디스크 | 3GB 여유 | 5GB (Parquet 실험 파일 약 400MB + Docker 이미지 약 1GB) |
| 소프트웨어 | bash, curl, python3 3.11+, Docker(Compose v2) | `strace`(09강), `jq`(선택) |

## 비용

노트북이나 기존 리눅스 머신이 있으면 **0원**입니다. 클라우드 VM을 쓴다면:

| 선택 | 사양 | 온디맨드 요금(약, 리눅스) | 이 코스 전체(약 36시간) |
| --- | --- | --- | --- |
| EC2 `t3.large` | 2 vCPU, 8GB | 서울 시간당 약 0.10달러 | 약 4달러 |
| EC2 `c6i.xlarge` | 4 vCPU, 8GB | 서울 시간당 약 0.19달러 | 약 7달러 |
| EBS gp3 20GB | 디스크 | 월 약 1.8달러 | 중지해 두는 동안에도 과금 |

실습하지 않을 때는 인스턴스를 **중지**하세요(EBS 요금만 남음). 정확한 금액은 [EC2 온디맨드 요금](https://aws.amazon.com/ec2/pricing/on-demand/)에서 리전을 골라 확인합니다. 이 코스는 유료 API·GPU를 쓰지 않습니다.

## 1. 공통 도구

```bash
# Ubuntu 22.04/24.04
sudo apt update && sudo apt install -y curl git python3-venv strace
# Amazon Linux 2023 (기본 Python 3.9는 DuckDB 2.0 Python 패키지에 너무 낮음)
sudo dnf install -y git python3.11 python3.11-pip strace
```

## 2. DuckDB CLI

```bash
curl https://install.duckdb.org | bash
echo 'export PATH="$HOME/.duckdb/cli/latest:$PATH"' >> ~/.bashrc
source ~/.bashrc
duckdb -c "SELECT version()"     # v2.0.1 이상
```

설치 스크립트를 못 쓰는 환경이면 `pip install duckdb-cli`로도 같은 CLI가 설치됩니다. 자세한 내용은 [DuckDB 코스 LAB 안내](../../duckdb/labs/README.md)를 참고하세요.

## 3. Python 패키지 (09강·13강)

```bash
python3 -m venv ~/olap-venv            # Amazon Linux 2023은 python3.11 -m venv ~/olap-venv
source ~/olap-venv/bin/activate
pip install --upgrade pip
pip install duckdb pyarrow pandas numpy
python3 -c "import duckdb, pyarrow, pandas; print(duckdb.__version__)"
```

## 4. Docker (ClickHouse LAB)

```bash
# Ubuntu
sudo apt install -y docker.io docker-compose-v2
# Amazon Linux 2023: docker 설치 후 Compose 플러그인은 https://docs.docker.com/compose/install/linux/ 참고
sudo dnf install -y docker && sudo systemctl enable --now docker

sudo usermod -aG docker "$USER"   # 다시 로그인해야 적용
docker compose version
```

## 5. 실습 데이터 만들고 서버 시작

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
cd ~/engineering-foundations-lab
source databases/olap-internals/labs/env.sh   # OLAP_WORK 기본값: ~/olap-lab
olap_data       # sales 500만 행, products 1만, stores 200, edges 29만 + Parquet (4코어 약 5초)
olap_up         # ClickHouse 26.8 시작 (127.0.0.1:18123, 처음엔 이미지 내려받기)
olap_ch_load    # 같은 Parquet을 ClickHouse 테이블로
```

예상 결과(마지막):

```text
edges     292419
products   10000
sales    5000000
stores       200
```

끝내려면 `olap_down`(컨테이너와 ClickHouse 볼륨 삭제). DuckDB 파일과 Parquet은 `$OLAP_WORK`에 남으니 필요 없으면 `rm -rf ~/olap-lab`.

## 6. env.sh 함수

| 함수 | 하는 일 |
| --- | --- |
| `dq "SQL"` | 실습 DB(`$OLAP_WORK/olap.duckdb`)에서 실행. 상대 경로 `data/...`는 `$OLAP_WORK/data` |
| `dqt "SQL"` | 위와 같고 실행 시간(`Run Time`) 출력 |
| `dqm "SQL"` | 빈 메모리 DB에서 실행 |
| `chq "SQL" [설정=값...]` | ClickHouse HTTP로 실행. 예: `chq "SELECT 1" max_threads=1` |
| `chqz "SQL"` | zstd로 압축된 응답을 그대로 받음(전송량 비교) |
| `cht "SQL" [설정=값...]` | 서버가 잰 실행 시간(ms)·읽은 행·읽은 크기·메모리 출력 |
| `olap 명령` | `olap.py` 축소판 실험. `olap --help`로 목록 |
| `olap_data` / `olap_up` / `olap_ch_load` / `olap_down` | 데이터 생성 / 서버 시작 / 적재 / 정리 |

`dq`는 DuckDB를 실행할 때 `AI_AGENT`·`CLAUDECODE` 환경 변수를 지웁니다. 이 변수가 있으면 DuckDB 2.0 CLI가 AI 에이전트용 출력 모드(JSON 오류, 압축된 표)로 바뀌어 예상 결과와 모양이 달라지기 때문입니다.

## 7. 파일

| 파일 | 내용 |
| --- | --- |
| [env.sh](env.sh) | 위 함수들 |
| [setup.sql](setup.sql) | 실습 데이터 생성(DuckDB). 열마다 `hash(i + 서로 다른 큰 수)`로 난수를 만듦([11강](../lessons/11-cost-models.md) LAB 11-4의 이유) |
| [compose.yaml](compose.yaml) | ClickHouse 26.8. `$OLAP_WORK/data`를 읽기 전용으로 `user_files/olap`에 연결 |
| [olap.py](olap.py) | 표준 라이브러리 축소판 실험 15개 |
| [udf.py](udf.py) | 09강 UDF 비교(DuckDB Python API) |
| [pandas_scan.py](pandas_scan.py) | 13강 DataFrame 직접 쿼리 |
| [run_lessons.py](run_lessons.py) | 강의 문서의 bash 블록을 순서대로 실행해 검증 |

## 8. 검증 기록

| 항목 | 값 |
| --- | --- |
| 검증일 | 2026-12-06 |
| 머신 | 4 vCPU(Intel Xeon 2.1GHz, AVX-512), 하이퍼스레드 없음, Ubuntu 24.04 컨테이너 |
| 버전 | DuckDB 2.0.1(CLI·Python), ClickHouse 26.8.56.12, Python 3.13 |
| 방법 | `python3 databases/olap-internals/labs/run_lessons.py`로 00~13강 bash 블록 전부 실행 |
| 실행 안 한 것 | `sudo`가 들어간 줄(설치, THP 변경), `perf`(컨테이너에 없음) |

시간(ms, 초) 값은 머신마다 다릅니다. 같은 머신에서 설정을 바꿨을 때의 **비율**을 보세요. 행 수·크기·결과 값은 같은 데이터면 같게 나옵니다(병렬 `LIMIT`처럼 순서가 정해지지 않은 경우만 조금씩 다름).
