# 03. 버퍼 풀 — 어떤 페이지를 메모리에 남길까

[학습 순서](../learning-path.md) · [← 02 디스크 저장소](02-storage.md) · [다음: 04 저장 모델과 압축 →](04-storage-models.md)

[용어 사전](../glossary.md#03-버퍼-풀) · 원 강의 [#04 Memory Management & Buffer Pools](https://www.youtube.com/watch?v=8-2yv4z0VZc) · 노트 [04-bufferpool.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/04-bufferpool.pdf)

방금 읽은 페이지를 다시 쓸 수 있도록 메모리에 보관하는 공간이 **버퍼 풀**입니다. 빈자리가 없으면 어떤 페이지를 내보낼까요? 한 번에 표 전체를 읽는 작업이 자주 쓰는 페이지까지 밀어내는지 비교합니다.

이 강의를 마치면:

- 프레임, 페이지 테이블, pin 카운트, dirty 플래그가 각각 무엇을 위한 것인지 말합니다.
- lock과 latch의 차이를 표로 설명합니다.
- 순차 범람(sequential flooding)이 LRU를 무너뜨리는 과정을 직접 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 버퍼 풀 | 책상 위 | 디스크에서 읽은 페이지를 다시 쓸 수 있도록 데이터베이스가 메모리에 마련한 공간 |
| 프레임 | 책상 위 칸 | 페이지 하나가 들어가는 자리 |
| 페이지 테이블 | 칸 안내판 | 페이지 번호를 이용해 해당 페이지가 메모리의 어느 프레임에 있는지 찾는 표 |
| 페이지 디렉터리 | 도서관 서가 지도 | page_id → 디스크 위치. 디스크에 영속 |
| pin 카운트 | "읽는 중" 표지 | 0이 아니면 쫓아내면 안 됨 |
| dirty 플래그 | "수정함" 표지 | 쫓아내기 전에 디스크에 써야 함 |
| 교체 정책 | 책상 정리 규칙 | 자리가 없을 때 어떤 페이지를 내보낼지 |
| 순차 범람 | 한 번 훑은 신문이 책상을 덮음 | 큰 테이블 스캔이 자주 쓰는 페이지를 모두 밀어냄 |
| lock | 회의실 예약 | 트랜잭션이 논리 객체(행, 테이블)를 보호. DBMS가 교착 처리·롤백 |
| latch | 문고리 | 스레드가 내부 자료구조를 아주 짧게 보호. 교착은 개발자가 피해야 함 |

## 2. 구조

**그림 3-1. 물리 구조: 버퍼 풀 frame·페이지 테이블과 디스크**

```mermaid
flowchart LR
    subgraph MEM["메모리(버퍼 풀)"]
        PT["페이지 테이블<br/>page_id → frame<br/>+ dirty, pin, 접근 기록"]
        F1["frame 0: page 3"]
        F2["frame 1: page 7 (dirty)"]
        F3["frame 2: 빈 칸"]
        PT --> F1
        PT --> F2
    end
    subgraph DISK["디스크"]
        PD["페이지 디렉터리<br/>page_id → 파일 위치"]
        DF[("데이터 파일")]
    end
    F2 -- "쫓아낼 때 기록" --> DF
    DF -- "읽기" --> F3
    PD -.-> DF
```

**그림 3-2. 논리 구조: frame 하나의 상태와 교체 대상**

```mermaid
flowchart LR
    FREE["빈 frame"] -- "페이지 읽어 옴" --> PIN["pin > 0<br/>사용 중, 못 쫓아냄"]
    PIN -- "unpin" --> CLEAN["pin = 0, clean"]
    PIN -- "고치고 unpin" --> DIRTY["pin = 0, dirty"]
    CLEAN -- "교체 정책이 고름<br/>LRU · CLOCK · LRU-K" --> FREE
    DIRTY -- "디스크에 쓴 뒤 교체" --> FREE
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class FREE,CLEAN,DIRTY store
    class PIN proc
```

## 3. 동작 흐름: 버퍼 풀 미스

**그림 3-3. 동작 흐름: 버퍼 풀 미스**

```mermaid
sequenceDiagram
    autonumber
    participant W as 워커 스레드
    participant PT as 페이지 테이블
    participant R as 교체 정책
    participant L as 로그(WAL)
    participant D as 디스크
    W->>PT: page 9 있나? (슬롯 latch)
    PT-->>W: 없음
    W->>R: 빈 프레임 없으면 희생자 골라 줘(pin=0만 대상)
    R-->>W: frame 1 (page 7, dirty)
    W->>L: page 7의 로그 레코드가 디스크에 있나 확인, 없으면 먼저 flush
    W->>D: page 7 기록
    W->>D: page 9 읽기(이 동안 다른 스레드가 같은 페이지를 또 읽지 않게 latch 유지)
    W->>PT: page 9 → frame 1, pin=1
```

5번 단계가 mmap을 쓰면 안 되는 이유입니다. OS는 dirty 페이지를 아무 때나 디스크에 씁니다. 그 페이지의 로그가 아직 디스크에 없으면 크래시 후 되돌릴 방법이 없습니다.

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| mmap 반대 이유 4가지 | 쓰기 시점 통제 불가(WAL 순서), 페이지 폴트로 스레드 정지, 오류가 SIGBUS로 아무 데서나, 커널 자료구조 경합·TLB shootdown. 논문 [Are You Sure You Want to Use MMAP in Your DBMS?](https://db.cs.cmu.edu/mmap-cidr2022/) (CIDR 2022) |
| LRU (1965) | 가장 오래 안 쓴 것. 연결 리스트·타임스탬프 비용 |
| CLOCK (1969) | 프레임마다 참조 비트 1개, 바늘이 돌며 1이면 0으로 내리고 0이면 축출. Linux 페이지 캐시도 변형 사용 |
| LFU | 빈도만 봐서 "한밤중에 10억 번 본 고양이 사진"이 영원히 남음 |
| LRU-K (O'Neil 1993) | K번째 이전 접근과의 거리(backward K-distance)로 판단. K번 못 채운 페이지는 거리 무한대라 먼저 쫓겨남. 유령(ghost) 목록으로 쫓겨난 페이지의 이력 유지 |
| MySQL 근사 LRU-K | 리스트 하나에 young/old 구역. 새 페이지는 old 머리로, old에서 다시 접근되면 young으로 |
| ARC (IBM) | 최근(T1)·빈도(T2) 목록과 유령 B1·B2로 목표 비율 p를 자동 조정. BusTub 프로젝트 1의 교체 정책 |
| 쿼리 로컬 풀 | PostgreSQL 순차 스캔은 작은 링 버퍼를 따로 씀 |
| 우선순위 힌트 | B+트리 루트, 자동 증가 키 삽입의 오른쪽 경로는 계속 쓰임 |
| 백그라운드 writer | dirty 페이지를 미리 써서 축출을 빠르게. 너무 공격적이면 I/O 낭비 |
| O_DIRECT | OS 페이지 캐시 이중 복사 회피. PostgreSQL만 OS 캐시에 의존(shared_buffers 25% 권장) |
| fsyncgate (2018) | fsync 실패 시 Linux가 dirty 페이지를 깨끗하다고 표시 → 재시도가 성공처럼 보임. 교훈: fsync 실패면 재시도 말고 크래시 후 복구 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　페이지 접근 순서와 교체 정책 → 적중 횟수와 내보낸 페이지

1. **Skydive에 요청** “이 실습에서 ‘페이지 접근 순서와 교체 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 정책별 추적’입니다.
3. **결과 확인** **적중 횟수와 내보낸 페이지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** pin 카운트와 dirty 플래그가 각각 막는 사고는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 정책별 추적

```bash
source databases/db-internals/labs/env.sh
dbi buffer --frames 3
```

예상 출력:

<!-- lab: expect -->
```text
프레임 3개, 접근 순서: A B C A B D A B E A B C

[LRU] 적중 6 / 실패 6
  A:miss B:miss C:miss A:hit B:hit D:miss(evict C) A:hit B:hit E:miss(evict D) A:hit B:hit C:miss(evict E)

[CLOCK] 적중 4 / 실패 8
  A:miss B:miss C:miss A:hit B:hit D:miss(evict A) A:miss(evict B) B:miss(evict C) E:miss(evict D) A:hit B:hit C:miss(evict A)

[LRU-2] 적중 6 / 실패 6
  A:miss B:miss C:miss A:hit B:hit D:miss(evict C) A:hit B:hit E:miss(evict D) A:hit B:hit C:miss(evict E)

[ARC] 적중 6 / 실패 6
  A:miss B:miss C:miss A:hit B:hit D:miss(evict C) A:hit B:hit E:miss(evict D) A:hit B:hit C:miss(evict E)
```

CLOCK은 모든 비트가 1일 때 한 바퀴를 돌며 비트를 다 내리고, 바늘이 처음 가리키던 A를 쫓아냅니다. 그래서 바로 다음 A·B가 미스가 됩니다. 비용이 싼 대신 LRU를 근사할 뿐입니다.

### 5-2. 순차 범람

```bash
source databases/db-internals/labs/env.sh
dbi flood --frames 6 --hot 3 --scan 20
```

예상 출력:

<!-- lab: expect -->
```text
작업: 핫 페이지 3개 x3회 -> 순차 스캔 20페이지 -> 핫 페이지 x3회, 프레임 6개
정책         적중   실패  스캔 뒤 핫 페이지 적중
LRU        12   26  6/9
CLOCK      12   26  6/9
LRU-2      15   23  9/9
ARC        15   23  9/9
LRU·CLOCK은 한 번 읽고 버릴 스캔 페이지가 핫 페이지를 밀어냄(순차 범람). LRU-K·ARC는 '한 번 본 것'을 먼저 버림
```

LRU·CLOCK은 스캔 페이지 20개가 지나가면서 핫 페이지 3개를 모두 밀어냅니다. LRU-2와 ARC는 "한 번만 본 페이지"를 먼저 버리므로 스캔 뒤에도 핫 페이지가 남습니다.

### 5-3. 직접 바꿔 보기

```bash
source databases/db-internals/labs/env.sh
dbi buffer --frames 4 --seq "1 2 3 4 1 2 5 1 2 3 4 5" --policy lru,clock
```

예상 출력:

<!-- lab: expect -->
```text
프레임 4개, 접근 순서: 1 2 3 4 1 2 5 1 2 3 4 5

[LRU] 적중 4 / 실패 8
  1:miss 2:miss 3:miss 4:miss 1:hit 2:hit 5:miss(evict 3) 1:hit 2:hit 3:miss(evict 4) 4:miss(evict 5) 5:miss(evict 1)

[CLOCK] 적중 2 / 실패 10
  1:miss 2:miss 3:miss 4:miss 1:hit 2:hit 5:miss(evict 1) 1:miss(evict 2) 2:miss(evict 3) 3:miss(evict 4) 4:miss(evict 5) 5:miss(evict 1)
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| working set | 자주 쓰는 데이터가 메모리보다 크면 어떤 정책도 답이 없음 |
| 정책 비용 | 교체 알고리즘이 10ms 걸리면 그냥 디스크를 1ms에 읽는 게 낫다. 메타데이터도 작아야 |
| pin 누수 | unpin을 잊으면 그 프레임은 영원히 못 씀. 결국 버퍼 풀이 고갈 |
| OS 이중 캐시 | O_DIRECT를 안 쓰면 같은 페이지가 OS 캐시와 버퍼 풀에 두 번 |
| Linux I/O 우선순위 | 프로세스 단위뿐 → DBMS가 내부 큐에서 로그 > dirty 페이지 순으로 정렬 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 야간 배치 뒤 낮 OLTP 응답이 느림 | 큰 스캔이 버퍼 풀을 갈아엎음(순차 범람) | 스캔 저항 정책, 별도 링 버퍼, pg_prewarm 같은 예열 |
| PostgreSQL shared_buffers를 80%로 올렸더니 느려짐 | PostgreSQL은 OS 캐시도 쓰므로 이중 캐시·메모리 부족 | 권장값(약 25%)에서 시작해 측정 |
| "lock 대기"와 "latch 경합" 구분이 안 됨 | 같은 단어(OS의 lock = DB의 latch) | DB 문서에서 lock은 트랜잭션, latch(LWLock 등)는 내부 구조 |

## 8. 확인 문제

1. pin 카운트와 dirty 플래그가 각각 막는 사고는?

<details><summary>답</summary>
pin은 누가 쓰고 있는 페이지를 쫓아내는 사고를, dirty는 수정 내용을 디스크에 쓰지 않고 버리는 사고를 막습니다.
</details>

2. LRU-2에서 한 번만 접근된 페이지의 backward 2-distance는 얼마이고, 그래서 어떻게 되나요?

<details><summary>답</summary>
무한대입니다. 두 번 접근된 페이지보다 먼저 쫓겨나므로 순차 스캔처럼 한 번 읽고 버리는 페이지가 핫 페이지를 밀어내지 못합니다.
</details>

3. DBMS가 mmap 대신 자체 버퍼 풀을 쓰는 가장 결정적인 이유는?

<details><summary>답</summary>
dirty 페이지를 디스크에 쓰는 시점을 통제해야 WAL 규칙(로그 먼저)을 지킬 수 있고, 그래야 크래시 복구가 가능하기 때문입니다.
</details>
