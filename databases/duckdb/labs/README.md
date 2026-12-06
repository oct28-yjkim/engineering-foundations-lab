# DuckDB LAB 환경 준비 (Ubuntu · Amazon Linux)

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 **bash**에서 실행합니다. Ubuntu 22.04/24.04, Amazon Linux 2023에서 같은 명령을 씁니다. 서버·Docker·계정 설정은 필요 없습니다.

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 2코어 | 4코어 이상 (병렬 실습 비교) |
| 메모리 | 2GB | 4GB 이상 |
| 디스크 | 2GB 여유 | 05강 spill 실습용 5GB 여유 |
| 인터넷 | 설치 때만 | 04강 원격 파일·03강 서버 모드(선택) |

EC2라면 `t3.medium`(2 vCPU, 4GB)으로 충분합니다. 온디맨드 서울 리전 기준 시간당 약 0.05달러 수준이며 실습 후 중지하면 EBS 요금만 남습니다. 정확한 금액은 [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/)에서 확인합니다.

## 1. DuckDB CLI 설치

```bash
# 공통 도구 (Ubuntu)
sudo apt update && sudo apt install -y curl unzip git python3-venv
# 공통 도구 (Amazon Linux 2023) — 기본 Python 3.9는 DuckDB 2.0 Python 패키지에 너무 낮음
sudo dnf install -y unzip git python3.11 python3.11-pip

# DuckDB CLI (공식 설치 스크립트: ~/.duckdb/cli/latest/duckdb 에 설치)
curl https://install.duckdb.org | bash
echo 'export PATH="$HOME/.duckdb/cli/latest:$PATH"' >> ~/.bashrc
source ~/.bashrc

duckdb -c "SELECT version()"     # v2.0.1 이상
```

특정 버전으로 고정하려면 `curl https://install.duckdb.org | DUCKDB_VERSION=2.0.1 bash`. ([설치 스크립트 문서](https://duckdb.org/docs/2.0/operations_manual/installing_duckdb/install_script.html))

## 2. Python 패키지 (선택)

03강 LAB 3-3·3-4, 06강 LAB 6-1에서 씁니다. DuckDB 2.0 Python 패키지는 **Python 3.11 이상**이 필요합니다.

```bash
# Ubuntu 24.04 (python3 = 3.12)
python3 -m venv ~/duckdb-venv
# Amazon Linux 2023
python3.11 -m venv ~/duckdb-venv

source ~/duckdb-venv/bin/activate
pip install --upgrade pip
pip install duckdb pandas pyarrow
python3 -c "import duckdb; print(duckdb.__version__)"
```

새 터미널을 열 때마다 `source ~/duckdb-venv/bin/activate`를 먼저 실행합니다.

## 3. 실습 데이터 만들기

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
mkdir -p ~/duckdb-lab && cd ~/duckdb-lab
cp ~/engineering-foundations-lab/databases/duckdb/labs/*.sql ~/engineering-foundations-lab/databases/duckdb/labs/*.py .
duckdb shop.duckdb < setup.sql
```

마지막 줄에 `orders 1000000 | customers 1000`이 나오면 준비 끝입니다. 강의에서 `<저장소 경로>`는 `~/engineering-foundations-lab`입니다.

처음부터 다시 하고 싶으면:

```bash
cd ~/duckdb-lab && rm -rf shop.duckdb* *.csv *.parquet *.json orders_by_city backup_* && duckdb shop.duckdb < setup.sql
```

## 4. 파일 목록

| 파일 | 쓰는 곳 |
| --- | --- |
| [setup.sql](setup.sql) | 모든 강의: 주문 100만 건·고객 1,000명 생성 |
| [conflict.py](conflict.py) | 03강 LAB 3-3: 스냅샷과 쓰기 충돌 |
| [crash.py](crash.py) | 03강 LAB 3-4: 강제 종료 후 WAL 복구 |
| [pandas_arrow.py](pandas_arrow.py) | 06강 LAB 6-1: pandas·Arrow 연동, 2.0 API 변경 |
| [check_lessons.py](check_lessons.py) | 강의 속 SQL 블록을 실제 CLI로 실행해 검증 |

## 5. 검증 범위

`python3 check_lessons.py`는 강의마다 새 임시 폴더에서 `setup.sql`을 실행한 뒤 강의의 모든 ```` ```sql ```` 블록을 순서대로 DuckDB CLI로 실행합니다. 일부러 실패시키는 블록은 오류가 나야 통과합니다.

| 항목 | 결과 (2026-12-06, DuckDB 2.0.1 CLI, Linux x86_64) |
| --- | --- |
| 00~06강 SQL 블록 | 전체 통과 |
| conflict.py · crash.py · pandas_arrow.py | 실행해 강의의 예상 출력과 일치 확인 |
| 03강 터미널 두 개 잠금 실습, 06강 bash 블록 | 수동 실행해 확인 |
| 03강 Quack 서버, 04강 원격 파일 | 확장·인터넷 다운로드가 필요해 미실행 |

시간·크기 숫자(실행 시간, spill 양)는 CPU·디스크에 따라 달라집니다. 강의의 값은 4코어 환경의 예시입니다.
