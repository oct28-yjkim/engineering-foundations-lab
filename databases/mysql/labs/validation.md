# MySQL 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [03강 교착과 롤백](../lessons/03-locking-transactions.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py databases/mysql 03`를 실행했습니다. 기본 실행 대상 10개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639571)

**LAB 3-4**　두 세션 중 한쪽이 1213으로 롤백되고 다른 쪽이 커밋됐습니다. 최종 두 행의 n은 모두 1이었습니다.

확인일 **2026-10-04**. 실행 환경은 Windows·CPython **3.12.14**, Docker CLI 27.5.1·Compose 2.32.4-desktop.1입니다. 코드는 Python 3.10 이상을 대상으로 하지만 모든 Python minor/OS 조합에서 실행한 것은 아닙니다.

## 수행 결과

| 검사 | 결과 | 증거 범위 |
| --- | --- | --- |
| CPU `--lab all` | 4개 PASS, 일반/`-O` 각각 실행 | 논리 lookup·read view·record wait graph·commit evidence 모형 |
| `test_offline_lab.py` | 79개 PASS, 일반/`-O` 각각 실행 | 독립 기대값·경계 입력·불변성·실패 대조군 |
| `test_engine_lab.py` | 60개 PASS, 일반/`-O` 각각 실행 | Docker/MySQL subprocess의 모의 응답, SQL client 계약·대상 제한 |
| 전체 신규 테스트 | 139개 PASS, 일반/`-O` 각각 실행 | 같은 139개 테스트를 두 모드로 실행; 실제 서버 검증 아님 |
| native `--help` | PASS, subprocess 없음 | 선택 실행 인자 안내 |
| Compose `config --quiet` | PASS | 구문/설정 구조만 확인, 이미지 시작 아님 |
| 기존 OpenSearch·LLM·IaC 테스트 | 각각 139·50·82개 PASS | 기존 CPU/mock 실습 회귀 검사 |
| Markdown·내부 링크 검사 | 179문서·내부 링크 1,057개, 오류 0 | 파일/anchor 존재·code fence 짝; MySQL 7강·14 anchor 확인 |

핵심 CPU oracle은 `-O`에서 제거되지 않는 예외 기반 검사입니다. 테스트 코드에 있는 assertion과 실제 lab의 runtime 검증을 구분합니다. 독립 리뷰에서 SQL literal 정답·동일 session의 commit/rollback·신규 DB 범위, read-view watermark·version 순서·2PC 가정을 대조했습니다.

## 컴포넌트·파일 형식 보강 검증(2026-12-06)

강의마다 `### 2-1. 컴포넌트별 상세` 카드(하는 일·구조·동작·저장 형식·기본값과 제약·관측)와 파일 바이트 지도를 넣고, 실제 파일을 컨테이너에서 꺼내 읽는 LAB 13개(0-6, 1-6~1-9, 2-6~2-9, 3-6, 4-7, 5-9, 6-6)를 추가했습니다. 파일 해석은 표준 라이브러리만 쓰는 `labs/innodb_files.py`(space·page·rows·sdi·redo·dblwr·binlog)가 맡습니다. 오프셋·상수는 mysql-8.4.11 소스 헤더(`fil0types.h`·`page0types.h`·`rem0rec.h`·`fsp0types.h`·`log0constants.h`·`buf0dblwr.cc`·`binlog_event.h`)와 대조했습니다.

| 검사 | 결과 |
| --- | --- |
| `lab_down` 후 `python3 scripts/lab_run.py databases/mysql` | 블록 80개 통과, 불일치 0, 건너뜀 1(07강 정리 블록). check·down 정상, 잔여 컨테이너 0 |
| `python3 -B -m unittest discover -s labs -p 'test_*.py'` | 144개 통과(새 파서 합성 페이지·binlog 테스트 포함) |

실측으로 확인한 사실과 함정:

