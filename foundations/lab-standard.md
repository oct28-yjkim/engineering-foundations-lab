# LAB 표준 — 디렉터리·lab.yaml·환경 함수·블록 마커·러너

[전체 지도](../STUDY_GUIDE.md) › [기술 글쓰기](README.md) › LAB 표준

모든 코스의 LAB은 같은 모양을 따릅니다. 코스마다 `labs/lab.yaml` 하나에 실행 환경·비용·검증 상태를 적고, `labs/env.sh`의 `lab_up`·`lab_down`·`lab_check` 세 함수로 환경을 다루며, 강의 안의 명령 블록은 공통 러너 `scripts/lab_run.py`가 실행해 예상 출력과 비교합니다. 사이트의 [LAB 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)과 코스 README 위 배지는 이 파일들에서 자동으로 만들어집니다.

LAB 내용(무엇을 확인하고 어떻게 진단하는가)은 [기본 LAB 규격](lab-contract.md)이, 추가·검증 주기·폐기 같은 관리 규칙은 [LAB 운영 방침](lab-operations.md)이 정합니다.

### Skydive 실습 안내 작성하기

[Connect 01의 LAB](../managed-cloud/connect/lessons/01-call.md)처럼 강의의 실습 절 바로 아래에 `<details class="skydive" markdown="1">` 안내를 한 번 둡니다. 독립 실습 문서는 제목 다음에, `basics.md`는 각 `local-` 예제 제목 다음에 둡니다. 과거 검증 기록에서는 기록을 읽는 목표와 재현 범위를 설명합니다.

