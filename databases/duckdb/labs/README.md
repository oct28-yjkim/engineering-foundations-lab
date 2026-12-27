# DuckDB LAB 환경 준비 (Ubuntu · Amazon Linux)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 서버 없이 파일을 쿼리하고, 행을 묶는 기준에 따라 집계의 단위가 어떻게 바뀌는지 확인합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 도시별 건수 합계가 원본 100만 건인지 확인하고 부산 CSV를 다시 읽어 1,000건인지 셉니다. 금액은 실행마다 달라질 수 있습니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

[브라우저 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html)은 별도 설치 없이 바로 시작합니다. 첫 실행 때 jsDelivr에서 DuckDB-Wasm을 내려받습니다. 인터넷 연결과 WebAssembly를 지원하는 브라우저가 필요합니다. 입력은 페이지가 준비하는 예제 여섯 건입니다. 새로고침하면 변경이 사라집니다.

로컬 LAB은 **bash**에서 시작합니다. Ubuntu 22.04/24.04, Amazon Linux 2023에서 같은 명령을 씁니다. 서버·Docker·계정 설정은 필요 없습니다.

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 2코어 | 4코어 이상 (병렬 실습 비교) |
| 메모리 | 2GB | 4GB 이상 |
| 디스크 | 2GB 여유 | 05강 spill 실습용 5GB 여유 |
| 인터넷 | 설치 때만 | 04강 원격 파일·03강 서버 모드·08강 SQLite 확장 설치(선택) |

EC2라면 `t3.medium`(2 vCPU, 4GB)으로 충분합니다. 온디맨드 서울 리전 기준 시간당 약 0.05달러 수준이며 실습 후 중지하면 EBS 요금만 남습니다. 정확한 금액은 [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/)에서 확인합니다.

## 1. DuckDB CLI 설치

```bash
# 공통 도구 (Ubuntu)
sudo apt update && sudo apt install -y curl unzip git python3-venv
# 공통 도구 (Amazon Linux 2023) — 기본 Python 3.9는 DuckDB 2.0 Python 패키지에 너무 낮음
sudo dnf install -y unzip git python3.11 python3.11-pip

# DuckDB CLI 2.0.1 (공식 설치 스크립트: ~/.duckdb/cli/latest/duckdb 에 설치)
curl https://install.duckdb.org | DUCKDB_VERSION=2.0.1 bash
echo 'export PATH="$HOME/.duckdb/cli/latest:$PATH"' >> ~/.bashrc
source ~/.bashrc

duckdb -c "SELECT version()"     # v2.0.1
```

pip로 받아도 같은 CLI입니다: `pip install duckdb-cli==2.0.1`(저장소 CI가 쓰는 방법). ([설치 스크립트 문서](https://duckdb.org/docs/2.0/operations_manual/installing_duckdb/install_script.html))

## 2. Python 패키지 (선택)

03강 LAB 3-3·3-4, 06강 LAB 6-1, 07·08강 로컬 실습에서 씁니다. DuckDB 2.0 Python 패키지는 **Python 3.11 이상**이 필요합니다.

```bash
# Ubuntu 24.04 (python3 = 3.12)
python3 -m venv ~/duckdb-venv
# Amazon Linux 2023
python3.11 -m venv ~/duckdb-venv

source ~/duckdb-venv/bin/activate
pip install --upgrade pip
pip install duckdb==2.0.1 pandas==3.0.5 pyarrow==26.0.1
python3 -c "import duckdb; print(duckdb.__version__)"
```

새 터미널을 열 때마다 `source ~/duckdb-venv/bin/activate`를 먼저 실행합니다.

## 3. 실습 데이터 만들기

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
cd ~/engineering-foundations-lab
source databases/duckdb/labs/env.sh   # DUCKDB_LAB=~/duckdb-lab (다른 곳을 쓰려면 먼저 export DUCKDB_LAB=경로)
lab_up                                # 폴더 생성, setup.sql·*.py 복사, shop.duckdb 생성
lab_check                             # OK: orders 1000000행
```

`OK: orders 1000000행`이 나오면 준비 끝입니다. 강의의 bash 블록은 이 셸(`$DUCKDB_LAB` 변수가 있는 셸)에서 실행합니다.

처음부터 다시 하고 싶으면:

```bash
lab_down && lab_up     # 작업 폴더를 지우고 처음 상태로
```

## 4. 파일 목록

| 파일 | 쓰는 곳 |
| --- | --- |
| [setup.sql](setup.sql) | 모든 강의: 주문 100만 건·고객 1,000명 생성 |
| [conflict.py](conflict.py) | 03강 LAB 3-3: 스냅샷과 쓰기 충돌 |
| [crash.py](crash.py) | 03강 LAB 3-4: 강제 종료 후 WAL 복구 |
| [pandas_arrow.py](pandas_arrow.py) | 06강 LAB 6-1: pandas·Arrow 연동, 2.0 API 변경 |
| [브라우저 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html) | DuckDB-Wasm으로 여섯 주문의 읽기·집계·조인·정렬·쓰기·파일 처리 비교 |
| [connectors.py](connectors.py) | 08강의 `plans`, `writes`, `files`, `sqlite` 검사 |
| [env.sh](env.sh) | `lab_up`·`lab_check`·`lab_down`, 작업 폴더 변수 `DUCKDB_LAB` |
| [lab.yaml](lab.yaml) | LAB 메타데이터(버전·검증 상태·CI) |

## 5. 검증 범위

저장소 루트에서 공통 러너로 강의의 실행 대상 `sql`·`bash` 블록을 실행합니다. **예상 출력** 표시가 있는 블록은 출력까지 비교합니다. 강의마다 새 임시 폴더를 `DUCKDB_LAB`으로 잡고 `lab_up`부터 다시 하므로 학습자의 `~/duckdb-lab`은 건드리지 않습니다. 규격은 [LAB 표준](../../../foundations/lab-standard.md)입니다.

```bash
python3 scripts/lab_run.py databases/duckdb            # 전체 강의
python3 scripts/lab_run.py databases/duckdb 03         # 03 강의만
python3 scripts/lab_run.py databases/duckdb --list     # 실행 계획(건너뛰는 블록과 사유)
```

| 항목 | 결과 (2026-12-27, DuckDB 2.0.1, WSL2) |
| --- | --- |
| 00~06강과 08강 실행 대상 블록 | 74개 통과, 실패·출력 불일치 0개 |
| 대화형 CLI 진입, 03강 터미널 두 개 잠금, Quack 서버, 04강 원격 파일 등 | `skip` 사유는 `--list`로 확인 |
| 07강 파일 세대와 08강 SQLite 연결 | 러너와 별도로 실행해 통과. [브라우저 12조건과 로컬 실측 기록](validation.md) |

시간·크기 숫자(실행 시간, spill 양)는 CPU·디스크에 따라 달라집니다. 강의의 값은 4코어 환경의 예시입니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [07. 파일을 하나 더 썼더니 매출이 왜 늘었을까?](../lessons/07-objects-and-files.md)
- [08. 커넥터를 쓰면 데이터는 어디에 남을까?](../lessons/08-connectors.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