- 8.4.11 기본값: `innodb_change_buffering=none`, `innodb_adaptive_hash_index=OFF`. 켜고 PK 조회 4만 번이면 해시 검색 약 3.8만 번이 B-tree를 대신했습니다(2-6).
- utf8mb4 `CHAR(n)`은 가변 길이로 저장되어 레코드 앞 가변 길이 목록에 길이가 들어갑니다.
- redo 체크포인트 머리는 가장 오래된 파일이 아니라 체크포인트 LSN을 담은 파일(유휴 시 `IS_FULL=0`인 활성 파일)에 있습니다. 재활용된 `_tmp` 파일에는 옛 블록이 남아 있어서, 블록 번호가 LSN과 맞는 블록만 셉니다. 블록 수는 실행마다 달라 마스크합니다.
- doublewrite는 짝수 파일(`_0.dblwr`, 4MiB)이 flush list, 홀수 파일(`_1.dblwr`, 12MiB)이 LRU·단일 페이지 쓰기용입니다. 직전에 내린 페이지가 어느 쪽에 있는지 바이트 비교로 확인했습니다(2-8).
- `FLUSH TABLES ... FOR EXPORT` 중 다른 세션의 read view가 살아 있으면 삭제 표시 레코드가 purge되지 않고 파일에 남습니다(1-8).
- `ALTER TABLE` 뒤 SDI 페이지에는 삭제 표시된 옛 SDI 레코드가 남으므로 파서는 이를 건너뜁니다. INSTANT `ADD COLUMN` 뒤 넣은 행만 version 플래그(0x40)를 가집니다(5-9).
- relay log는 binlog와 같은 형식이지만 원본 server_id(8411)를 그대로 유지합니다. 회전(ROTATE) 이벤트와 FDE 체크섬 바이트 위치가 달라 보일 수 있어 파서가 별도로 처리합니다(6-6).
- 공식 이미지에는 `mysqlbinlog`·`innochecksum`·`ibd2sdi`가 없어서 파서가 그 역할을 대신합니다. 파서 출력을 `| head`로 자르면 BrokenPipe가 나서 SIGPIPE 기본 처리로 바꿨습니다.

## 강의 표준 재작성 검증(2026-12-06)

강의를 00~07 여덟 개로 다시 쓰고 모든 LAB 출력은 실제 실행 결과로 채웠습니다. 실행 환경은 클라우드 컨테이너(Ubuntu 24.04, Docker 29.9.3), 이미지 `mysql:8.4.11` 두 개(원본 + profile `replica` 복제본)입니다.

| 검사 | 결과 |
| --- | --- |
| `python3 scripts/lab_run.py databases/mysql` (깨끗한 상태에서 한 번에) | 통과. 강의 00~07 블록 67개, 출력 불일치 0, 건너뜀 1(강의 07의 `lab_down`, 러너가 마지막에 실행) |
| 강의별 단독 실행 2회 연속 | 8개 강의 모두 불일치 0 |
| `engine_lab.py --run-local` | `status: PASS` |
| `lab_down` 뒤 잔여 리소스 | 컨테이너·볼륨 0개(복제본 포함) |

실측으로 확인한 사실(강의 본문에 반영):

| 주제 | 관측 |
| --- | --- |
| 범위 추정 상한 | 9,840행 표에서 큰 범위 추정이 4,920(=절반)에서 멈춤. InnoDB `btr_estimate_n_rows_in_range`의 `table_n_rows / 2` 상한(mysql-8.4.11 `storage/innobase/btr/btr0cur.cc`) |
| 간격 잠금 | `id>10 AND id<20` → `X,GAP` 20, `BETWEEN 20 AND 30` → 20 `REC_NOT_GAP` + 30 `X`, 없는 값 `id=25` → 30 `X,GAP`, 인덱스 없는 조건 → 모든 레코드 + supremum |
| 1205 | 잠금 대기 시간 초과는 그 문장만 롤백, 이어서 COMMIT하면 앞 INSERT가 커밋됨 |
| PK 순서 | 2만 행 순차 PK 304 leaf page·13,631,488바이트, 무작위 PK 448 page·16,777,216바이트 |
| 반동기 복제 | 복제본 정지 시 2,000ms 시간 초과 뒤 약 2.16초 만에 커밋, 상태 OFF로 내려갔다가 재연결 뒤 ON |
| 기본값 | `innodb_log_buffer_size` 64MiB, redo 파일 32개, `replica_parallel_workers` 4 |

발견한 함정:

- 공식 이미지(8.4.11, minimal 서버 패키지)에는 `mysqlbinlog`가 없습니다. 그래서 PITR은 백업을 복제본에 복원한 뒤 `START REPLICA UNTIL SQL_BEFORE_GTIDS = '<잘못된 GTID>'`로 재생하는 방식으로 실습합니다. 잘못된 트랜잭션의 GTID는 `SHOW BINLOG EVENTS`로 찾습니다.
- 새 복제본은 entrypoint 초기화로 자기 UUID의 GTID(1-5)를 이미 갖고 있어, 덤프를 넣기 전에 `RESET BINARY LOGS AND GTIDS`를 하지 않으면 errant GTID가 됩니다.
- `mysql -e`에는 `--force`가 적용되지 않아 첫 오류에서 멈춥니다. 오류를 일부러 내는 블록은 heredoc 표준 입력으로 실행합니다.
- 러너의 기본 마스크(UUID 등)가 코스 마스크보다 먼저 적용되므로, GTID 마스크는 `<UUID>:N-M` 모양을 대상으로 씁니다. 비용·추정 행 수·`actual time`은 실행마다 달라 마스크합니다.
- 반동기 플러그인은 복제본 연결이 남아 있으면 `UNINSTALL PLUGIN`이 1883으로 실패해, 강의는 끄기(`rpl_semi_sync_source_enabled = OFF`)까지만 합니다.