- 첫 문단은 **실습 목표** 또는 **읽기 목표**로 시작합니다. 입력 조건과 관찰할 값을 구체적으로 적습니다.
- 번호 목록에는 **Skydive에 요청**, **직접 실습** 또는 **기록 대조**, **결과 확인**을 차례로 씁니다. 사이트는 첫 문단과 첫 요청을 선택한 소제목과 함께 복사합니다. 실제 명령과 예상 출력 블록은 안내 밖에 둡니다.
- 강의에는 결과를 설명할 질문을 붙입니다. [사용법](preparation.md#skydive) 링크와 함께 실행기 계획을 표시할 때는 명령을 고칠 때마다 `--list`로 다시 확인합니다.

## 1. 디렉터리

~~~text
<카테고리>/<코스>/
  lessons/NN-*.md        # LAB 명령 블록은 강의 본문 안에 둡니다
  labs/
    lab.yaml             # 필수: 메타데이터
    env.sh               # 실행형 코스 필수: lab_up / lab_down / lab_check + 코스 단축 함수
    compose.yaml         # 서버가 필요하면
    fixtures/ scripts/   # 데이터·보조 스크립트
    validation.md        # 사람이 쓰는 검증 메모(무엇을 어디서 돌렸나)
scripts/lab_run.py       # 공통 러너
scripts/lab_lint.py      # 정적 검사
scripts/lab_init.py      # lab.yaml 초안 생성
scripts/lab/schema.json  # lab.yaml 스키마
~~~

`labs/` 폴더가 있는 `<카테고리>/<코스>`는 모두 `lab.yaml`이 있어야 합니다(정적 검사가 확인). 새 코스는 `python3 scripts/lab_init.py <코스> --write`로 초안을 만든 뒤 고칩니다.

## 2. lab.yaml

~~~yaml
schema: 1
title: "PostgreSQL"
lifecycle: beta            # draft | beta | stable | deprecated | retired
runtime: compose           # none | cli | python | docker | compose | kind | vm | cloud
platforms: [ubuntu-24.04, al2023]      # 실제로 돌려 본 것
requires: [bash, docker, curl, jq]
versions:                  # compose 밖 도구만(CLI·pip·바이너리)
  psql: "18.7"
cost:
  tier: free               # free | api | cloud | gpu
  estimate: "$0"
  notes: ""
duration: {setup: 5m, lesson: 20m}
entry:                     # labs/env.sh의 함수 이름
  up: "lab_up"
  down: "lab_down"
  check: "lab_check"
runner:                    # 공통 러너 설정(기본값이면 생략)
  env: "labs/env.sh"
  cwd: "repo"              # repo | course | tmp
  lessons: "lessons/[0-9]*.md"
  before_lesson: "..."     # 강의마다 먼저 실행할 명령
  langs: {sql: "pg -v ON_ERROR_STOP=1"}   # bash 외 언어 블록을 받을 명령(stdin)
  only: [sql]              # 이 언어만 실행
  timeout: 900             # 강의 하나의 제한 시간(초)
  fail_patterns: ["ERROR:"]
  masks: [{pattern: "pid \\d+", replace: "pid <N>"}]
checks:
  setup: ["pip install -q duckdb-cli==2.0.1"]   # CI가 실행 전에 돌리는 준비
  unit: ["python3 -B -m unittest discover -s labs -p 'test_*.py'"]
ci: smoke                  # none | smoke | full | manual
status:
  level: normal-verified   # design | record-analysis | normal-verified | incident-reproduced | recovery-verified
  verified_at: 2026-12-06
  verified_on: "Ubuntu 24.04, Docker 29"
  verified_by: manual      # ci | manual
  review_by: 2027-06-04
  evidence: "labs/validation.md"
  notes: "06 강의 복제 LAB은 미실행"
lessons:                   # 강의별로 코스 값과 다를 때만
  "06": {cost: {tier: api}, status: {level: design}}
~~~

| 필드 | 뜻 | 주의 |
| --- | --- | --- |
| `lifecycle` | 콘텐츠 성숙도 | `stable`은 [추가 기준](lab-operations.md#1-신규-lab-추가-기준)을 모두 만족할 때만 |
| `runtime` | 실행에 필요한 것 | `cli`는 DuckDB·Terraform처럼 로컬 바이너리 하나 |
| `status.level` | 증거 수준 | [기본 LAB 규격](lab-contract.md)의 진행 상태 5단계 그대로. 실제로 돌리지 않았으면 `design` |
| `cost.tier` | 비용이 생기는 곳 | 강의 하나만 유료면 `lessons`로 그 강의만 표시 |
| `ci` | CI가 강의를 실행하는 수준 | `none`이어도 `checks.unit`은 모든 PR에서 실행 |
| `versions` | compose 밖 도구 버전 | compose 이미지 태그는 자동으로 읽으므로 적으면 오류 |
| `review_by` | 다음 검토 기한 | 지나면 사이트에 "검토 기한 지남" 배지 |

"이 LAB은 실제로 실행하지 않았다" 같은 상태 설명은 강의 본문에 쓰지 않고 `status`에 적습니다. 사이트 배지가 대신 보여 줍니다.

## 3. 환경 함수 (labs/env.sh)

| 함수 | 하는 일 | 지킬 것 |
| --- | --- | --- |
| `lab_up` | 환경 기동, 준비될 때까지 대기 | 두 번 불러도 안전. 준비 전에는 반환하지 않음 |
| `lab_down` | 만든 것 전부 삭제 | 컨테이너·볼륨·네트워크·kind 클러스터·클라우드 리소스. 끝나면 남은 것이 없음을 출력 |
| `lab_check` | 정상 기능 한 묶음 확인. full 모드에서는 강의가 끝난 뒤 실행되므로, 마지막 강의가 환경을 내렸으면 `lab_up`부터 다시 합니다 | 통과 exit 0, 실패면 `FAIL: 이유` 한 줄과 exit 1 |

- 기존 단축 함수(`pg`, `chq`, `bt`, `chat` 등)는 그대로 씁니다. `pg_up`·`ll_up` 같은 옛 이름은 `lab_up`을 부르는 별칭으로 남깁니다.
- 만드는 리소스에는 표식을 붙여 `lab_down`이 표식으로 지우게 합니다. Docker는 compose 프로젝트 이름이나 `--label efl.course=<코스>`, 클라우드는 태그·프로젝트·리소스 그룹입니다.
- 스크립트는 bash이며 Ubuntu와 Amazon Linux 2023에서 같게 동작해야 합니다. `curl --noproxy '*'`, `jq`, 실행 ID는 `$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')`를 씁니다.

## 4. 강의 블록 마커

마커는 코드 블록 바로 위에 두는 HTML 주석입니다. 사이트에는 보이지 않습니다. 여러 개는 한 주석에 같이 씁니다(`<!-- lab: allow-fail paid tier=api -->`).

| 마커 | 뜻 |
| --- | --- |
| `<!-- lab: skip reason="다른 터미널" -->` | 러너가 건너뜀. 사유를 반드시 적음 |
| `<!-- lab: allow-fail -->` | 실행하되 종료 코드를 보지 않음(일부 명령이 의도적으로 실패하는 블록) |
| `<!-- lab: expect-fail -->` | 실패해야 통과(일부러 내는 오류) |
| `<!-- lab: paid tier=api -->` | 비용 발생(`api`·`cloud`·`gpu`). `--include-paid`일 때만 실행, CI는 항상 제외 |
| `<!-- lab: expect -->` | 바로 아래 `text` 블록을 바로 앞 명령 블록의 출력과 비교 |
| `<!-- lab: expect match=exact -->` | 비교 방식 지정: `contains`(기본), `exact`, `regex`, `lines` |

예상 출력 블록은 이렇게 씁니다.

~~~markdown
```bash
chq "SELECT count() FROM orders"
```

<!-- lab: expect -->
```text
100000
```
~~~

- **contains(기본):** 예상 출력의 줄마다, 실제 출력에서 그 문자열을 포함한 줄이 같은 순서로 나와야 합니다. 공백 개수 차이는 무시합니다. 줄 하나를 `...`로 쓰면 "여러 줄 생략"입니다.
- **exact:** 전체가 같아야 합니다. **regex:** 줄마다 정규식. **lines:** 순서 무시, 줄 집합이 같아야 합니다.
- 비교 전에 시각(`<TIME>`), 날짜(`<DATE>`), UUID(`<UUID>`), 16자 이상 16진수(`<HEX>`), `12ms` 같은 시간 값(`<DUR>`)을 가립니다. 예상 출력에도 이 표식을 그대로 쓸 수 있습니다. 코스 고유 값은 `runner.masks`로 추가합니다.
- 실행 환경마다 다른 값도 자동으로 가립니다: 리포 경로(`<REPO>`), 임시 작업 폴더(`<TMP>`), 홈 폴더(`<HOME>`), `사용자@호스트`(`<USER>@<HOST>`). `--fill`도 이 표식으로 써 넣으므로 강의에 로컬 절대경로가 남지 않습니다. 코스 `masks`가 먼저 적용되고 남은 경로에 이 표식이 붙습니다.
- 기본 표식이 코스 값을 잘못 가리면(예: 22자 ID가 `<HEX>`로) `runner.builtin_masks`로 끕니다. `false`는 전부 끄고, `[TIME, DATE]`처럼 이름을 주면 그것만 켭니다.
- 같은 코스를 동시에 두 번 실행하면 뒤의 실행은 앞의 실행이 끝날 때까지 기다립니다(컨테이너 이름·포트 충돌 방지).
- 병렬 작업처럼 줄 순서가 실행마다 바뀌는 출력은 `<!-- lab: expect match=lines -->`로 순서를 무시합니다.
- 화면 라벨은 둘만 씁니다. 러너가 비교하는 블록 위에는 **예상 출력**, 비교하지 않는 설명용 출력 위에는 **출력 예시**입니다.
- 손으로 쓰지 않습니다. 마커만 달고 `--fill`로 실측값을 채운 뒤, 매번 바뀌는 부분만 `...`이나 표식으로 고칩니다.

옛 마커(`<!-- check: skip|error -->`, 블록 아래 `<!-- run: skip -->`)는 전환 기간에만 읽고 경고를 냅니다.

## 5. 공통 러너 scripts/lab_run.py

| 명령(저장소 루트) | 하는 일 |
| --- | --- |
| `python3 scripts/lab_run.py databases/duckdb` | `entry.up` → 모든 강의 블록 실행·비교 → `entry.check` → `entry.down` |
| `python3 scripts/lab_run.py databases/duckdb 03 05` | 해당 번호 강의만 |
| `python3 scripts/lab_run.py databases/duckdb --list` | 실행하지 않고 블록별 계획만 |
| `python3 scripts/lab_run.py databases/duckdb --fill 03` | 03 강의의 예상 출력 블록을 실측 출력으로 갱신 |
| `python3 scripts/lab_run.py databases/postgresql --mode smoke` | `lab_up` → `lab_check` → `lab_down` (up이 실패하면 check는 건너뛰고 down만 실행) |
| `python3 scripts/lab_run.py --all --mode unit` | 모든 코스의 `checks.unit` |

- 강의 하나를 bash 하나로 실행합니다. 앞 블록에서 만든 변수와 `cd`가 뒤 블록에 이어집니다. 학습자가 터미널 하나에서 차례로 붙여 넣는 것과 같습니다.
- 블록 실패 판정: 블록 마지막 명령의 종료 코드가 0이 아니거나, 출력에 `Traceback`·`command not found`·`syntax error near`(+ `runner.fail_patterns`)가 있으면 실패입니다.
- 표준 입력은 비어 있으므로 대화형 명령(인자 없는 `psql`, `duckdb`)은 바로 끝납니다. 대화형으로 따라 하는 블록에는 `skip`을 답니다.
- 로그는 `/tmp/lab-run/<코스>/<강의>.log`, `--json 파일`로 결과를 남깁니다. 셸에는 `REPO`, `COURSE`, `LAB_TMP` 변수가 있습니다.

## 6. CI

`.github/workflows/labs.yml`이 세 단계로 실행합니다.

| 단계 | 언제 | 대상 | 하는 일 |
| --- | --- | --- | --- |
| 정적 검사 | 모든 PR·main 푸시 | 전 코스 | `lab_lint.py`, 도구 단위 테스트, 모든 `checks.unit` |
| 코스 실행 | 코스 폴더가 바뀐 PR | `ci`가 `smoke`·`full`인 바뀐 코스 | `smoke`는 up→check→down, `full`은 전체 강의 |
| 주간 실행 | 매주 월요일 03:00(KST) | `ci`가 `smoke`·`full`인 전 코스 | 전체 강의 실행, 결과를 사이트 배지에 반영, 실패하면 `lab-broken` 이슈 |

매달 1일에는 검토 기한이 지난 코스 목록을 이슈 하나로 엽니다. 정적 검사는 `lab_lint.py --strict`로 돌아서 경고(옛 마커, 메이저·마이너만 고정한 이미지 태그, `entry.down` 없음 등)도 PR을 실패시킵니다(2026-12-06 전 코스 전환 완료 후 켬).

## 7. 새 코스 체크리스트

1. `python3 scripts/lab_init.py <코스> --write`로 `lab.yaml` 초안을 만들고 `status`·`cost`·`platforms`를 고칩니다.
2. `labs/env.sh`에 `lab_up`·`lab_down`·`lab_check`를 만듭니다.
3. 강의의 대화형·다른 터미널·유료 블록에 마커를 답니다.
4. 확인할 출력 아래에 `<!-- lab: expect -->` + 빈 `text` 블록을 두고 `--fill`로 채웁니다.
5. `python3 scripts/lab_run.py <코스>`가 통과하면 `status`를 올리고 `ci`를 `smoke`나 `full`로 바꿉니다.
6. `python3 scripts/lab_lint.py`와 `python3 scripts/check_links.py`를 통과시킵니다.
7. `STUDY_GUIDE.md`에서 해당 카테고리의 표에 코스를 추가합니다. 첫 칸의 링크 이름과 행 순서가 2차 메뉴에 쓰입니다. 링크는 `카테고리/코스/문서.md`를 가리키고, 학교·강좌 번호나 기간은 링크 바깥에 적습니다.
