# 실습 기초 · Linux · NUMA · 하드웨어 가속

[전체 학습 지도](../STUDY_GUIDE.md) · [실습 준비](#명령은-어디에-입력하나요) · [실험 방법](experiment-method.md)

**서버 성능을 살펴보려면** [POSIX·Linux 8주](posix-linux/README.md) → [NUMA 4주](numa/README.md) → [하드웨어 가속 12주](acceleration/README.md) 순서로 읽습니다. 이미 Linux를 사용한다면 궁금한 단계에서 바로 시작하세요.

[주문 세 건](../README.md#주문은-세-건인데-고객은-몇-명일까요)을 손으로 세어 봤다면 컴퓨터에도 같은 질문을 해 볼까요? [첫 SQL 실습](systems-foundations.md)에서는 세 줄을 직접 입력하므로 예제 파일을 받을 필요가 없습니다. 화면에 나올 숫자를 먼저 예상하고 글만 읽어도 됩니다.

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

## 같은 파일을 다루는데 왜 한 서버만 느릴까요?

주문 파일을 읽는 것까지는 잘 됐는데, 백업 도중에는 조회도 느려진다고 해 봅시다. 두 서버의 차이를 한 번에 찾기 어렵다면 아래 순서로 범위를 좁혀 보세요.

1. [POSIX·Linux 운영체제 8주](posix-linux/README.md)에서 셸과 프로세스가 파일을 열고 데이터를 주고받는 과정을 관찰합니다. [Ubuntu 실습 준비](posix-linux/environment.md)에서 시작합니다.
2. [NUMA 4주](numa/README.md)에서 작업을 실행하는 CPU와 데이터가 놓인 메모리를 확인합니다. [Kubernetes 배치 사례](numa/kubernetes.md)에서는 네트워크 장치까지 함께 봅니다.
3. [인프라 하드웨어 가속 12주](acceleration/README.md)에서 Ubuntu 사용자 공간과 커널을 직접 조립합니다. 같은 서버에서 읽기·검사·전송 방식을 한 가지씩 바꾸고, 시간을 줄였는지 CPU를 절약했는지 [실제 측정값](acceleration/labs/validation.md)으로 설명합니다.

## 문서

기초가 더 필요할 때 아래에서 한 가지를 골라 보세요. AI에 관심이 있다면 [수학 진단 12문항](../ai-models/math/diagnostic.md)을 풀어 보고 [수학 보충 계획](../ai-models/math/four-week-plan.md)에서 필요한 부분을 찾을 수 있습니다.

| 문서 | 읽는 시점 | 내용 |
| --- | --- | --- |
| [데이터/시스템 기초 8주](systems-foundations.md) | DB·스트리밍·검색·인프라의 선수 지식이 부족할 때 | SQL/자료구조 → OS/I/O → 확률/측정 → 분산 기초 |
| [실험 방법](experiment-method.md) | 첫 실험 전, 성능 주장 전 재확인 | 가설 → 독립 정답 → 한 변인 → 반복/오차 → 반증 |
| [기본 LAB 규격](lab-contract.md) | 제품 코스의 기본 LAB을 시작할 때 | 정상 기능 → 원리 → 관측 → 제약 → 사건 진단·복구 |
| [연구 읽기와 작은 엔진 구현](research-reading.md) | DB·Kafka 트랙 중후반 | 논문·설계 제안을 제품 보장과 구분해 재현 |

## 교재를 쓰거나 고칠 때

| 문서 | 읽는 시점 | 내용 |
| --- | --- | --- |
| [LAB 표준](lab-standard.md) | LAB을 만들거나 고칠 때 | `lab.yaml`, `lab_up`·`lab_down`·`lab_check`, 블록 마커, 공통 러너, CI |
| [LAB 운영 방침](lab-operations.md) | LAB을 추가·검증·폐기할 때 | 추가 기준, 검증 주기, 버전 고정, 깨진 LAB 처리, 폐기 절차 |
| [강의 표준](lesson-standard.md) | 강의를 쓰거나 고칠 때 | 5요소(개념·컴포넌트·흐름·제약·물리/논리 구조)와 딥다이브 순서, LAB 문서·용어 사전 형식 |
| [용어 표준](terminology.md) | 용어를 처음 쓸 때, 표기가 헷갈릴 때 | 한글 우선·첫 등장 1회 영문 병기 원칙과 통일안 |
| [다이어그램 표준](diagram-standard.md) | 그림을 그릴 때 | mermaid 유형별 템플릿, 물리/논리 구분, 캡션·색·범례 |

## 양식

| 양식 | 쓰는 곳 |
| --- | --- |
| [운영 실습·트러블슈팅 보고서](templates/incident-report.md) | 모든 제품의 운영 LAB |
| [실험 보고서](templates/experiment-report.md) | 성능·정확성 실험 |
| [설계 결정 기록](templates/design-review.md) | 설계 선택과 대안 비교 |
| [장애 실험 기록](templates/incident-review.md) | 장애 주입·복구 실험 |

## 다음으로

- [전체 학습 지도](../STUDY_GUIDE.md)에서 코스를 고릅니다.
- [운영 지도](../operations/README.md)에서 제품별 관측·진단 시작점을 확인합니다.
- 여러 코스를 마친 뒤에는 [통합 연구](../capstones/README.md)로 넘어갑니다.
