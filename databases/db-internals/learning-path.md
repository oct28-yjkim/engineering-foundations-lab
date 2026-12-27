# DB 내부 구조 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 같은 행을 읽는 두 거래가 서로 다른 값을 보는 이유는?

**Why can two readers see different values in the same row?**

**해설 / Reading**　기초 / Basic

재고가 5개일 때 첫 거래가 일관된 읽기 기준 시점인 스냅샷을 잡았습니다. 다른 거래가 재고를 4개로 바꾸고 확정해도 첫 거래가 같은 스냅샷을 쓰면 5개를 봅니다.

A transaction takes a snapshot when stock is five. Another transaction commits a change to four. A reader using the original snapshot still sees five.

문장마다 새 스냅샷을 받는 조건이라면 두 번째 조회는 4개를 볼 수 있습니다. 두 요청의 실행 순서와 읽기 기준 시점은 별도 정보입니다.

With a fresh snapshot per statement, the second query can see four. Track when each read gets its snapshot, as well as when each write commits.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

동시 실행 순서를 바꾸고 보이는 버전과 충돌 지점을 예측한다.

Reorder reads and writes. Predict visible versions and conflicts.

[과제 자료 / Exercise material](lessons/13-occ-mvcc.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

강의는 DBMS를 아래층부터 쌓는 원 과정 순서를 그대로 따릅니다. 뒤 강의가 앞 강의 개념(페이지, 버퍼 풀, latch, 해시 테이블)을 계속 다시 쓰므로 01부터 순서대로 읽는 것을 권합니다.

**그림 R-1a. 논리 구조: SQL에서 저장과 검색까지**

```mermaid
flowchart TB
    A["01 · 관계 모델과 SQL"] -->|"저장 위치"| B["02~04 · 저장소와 버퍼 풀<br/>저장 모델과 압축"]
    B -->|"검색 방법"| C["05~07 · 해시와 B+트리<br/>인덱스 동시성"]
```

**그림 R-1b. 논리 구조: 쿼리 실행에서 장애 복구와 분산까지**

```mermaid
flowchart TB
    D["08~11 · 정렬과 집계, 조인<br/>실행과 최적화"] -->|"동시 접근 처리"| E["12~13 · 2PL, OCC, MVCC"]
    E -->|"장애 대응"| F["14 · 로깅과 복구"]
    F -->|"여러 서버로 확장"| G["15 · 분산"]
```

| 묶음 | 강의 | 질문 |
| --- | --- | --- |
| 저장 | 02~04 | 데이터는 디스크와 메모리에 어떻게 놓이나 |
| 접근 방법 | 05~07 | 원하는 튜플을 어떻게 빨리 찾나, 여러 스레드가 동시에 |
| 실행 | 08~11 | 쿼리는 어떤 알고리즘으로, 어떤 순서로 실행되나 |
| 트랜잭션 | 12~14 | 동시에 실행해도, 크래시가 나도 어떻게 옳게 |
| 분산 | 15 | 여러 노드로 나누면 무엇이 더 어려워지나 |

각 강의 문서의 구성:

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결(다이어그램) |
| 3 | 동작 흐름 | 한 요청이 처리되는 순서(시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 설계 선택과 강의 포인트 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 문제 해결 | 증상별 원인과 처방 |
| 8 | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비 (한 번만)

python3(3.9 이상)만 있으면 됩니다. 설치할 패키지, Docker, 클라우드 계정이 필요 없어 **비용은 0원**입니다.

```bash
python3 --version
# Ubuntu: sudo apt-get install -y python3
# Amazon Linux 2023: sudo dnf install -y python3
cd engineering-foundations-lab
source databases/db-internals/labs/env.sh
dbi list
```

## 3. 강의마다 할 일

1. 원 강의 영상(문서 상단 링크)을 1.25~1.5배속으로 보거나, 시간이 없으면 문서만 읽습니다.
2. LAB 명령을 그대로 실행하고 출력이 문서와 같은지 봅니다. 옵션을 바꿔 다시 실행해 봅니다.
3. 확인 문제를 답을 펼치기 전에 말로 설명해 봅니다.
4. [대응표](mapping.md)에서 같은 개념이 PostgreSQL·MySQL에서 어디에 있는지 찾아 해당 코스 LAB으로 실제 엔진에서 확인합니다.

## 4. 시간 계획

| 주 | 강의 | 시간(영상 + 문서 + LAB) |
| --- | --- | --- |
| 1 | 01~02 | 약 6시간 |
| 2 | 03~04 | 약 5시간 |
| 3 | 05~07 | 약 7시간 |
| 4 | 08~10 | 약 7시간 |
| 5 | 11 | 약 5시간 |
| 6 | 12~13 | 약 7시간 |
| 7 | 14~15 | 약 7시간 |

총 7주, 약 44시간. 원 과정의 BusTub 프로젝트(C++)까지 하려면 [BusTub 저장소](https://github.com/cmu-db/bustub)와 과정 홈페이지의 프로젝트 설명을 따라 주당 10시간 이상을 더 잡으세요.

## 5. 문서를 검증하는 법

강의 문서의 모든 bash 코드 블록은 저장소 공통 러너로 한 번에 실행하고, **예상 출력** 블록과 실제 출력을 비교합니다. 형식은 [LAB 표준](../../foundations/lab-standard.md)을 따릅니다.

```bash
python3 scripts/lab_run.py databases/db-internals            # 전체 강의 실행 + 예상 출력 비교
python3 scripts/lab_run.py databases/db-internals 03         # 03 강의만
python3 scripts/lab_run.py databases/db-internals --list     # 실행하지 않고 계획만
```

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [16. 사본이 네 개씩인데 왜 두 서버만 가득 찰까?](lessons/16-placement-and-failure.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