## 실제 엔진 검증(2026-12-06)

클라우드 컨테이너(Ubuntu 24.04, Docker 29.9)에서 `mysql:8.4.11` 이미지로 실제 엔진을 실행했습니다.

| 검사 | 결과 |
| --- | --- |
| `python3 scripts/lab_run.py databases/mysql` | 통과. 강의 01~06의 `sql` 블록 12개, 예상 출력 비교 포함 |
| `engine_lab.py --run-local` (`lab_check` 안에서 실행) | `status: PASS`, 신규 `efl_mysql_<UUID>` DB에서 잔액 8750/6250과 제약 오류 1062/1452/3819 확인 |
| `lab_down` 뒤 잔여 리소스 | compose project의 컨테이너·볼륨 0개 |

발견한 함정: Compose healthcheck가 초기화용 임시 서버(`skip_networking=ON`)에도 성공해서, 바로 접속하면 socket 오류가 납니다. `lab_up`은 `@@skip_networking`이 0이 될 때까지 기다립니다.

아래 2026-10-04 기록의 "미검증" 항목 중 이미지 pull·컨테이너 생성·단일 세션 SQL 실행은 위 검증으로 해소됐습니다. 다중 세션 MVCC·deadlock/MDL 사건 재현·backup/PITR·replica는 위 강의 표준 재작성 검증에서 러너로 실측했습니다. crash 복구는 여전히 수동 실습 범위입니다.

## 2026-10-04 기록: 실제 엔진 미검증

Docker Linux 엔진 pipe `dockerDesktopLinuxEngine`이 없어 server에 연결할 수 없었습니다. 실제 이미지 pull·컨테이너 생성·MySQL SQL 실행은 **수행하지 않았습니다**. Docker Desktop을 자동 시작하거나 host 설정을 변경하지 않았고, DB·계정·클라우드 자원을 생성하지 않았습니다.

공식 소스 tag/commit와 경로, Docker Official Image `8.4.11` 제공 여부 및 image 정의의 Unix socket 경로는 읽기 전용으로 확인했습니다. [소스 지도](../source-reading.md)의 C++/MTR 빌드·테스트는 미수행입니다. 공식 매뉴얼의 핵심 계약은 웹 열람으로 확인했으나 자동 HEAD 링크 점검은 사이트에서 403으로 거부되어 일괄 접근성 PASS로 집계하지 않았습니다.

다중 세션 MVCC·실제 deadlock/MDL·crash 내구성·backup restore/PITR·replica/승격·보안/TLS·운영 성능은 별도 미검증입니다. 단위 테스트가 제공하는 성공 응답은 실제 MySQL이 반환한 결과가 아닙니다.

## 사용자 환경에서 엔진 검증하기

[환경·안전 경계](README.md)를 읽고 개인 로컬 Docker 대상임을 확인한 뒤 선택 실행합니다.

```text
docker compose -f databases/mysql/compose.yaml up -d --wait
python -B databases/mysql/labs/engine_lab.py --run-local
```

실제 출력의 `mode: local_engine`과 `status: PASS`, 신규 `efl_mysql_<UUID>` DB, 계정 2개·주문 4개·잔액 8750/6250 및 제약 오류 oracle을 확인합니다. image digest·서버 설정·실행 로그와 실패 stage를 새 보고서에 남깁니다. healthcheck 성공이나 mock PASS로 대신하지 않습니다.

실패했거나 timeout이 발생하면 namespace를 보존하고 서버의 실제 상태를 별도로 확인합니다. 성공해도 이 작은 단일 세션 fixture만 통과한 것이며 위의 미검증 경계가 자동으로 해소되지는 않습니다.

## 추가 실습 검증 기록

2026-12-15 · WSL2 · `run.py my`

- [08. 주문 이력의 10번은 어느 파티션에 들어갈까?](../lessons/08-objects-and-partitions.md)
- [09. 복제 대기가 끝나지 않으면 주문 조회를 어디로 보낼까?](../lessons/09-routing-and-gtid.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
