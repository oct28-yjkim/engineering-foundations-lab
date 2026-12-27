# MySQL — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 주문 네 건을 더해 놓고 왜 셋으로 나눌까?

**Why divide four orders by three?**

**해설 / Reading**　기초 / Basic

결제액이 1만 원, 미확인, 0원, 2만 원입니다. 전액 쿠폰을 쓴 손님은 0원을 결제했습니다. 아직 응답이 없는 손님의 결제액은 알 수 없습니다.

Four orders have amounts of ₩10,000, unknown, ₩0 and ₩20,000. A full discount is a known zero. A pending payment is still unknown.

미확인 값을 NULL로 두면 AVG는 확인된 세 건을 사용합니다. 합계 3만 원을 3으로 나눈 평균은 1만 원입니다. 미확인을 0으로 채우면 같은 합계를 4로 나눠 7,500원이 됩니다.

With NULL for the pending amount, AVG uses three orders. The average is ₩10,000. Replacing NULL with zero changes the denominator to four and the average to ₩7,500.

나중에 3만 원이 확인되면 평균은 1만 5천 원입니다. 첫 보고서에 ‘4건 중 금액이 확인된 3건의 평균’이라고 쓰면 어떤 값이 달라졌는지 알 수 있습니다.

If the last payment is ₩30,000, the average becomes ₩15,000. Label the first figure “average for the three confirmed payments out of four.”

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

미확인 금액 하나를 0으로 바꿔 평균과 집계 건수를 비교해 보세요.

Replace one unknown amount with zero. Compare the average and the count.

[과제 자료 / Exercise material](lessons/00-overview-first-query.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

MySQL 서버가 SQL을 해석하고 실행 계획을 만들면 InnoDB가 인덱스·버퍼·트랜잭션을 처리합니다. clustered index에 저장된 행, undo로 읽는 과거 버전, redo와 binlog의 복구 책임을 순서대로 연결합니다. PostgreSQL과 같은 isolation 이름이어도 결과를 새로 검산합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. engine_lab의 합성 SQL 정답을 확보한 뒤 다중 세션 실습으로 넘어갑니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 00 | 개요: 서버 계층과 InnoDB, 데이터 디렉터리 파일, NULL·콜레이션 | [설명 0](lessons/00-overview-first-query.md) | 서버 신분증·파일·stage 확인 — [LAB 0-1~0-5](lessons/00-overview-first-query.md#5-lab) | 파일별 역할, UPDATE 한 줄의 stage 순서 | 제공 코드(실측) |
| 01 | 저장 구조: 클러스터형·보조 인덱스, 페이지 분할 | [설명 1](lessons/01-foundations-storage.md) | 순차 vs 무작위 PK 페이지 수, 커버링 — [LAB 1-1~1-5](lessons/01-foundations-storage.md#5-lab) | 보조 인덱스 필드 수, 리프 304 vs 448 | 제공 코드(실측) |
| 02 | 버퍼 풀·redo·MVCC: 커밋과 페이지 쓰기, 읽기 뷰를 나누어 본다 | [설명 2](lessons/02-buffer-redo-mvcc.md) | LSN·체크포인트, RR/RC 시간표 — [LAB 2-1~2-5](lessons/02-buffer-redo-mvcc.md#5-lab) | 시점별 보이는 값, history list | 제공 코드(실측) |
| 03 | 잠금·트랜잭션: 갭 잠금·교착·write skew | [설명 3](lessons/03-locking-transactions.md) | 조건별 잠금 범위, 1205·1213, write skew 수정 — [LAB 3-1~3-5](lessons/03-locking-transactions.md#5-lab) | `data_locks` 표, 최종 불변식 | 제공 코드(실측) |
| 04 | 옵티마이저·실행: 분포와 인덱스가 계획을 바꾼다 | [설명 4](lessons/04-optimizer-execution.md) | 편중 추정, 히스토그램, 키셋 — [LAB 4-1~4-6](lessons/04-optimizer-execution.md#5-lab) | 추정 vs 실측 행 수, `Handler_read_*` | 제공 코드(실측) |
| 05 | DDL·복구: MDL 줄서기와 시점 복구는 별도 관문이다 | [설명 5](lessons/05-maintenance-recovery.md) | MDL 재현, 덤프 + binlog로 두 번째 서버에 PITR — [LAB 5-1~5-8](lessons/05-maintenance-recovery.md#5-lab) | 복원본 잔액 95/110·원장 r1,r2 | 제공 코드(실측, 두 번째 서버) |
| 06 | binlog·GTID·복제: 수신·적용·읽기는 다른 시점이다 | [설명 6](lessons/06-binlog-replication.md) | 실제 복제본, 지연 읽기, errant GTID, 반동기 후퇴 — [LAB 6-1~6-5](lessons/06-binlog-replication.md#5-lab) | 수신됨 1·적용됨 0, 반동기 OFF 전환 | 제공 코드(실측, 두 번째 서버) |
| 07 | 운영·보안: 원인 세션을 찾고 최소 권한을 시험한다 | [설명 7](lessons/07-production-research.md) | 다이제스트, 슬로 로그, KILL, 역할 — [LAB 7-1~7-4](lessons/07-production-research.md#5-lab) | 원인 쿼리, 허용·거부 표 | 제공 코드(실측) + 미니 연구 |

## 4. 어디까지 제공되는가

단일 노드 engine runner와 SQL fixture, 그리고 05·06강용 두 번째 서버(복원 대상·복제본)가 제공됩니다. Group Replication·다중 리전·실제 디스크 손실·전원 상실 실험은 별도 구성입니다. offline_lab은 InnoDB 실행기가 아닙니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 주문 이력의 10번은 어느 파티션에 들어갈까?](lessons/08-objects-and-partitions.md)
- [09. 복제 대기가 끝나지 않으면 주문 조회를 어디로 보낼까?](lessons/09-routing-and-gtid.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
