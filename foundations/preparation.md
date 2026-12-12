# 실습 준비

[학습 가이드](README.md) · [명령 입력](#명령은-어디에-입력하나요) · [실습 파일 받기](#강의에-나온-파일은-어디에-있나요)

실습할 과정을 정했다면 먼저 [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에서 필요한 도구를 확인하세요. 강의에 파일 경로가 나온다면 [교재를 내려받고 작업 폴더로 이동](#강의에-나온-파일은-어디에-있나요)합니다.

아래에서는 DuckDB를 예로 들어 명령을 입력하는 곳과 실습 파일을 찾는 법을 익힙니다. 다른 과정을 듣는다면 DuckDB 설치는 건너뛰고 해당 과정의 환경 안내를 따르세요.

## 명령은 어디에 입력하나요?

실습 글에는 두 종류의 입력창이 자주 나옵니다. 터미널을 열면 먼저 명령을 해석하는 프로그램인 셸이 기다립니다. 이곳에서 데이터베이스를 실행하면 같은 창에서 입력을 받는 프로그램이 바뀝니다.

| 글에서 보이는 예 | 입력할 곳 |
| --- | --- |
| `cd`, `pwd`, `source`, `python3` | 터미널의 Bash 셸 |
| `SELECT`, `WITH` | DuckDB 또는 PostgreSQL 같은 데이터베이스의 SQL 입력창 |
| ‘예상 출력’ 아래의 표와 숫자 | 직접 입력한 명령의 결과와 비교할 부분 |

[DuckDB 설치 안내의 1절](../databases/duckdb/labs/README.md)에서 내 운영체제에 해당하는 명령을 골라 설치합니다. 아래 예시는 Ubuntu의 Bash 기준입니다. Windows에서는 WSL2에 설치한 Ubuntu 터미널을 사용하세요.

터미널에 `duckdb`를 입력하고 엔터를 누릅니다. DuckDB가 열리면 `SELECT 1 + 2;`를 입력해 보세요. 표에 **3**이 보이면 [주문 세 건을 세는 SQL](systems-foundations.md)도 여기서 실행할 수 있습니다. SQL을 다 썼는데 다음 줄에서 계속 입력을 기다린다면 맨 끝에 `;`를 붙였는지 확인하세요. DuckDB에서 `.quit`을 한 줄로 입력하면 Bash로 돌아옵니다.

## 강의에 나온 파일은 어디에 있나요?

이제 주문 100만 건을 다뤄 보고 싶습니다. 이번에는 직접 입력하기 어려우니 교재에 들어 있는 데이터 생성 파일을 씁니다. Git이 설치된 Bash에서 아래 명령으로 교재와 실습 파일을 한 번만 내려받으세요. **이미 받았다면 이 명령은 건너뜁니다.**

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
```

다음은 새 터미널을 열 때마다 작업할 폴더로 이동하는 방법입니다. 이미 다른 위치에 받았다면 첫 줄의 경로를 실제 폴더에 맞춥니다.

```bash
cd ~/engineering-foundations-lab
pwd
ls README.md STUDY_GUIDE.md databases/duckdb/labs/env.sh
```

`pwd`는 지금 있는 폴더를 보여 줍니다. `ls`로 위 파일 세 개를 모두 찾았다면 강의에서 말하는 **저장소 루트**에 도착했습니다. `No such file or directory`가 나오면 먼저 `pwd` 결과를 확인하세요. 이미 `databases` 안으로 들어간 상태라면 같은 경로를 한 번 더 찾아서 생기는 문제일 수 있습니다.

여기서 [DuckDB 실습 준비 3절](../databases/duckdb/labs/README.md)의 `source databases/duckdb/labs/env.sh`부터 이어갑니다. `source`는 현재 셸에 실습용 명령을 불러옵니다. 새 창에서 `lab_up`을 찾을 수 없다고 하면 그 창에서도 같은 폴더로 이동해 `source`부터 다시 실행합니다. `OK: orders 1000000행`이 보이면 [첫 집계 실습](../databases/duckdb/lessons/00-overview-first-query.md)으로 넘어갑니다.

## 실행 결과는 어떻게 비교하나요?

같은 입력으로 두 번 실행해서 결과가 같은지 먼저 확인합니다. 속도를 비교한다면 [실험 방법](experiment-method.md)을 읽고, 바꾼 조건과 측정값을 [실험 보고서](templates/experiment-report.md)에 적어 보세요.
