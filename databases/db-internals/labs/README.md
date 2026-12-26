# DB 내부 구조 LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 테이블의 키가 분리된 자료를 어떻게 연결하고 저장 구조가 검색을 어떻게 바꾸는지 배웁니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 가수와 앨범을 연결한 결과에서 여러 번 나온 가수와 빠진 가수를 찾고 실행 계획을 읽어 보세요. SQLite와 교육용 모형을 사용합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

원 과정 CMU 15-445의 교육용 DBMS **BusTub**(C++)이 다루는 개념을 python3 표준 라이브러리만으로 축소해 옮겼습니다. 설치·Docker·클라우드가 필요 없어 **비용 0원**이고, 각 명령은 1초 안에 끝납니다. 출력은 결정적(난수 시드 고정)이라 문서의 예상 출력과 그대로 비교할 수 있습니다.

## 준비

```bash
cd engineering-foundations-lab
source databases/db-internals/labs/env.sh   # dbi 함수 정의
dbi list
```

## 파일

| 파일 | 내용 |
| --- | --- |
| `env.sh` | `dbi` 함수와 표준 함수 `lab_up`·`lab_check`·`lab_down`(Ubuntu·Amazon Linux 공용) |
| `dbi.py` | 명령 진입점. 옵션은 `dbi <명령> --help` |
| `minidb/storage.py` | 슬롯 페이지, 튜플 레이아웃, 블룸 필터, LSM |
| `minidb/buffer.py` | LRU, CLOCK, LRU-2, ARC 축약판, 순차 범람 |
| `minidb/layout.py` | NSM·DSM 읽기량, 열 압축 |
| `minidb/hashing.py` | 선형 탐사, 로빈 후드, 쿠쿠, 확장 해싱, 선형 해싱 |
| `minidb/btree.py` | B+트리 삽입·분할·검색·범위, 래치 크래빙 추적 |
| `minidb/execution.py` | 외부 정렬, 조인 비용·실행, 처리 모델 |
| `minidb/optimizer.py` | 히스토그램, 독립 가정, Selinger 동적 계획법 |
| `minidb/txn.py` | 선행 그래프, 2PL 교착 탐지·예방, OCC, MVCC 쓰기 치우침 |
| `minidb/recovery.py` | ARIES 3단계, steal/force, 그룹 커밋 |
| `minidb/distributed.py` | hash mod N·일관 해싱·랑데부, 2PC, 과반, 분산 조인 |
| `minidb/sqldemo.py` | sqlite3로 관계 대수·SQL |
| `lab.yaml` | LAB 메타데이터(검증 상태·비용·CI). 강의 검증은 저장소 루트에서 `python3 scripts/lab_run.py databases/db-internals` |

## 명령과 강의

| 강의 | 명령 |
| --- | --- |
| 01 관계 모델과 SQL | `sql` |
| 02 디스크 저장소 | `page`, `tuple`, `lsm` |
| 03 버퍼 풀 | `buffer`, `flood` |
| 04 저장 모델과 압축 | `nsm`, `compress` |
| 05 해시 테이블 | `probe`, `extendible`, `linear` |
| 06 B+트리와 인덱스 | `btree`, `fanout` |
| 07 인덱스 동시성 | `crab` |
| 08 정렬과 집계 | `sort` |
| 09 조인 알고리즘 | `joincost`, `join` |
| 10 쿼리 실행 | `model` |
| 11 쿼리 최적화 | `hist`, `indep`, `selinger` |
| 12 동시성 제어와 2PL | `serial`, `2pl` |
| 13 낙관적 제어와 MVCC | `occ`, `mvcc` |
| 14 로깅과 복구 | `aries`, `policy` |
| 15 분산 데이터베이스 | `partition`, `2pc`, `quorum`, `djoin` |

## BusTub 프로젝트와의 관계

| BusTub 프로젝트 | 이 LAB에서 대응하는 것 | 빠진 것 |
| --- | --- | --- |
| P1 버퍼 풀 관리자(ARC 교체, 디스크 스케줄러) | `buffer`, `flood` | 실제 페이지 I/O, 스레드 안전성, 비동기 디스크 스케줄러 |
| P2 B+트리 인덱스 | `btree`, `crab` | 삭제·병합, 실제 latch, 반복자 |
| P3 쿼리 실행 | `join`, `model`, `sort` | SQL 바인딩, 옵티마이저 규칙, 실행기 구현 |
| P4 동시성 제어 | `serial`, `2pl`, `occ`, `mvcc` | 실제 MVCC 저장소, 워터마크, GC |

C++로 직접 구현해 보려면 [BusTub 저장소](https://github.com/cmu-db/bustub)를 받아 과정 홈페이지의 프로젝트 설명을 따르세요. 공개 저장소에는 과제 뼈대만 있고 채점기는 CMU 학생용입니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [16. 사본이 네 개씩인데 왜 두 서버만 가득 찰까?](../lessons/16-placement-and-failure.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
