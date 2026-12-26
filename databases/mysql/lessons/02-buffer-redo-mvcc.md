# 02. 버퍼 풀·redo·undo·MVCC 딥다이브 — 내구성과 가시성을 나눠 보기

[← 01 저장 구조](01-foundations-storage.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 트랜잭션 →](03-locking-transactions.md)

[용어 사전](../glossary.md) · [공식 문서: 버퍼 풀](https://dev.mysql.com/doc/refman/8.4/en/innodb-buffer-pool.html) · [redo 로그](https://dev.mysql.com/doc/refman/8.4/en/innodb-redo-log.html) · [체크포인트](https://dev.mysql.com/doc/refman/8.4/en/innodb-checkpoints.html) · [다중 버전](https://dev.mysql.com/doc/refman/8.4/en/innodb-multi-versioning.html) · [일관된 읽기](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html)

한쪽에서는 변경을 확정했는데 다른 연결에서는 여전히 이전 값이 보입니다. InnoDB는 **redo**에 장애가 나도 변경을 복구할 기록을 남기고, **undo**에 이전 값을 복원할 정보를 남깁니다. 어느 시점의 값을 읽을지는 읽기 뷰가 정합니다.

이 강의를 마치면:

- UPDATE 2만 행이 redo를 얼마나 쓰는지 LSN으로 재고, 체크포인트가 뒤따라오는 것을 봅니다.
- REPEATABLE READ에서 읽기 뷰가 **첫 일반 SELECT 때** 만들어진다는 것을 시간표로 확인합니다.
- 같은 트랜잭션 안에서 일반 SELECT와 `FOR UPDATE`가 다른 값을 보는 이유를 설명합니다.
- 오래 열린 읽기 뷰가 undo를 쌓는 것을 history list로 봅니다.
- 8.4에서 꺼진 change buffer·적응형 해시 인덱스를 켜 보고 차이를 숫자로 봅니다.
- redo·doublewrite·undo·`ibdata1` 파일을 바이트로 열어 머리, 체크포인트, 페이지 사본, 롤백 세그먼트를 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 버퍼 풀 | 작업대 | 페이지 캐시. `innodb_buffer_pool_size`(이 실습 128MiB = 페이지 8192장) |
| LRU 목록 | 자주 쓰는 서류는 앞쪽 | 버퍼 풀 페이지 순서. 새 페이지는 중간(old 구역 37%)에 넣어 한 번 훑는 스캔이 캐시를 밀어내지 않게 함 |
| 더티 페이지 | 고쳤지만 원본 장부에 아직 안 옮긴 장 | 버퍼 풀에서 바뀌었고 `.ibd`에는 아직 옛 내용인 페이지 |
| WAL | 일지 먼저, 장부는 나중 | Write-Ahead Logging. 페이지를 내려 쓰기 전에 그 변경의 redo가 먼저 디스크에 있어야 함 |
| LSN | 일지 쪽번호 | Log Sequence Number. redo에 쓴 바이트 누적 위치 |
| 체크포인트 | "여기까지는 장부에 옮김" 표시 | 이 LSN 이전 변경은 모두 데이터 파일에 반영됨. 장애 복구는 여기서부터 redo를 다시 적용 |
| undo 로그 | 수정 전 사본 | 롤백과 옛 버전 읽기에 쓰는 변경 전 값. undo 테이블스페이스에 저장 |
| MVCC | 시점별 사진 | 한 행의 여러 버전을 보관하고, 일반 조회에는 읽는 시점에 맞는 버전을 보여 주는 방식 |
| 읽기 뷰 | 사진 찍은 순간의 명단 | 만든 순간 "진행 중이던 트랜잭션 목록"과 경계 ID. 이걸로 각 행 버전을 볼지 정함 |
| 일관된 읽기 | 사진 보기 | 잠금 없는 일반 `SELECT`. 읽기 뷰 시점의 버전을 undo로 재구성해 읽음 |
| 현재 읽기 | 실물 보기 | `SELECT ... FOR UPDATE`·`UPDATE`·`DELETE`. 최신 커밋 버전을 읽고 잠금 |
| purge | 오래된 사본 파쇄 | 어떤 읽기 뷰도 필요 없는 undo와 삭제 표시 행을 지우는 백그라운드 작업 |
| history list | 파쇄 대기 서류 더미 | purge를 기다리는 커밋된 트랜잭션 undo 수. 길면 긴 트랜잭션을 의심 |

## 2. 구조

**그림 2-1. 물리 구조: 메모리와 디스크 사이의 쓰기 경로**

```mermaid
flowchart TB
    subgraph MEM["mysqld 메모리"]
        BP["버퍼 풀 128MiB<br/>LRU: young 63% · old 37%"]
        LB["로그 버퍼 64MiB<br/>innodb_log_buffer_size"]
    end
    subgraph THR["백그라운드 스레드"]
        LW["log_writer · log_flusher"]
        PC["page_flush_coordinator<br/>page cleaner"]
        PU["srv_purge"]
    end
    subgraph DISK["볼륨 /var/lib/mysql"]
        REDO[("#35;innodb_redo/<br/>32개 · 합계 100MiB")]
        DBLWR[("#35;ib_16384_0.dblwr<br/>doublewrite")]
        IBD[("efl_lab/acct.ibd")]
        UNDO[("undo_001 · undo_002")]
    end
    LB -->|"쓰기 + 커밋 시 fsync"| LW
    LW -->|"순차 쓰기"| REDO
    BP -.->|"더티 페이지"| PC
    PC -->|"먼저 사본"| DBLWR
    PC -->|"제자리 쓰기"| IBD
    BP -.->|"undo 페이지도 버퍼 풀 경유"| UNDO
    PU -.->|"필요 없는 undo 정리"| UNDO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class BP,LB,LW,PC,PU proc
    class REDO,DBLWR,IBD,UNDO store
```

redo는 파일 끝에 계속 이어 쓰는 **순차 쓰기**라 빠르고, 데이터 페이지는 흩어진 위치에 쓰는 **무작위 쓰기**라 느립니다. 그래서 커밋은 redo만 기다리고 페이지 쓰기는 미룹니다. 페이지를 쓰다 전원이 끊겨 반쪽만 쓰이면 redo로도 복구가 안 되므로, 페이지 클리너는 doublewrite 파일에 먼저 사본을 씁니다.

**그림 2-2. 논리 구조: 행 버전 사슬과 읽기 뷰**

```mermaid
flowchart LR
    VIEW["읽기 뷰 (A)<br/>만든 시점의 활성 트랜잭션 목록"] -->|"이 버전은 보이나?"| V3
    V3["최신 행<br/>n=30 · DB_TRX_ID=트랜잭션 3"] -->|"DB_ROLL_PTR"| V2["undo: n=20<br/>트랜잭션 2"]
    V2 -->|"DB_ROLL_PTR"| V1["undo: n=10<br/>트랜잭션 1"]
    VIEW -.->|"보이는 첫 버전 반환"| V2
    PURGE["purge"] -.->|"어떤 뷰도 안 보면 삭제"| V1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class VIEW,PURGE ctrl
    class V3,V2,V1 store
```

행에는 최신 값만 있고, 옛 값은 `DB_ROLL_PTR`이 가리키는 undo 레코드 사슬로 이어집니다. 일관된 읽기는 최신 행부터 사슬을 거슬러 가며 "내 읽기 뷰에서 커밋된 것으로 보이는 첫 버전"을 고릅니다.

| 구성 요소 | 내구성 | 가시성 | 크기·기본값 |
| --- | --- | --- | --- |
| 버퍼 풀 | 아님(메모리) | 최신 페이지 보관 | `innodb_buffer_pool_size` 기본 128MiB |
| redo | **커밋 보장** | 관여 안 함 | `innodb_redo_log_capacity` 기본 100MiB |
| undo | 롤백 보장 | **옛 버전 제공** | 테이블스페이스 2개, 긴 트랜잭션이 있으면 커짐 |
| binlog | 복제·PITR 보장 | 관여 안 함 | [06](06-binlog-replication.md)에서 다룸 |
| doublewrite | 반쪽 페이지 방지 | 관여 안 함 | `innodb_doublewrite=ON` |

### 2-1. 컴포넌트별 상세

표 한 장으로 묶어 보면 헷갈리는 부품들을 따로 떼어 봅니다. 기본값은 이 실습 서버(MySQL 8.4.11, CPU 2개, 버퍼 풀 128MiB)에서 `SHOW VARIABLES`로 확인한 값입니다. CPU 수에 따라 바뀌는 값은 따로 적었습니다.

#### 버퍼 풀

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 디스크 페이지를 메모리에 두는 캐시입니다. 읽기와 쓰기가 모두 여기서 일어나고, 디스크에는 나중에 내려 씁니다 |
| 구조 | 페이지 칸(프레임) 8,192개 + 목록 세 개. **free 목록**(빈 칸), **LRU 목록**(쓰는 페이지, 앞 63% young · 뒤 37% old), **flush 목록**(더티 페이지를 처음 더러워진 LSN 순으로). (공간 ID, 페이지 번호)로 칸을 찾는 해시 표 |
| 동작 | 처음 읽은 페이지는 old 구역 머리에 넣고, 1초(`innodb_old_blocks_time`) 뒤에 다시 쓰여야 young으로 올립니다. 한 번 훑는 전체 스캔이 자주 쓰는 페이지를 밀어내지 않게 하려는 것입니다. 빈 칸이 모자라면 LRU 꼬리에서 깨끗한 페이지를 버립니다 |
| 저장 형식 | 메모리 구조라 파일 형식은 없습니다. 다만 종료할 때 자주 쓰던 페이지 25%(`innodb_buffer_pool_dump_pct`)의 번호를 `ib_buffer_pool`에 `공간 ID,페이지 번호` 텍스트로 적어 두고, 시작할 때 다시 읽어 데웁니다 |
| 기본값과 제약 | `innodb_buffer_pool_size` 128MiB, 청크 128MiB 단위로 늘고 줄며 실행 중에 바꿀 수 있습니다. 1GiB 미만이면 인스턴스 1개 |
| 관측 | `INNODB_BUFFER_POOL_STATS`, `Innodb_buffer_pool_reads`·`read_requests`(LAB 2-1), `INNODB_BUFFER_PAGE_LRU` |

#### change buffer

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 보조 인덱스 리프 페이지가 버퍼 풀에 없을 때 그 페이지에 할 변경(INSERT·DELETE 표시·purge)을 따로 적어 두고, 나중에 그 페이지를 읽을 때 합칩니다. 무작위 디스크 읽기를 줄이려는 장치입니다 |
| 구조 | 시스템 테이블스페이스 `ibdata1`의 B-트리 하나(page 3 머리, page 4 루트). 각 `.ibd`의 page 1(IBUF 비트맵)에 "이 페이지에 쌓인 변경이 있나" 비트 |
| 동작 | 유일 인덱스는 중복 검사를 위해 어차피 페이지를 읽어야 하므로 쓰지 않습니다. 쌓인 변경은 그 페이지를 읽을 때, 또는 백그라운드에서 합칩니다 |
| 저장 형식 | 일반 INDEX 페이지 형식(인덱스 ID `0xFFFFFFFF00000000`, LAB 2-9) |
| 기본값과 제약 | **8.4부터 `innodb_change_buffering=none`(꺼짐)이 기본**입니다([8.4 기본값 변경](https://dev.mysql.com/doc/refman/8.4/en/mysql-nutshell.html)). SSD에서는 무작위 읽기가 싸서 이득이 작고, 합치지 못한 변경이 쌓이면 재시작 뒤 합치는 부담이 남습니다. 켜면 버퍼 풀의 최대 25%까지 씁니다 |
| 관측 | `SHOW ENGINE INNODB STATUS\G`의 `INSERT BUFFER AND ADAPTIVE HASH INDEX`, LAB 2-6 |

#### 적응형 해시 인덱스 (AHI)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 같은 B-트리 탐색이 자주 반복되면, 키 앞부분 → 레코드 위치를 메모리 해시 표로 만들어 루트부터 내려가는 단계를 건너뜁니다 |
| 구조 | 8조각(`innodb_adaptive_hash_index_parts`)으로 나뉜 해시 표. 버퍼 풀 메모리를 씁니다 |
| 동작 | InnoDB가 탐색 패턴을 보고 스스로 만들고 지웁니다. 페이지가 버퍼 풀에서 빠지거나 테이블을 지우면 해당 항목도 지워야 합니다 |
| 저장 형식 | 메모리 전용, 디스크에 남지 않습니다 |
| 기본값과 제약 | **8.4부터 `innodb_adaptive_hash_index=OFF`가 기본**입니다. 동시 접속이 많으면 해시 표 래치 경합이 생기고, `DROP TABLE`이나 버퍼 풀에서 페이지가 빠질 때 항목 정리 비용이 듭니다. 같은 키를 반복 조회하는 읽기 위주 부하에서 켜 보고 측정으로 판단합니다 |
| 관측 | `SHOW ENGINE INNODB STATUS`의 `hash searches/s` 대 `non-hash searches/s`, LAB 2-6 |

#### 로그 버퍼와 로그 스레드

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 트랜잭션이 만든 redo 레코드를 모아 두었다가 파일에 쓰고 fsync합니다 |
| 구조 | 로그 버퍼 64MiB(`innodb_log_buffer_size`, 8.4 기본) + 전용 스레드: `log_writer`(파일에 쓰기), `log_flusher`(fsync), `log_write_notifier`·`log_flush_notifier`(기다리는 트랜잭션 깨우기), `log_checkpointer`(체크포인트 기록), `log_files_governor`(파일 교체·예비 파일 준비) |
| 동작 | 트랜잭션은 로그 버퍼의 자기 자리에 동시에 복사하고(잠금 없이 LSN 구간 예약), 커밋 때 "내 LSN까지 fsync됐나"만 기다립니다. 여러 커밋이 fsync 한 번을 나눠 쓰는 그룹 커밋이 자연히 일어납니다 |
| 저장 형식 | 메모리 버퍼라 형식은 redo 파일과 같은 512바이트 블록입니다 |
| 기본값과 제약 | `innodb_flush_log_at_trx_commit=1`(커밋마다 fsync). 큰 트랜잭션이 버퍼를 넘으면 커밋 전에도 씁니다 |
| 관측 | `Innodb_redo_log_current_lsn`·`flushed_to_disk_lsn`, `Innodb_log_waits`(버퍼가 모자라 기다린 횟수) |

#### redo 로그 파일

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 페이지에 한 변경을 물리적으로 적은 일지입니다. 장애 뒤 체크포인트부터 다시 적용해 더티였던 페이지를 되살립니다 |
| 구조 | `#innodb_redo/` 안의 파일 32개. 쓰는 중인 `#ib_redoN`(N이 계속 커짐)과 미리 만든 예비 `#ib_redoN_tmp`. 합계가 `innodb_redo_log_capacity`(기본 100MiB)이고 파일 하나는 그 1/32(3,276,800바이트) |
| 동작 | LSN이 커지는 방향으로 이어 씁니다. 체크포인트가 지나간 파일은 다시 예비 파일로 돌립니다 |
| 저장 형식 | 파일 머리 2,048바이트(512바이트 블록 4개) + 데이터 블록. 2-2절과 LAB 2-7 |
| 기본값과 제약 | 용량은 실행 중에 바꿀 수 있습니다. 쓰기 속도에 비해 작으면 체크포인트에 쫓겨 쓰기가 멈칫합니다 |
| 관측 | `Innodb_redo_log_capacity_resized`·`checkpoint_lsn`, `performance_schema.innodb_redo_log_files` |

#### 페이지 클리너

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 더티 페이지를 데이터 파일로 내려 씁니다. 체크포인트를 앞으로 밀고, 버퍼 풀에 빈 칸을 만듭니다 |
| 구조 | `page_flush_coordinator` 스레드 + 작업 스레드(`innodb_page_cleaners`, 기본 4지만 버퍼 풀 인스턴스 수를 넘지 못함. 이 실습은 인스턴스 1개라 1, coordinator가 직접 일함) |
| 동작 | 두 갈래입니다. **flush 목록 flush**는 오래된 LSN부터 내려 써 체크포인트를 밀고, 속도는 redo 증가율과 더티 비율로 정합니다(적응형 flush). **LRU flush**는 LRU 꼬리 1,024장(`innodb_lru_scan_depth`)을 훑어 빈 칸을 만듭니다 |
| 저장 형식 | 페이지를 그대로 쓰되 먼저 doublewrite에 씁니다 |
| 기본값과 제약 | `innodb_io_capacity` 10000·`_max` 20000(8.4 기본, SSD 가정), `innodb_max_dirty_pages_pct` 90 |
| 관측 | `Innodb_buffer_pool_pages_dirty`, `Innodb_buffer_pool_pages_flushed` |

#### doublewrite

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 16KiB 페이지를 쓰다 전원이 끊겨 반만 쓰인 페이지(찢긴 페이지)를 되살립니다. redo는 "멀쩡한 페이지 + 변경"을 전제로 하므로 찢긴 페이지는 redo만으로 못 고칩니다 |
| 구조 | 파일 두 개. `#ib_16384_0.dblwr`(4MiB, flush 목록 묶음 쓰기용)과 `#ib_16384_1.dblwr`(12MiB, 번호가 홀수인 파일 = LRU 묶음과 낱장 쓰기용) |
| 동작 | 페이지 묶음을 doublewrite 파일에 먼저 순차로 쓰고 fsync한 뒤, 각 페이지를 제자리(`.ibd`)에 씁니다. 복구 때 `.ibd` 페이지 체크섬이 틀리면 doublewrite의 사본으로 바꿉니다 |
| 저장 형식 | 16KiB 칸의 연속이고, 각 칸은 원래 페이지와 바이트까지 같은 사본입니다(FIL 머리에 공간 ID·페이지 번호가 있어 주인을 압니다). LAB 2-8 |
| 기본값과 제약 | `innodb_doublewrite=ON`, 묶음당 128페이지(`innodb_doublewrite_pages`). 쓰기량이 거의 두 배지만 순차 쓰기라 비용은 그보다 작습니다. 원자적 16KiB 쓰기를 보장하는 저장 장치에서만 끕니다 |
| 관측 | `Innodb_dblwr_pages_written`·`Innodb_dblwr_writes` |

#### undo 테이블스페이스와 롤백 세그먼트

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 바꾸기 전 값을 보관해 롤백과 옛 버전 읽기(MVCC)에 씁니다 |
| 구조 | 기본 2개(`undo_001`·`undo_002`, 각 16MiB부터). 파일마다 **롤백 세그먼트** 128개(`innodb_rollback_segments`), 세그먼트 머리 페이지마다 undo 슬롯 1,024개. 트랜잭션 하나는 INSERT용·UPDATE용 undo 로그를 따로 받습니다 |
| 동작 | 행을 고치면 옛 값을 undo 레코드로 적고, 행의 `DB_ROLL_PTR`이 그 위치(롤백 세그먼트·페이지·offset)를 가리킵니다. INSERT undo는 커밋하면 바로 버리고, UPDATE·DELETE undo는 읽기 뷰가 다 지나갈 때까지 history 목록에 남습니다 |
| 저장 형식 | 일반 테이블스페이스 형식에 page 3 `RSEG_ARRAY`(롤백 세그먼트 목록), 세그먼트 머리 128장(`SYS`), undo 로그 페이지(`UNDO_LOG`, 유형 2). 공간 ID는 4294967279처럼 아주 큰 수를 씁니다(LAB 2-9) |
| 기본값과 제약 | `innodb_undo_log_truncate=ON`: 파일이 `innodb_max_undo_log_size`(1GiB)를 넘으면 비우고 줄입니다. 긴 트랜잭션이 있으면 못 줄입니다 |
| 관측 | `INNODB_TABLESPACES`(`SPACE_TYPE='Undo'`), `trx_rseg_history_len` |

#### purge

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 어떤 읽기 뷰도 더는 필요 없는 UPDATE undo와, 삭제 표시만 된 레코드(01강 LAB 1-7)를 실제로 지웁니다 |
| 구조 | `srv_purge_thread`(조정자) + 작업 스레드. `innodb_purge_threads`는 논리 CPU 16개 이하면 1, 넘으면 4(이 실습은 1) |
| 동작 | 가장 오래된 읽기 뷰보다 먼저 커밋된 트랜잭션의 undo를 history 목록에서 꺼내 300페이지(`innodb_purge_batch_size`)씩 처리합니다. 보조 인덱스의 삭제 표시 항목도 이때 지웁니다 |
| 저장 형식 | 자기 파일은 없고 undo·인덱스 페이지를 고칩니다 |
| 기본값과 제약 | `innodb_max_purge_lag=0`(밀려도 DML을 늦추지 않음). 긴 트랜잭션 하나가 서버 전체 purge를 막습니다 |
| 관측 | `trx_rseg_history_len`(LAB 2-5), `SHOW ENGINE INNODB STATUS`의 `Purge done for trx's n:o` |

#### 읽기 뷰 (MVCC)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 일관된 읽기가 어느 행 버전을 볼지 정합니다 |
| 구조 | 만든 순간의 활성 트랜잭션 ID 목록, 그보다 작은 ID는 모두 보이는 하한(up_limit), 다음에 배정될 ID인 상한(low_limit), 자기 트랜잭션 ID |
| 동작 | 행의 `DB_TRX_ID`가 하한보다 작으면 보임, 상한 이상이면 안 보임, 사이면 목록에 있으면 안 보임. 안 보이면 `DB_ROLL_PTR`을 따라 undo의 옛 버전으로 가서 다시 판단합니다 |
| 저장 형식 | 메모리 전용 |
| 기본값과 제약 | RR은 첫 일반 SELECT에서 만들고 트랜잭션 끝까지, RC는 SELECT마다 새로 만듭니다(3-2절) |
| 관측 | `INNODB_TRX.trx_isolation_level`, 오래 열린 뷰는 `trx_started` |

### 2-2. 파일 형식: redo·doublewrite·undo·시스템 테이블스페이스

오프셋은 `mysql-8.4.11` 태그의 [log0constants.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/include/log0constants.h)(redo), [buf0dblwr.cc](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/buf/buf0dblwr.cc)(doublewrite 파일 역할), [fsp0types.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/include/fsp0types.h)(시스템 테이블스페이스 고정 페이지)에서 확인했습니다.

**그림 2-3. 논리 구조: redo 파일 하나의 블록 배치**

```mermaid
flowchart LR
    subgraph HDR["파일 머리 2,048바이트"]
        B0["블록 0<br/>형식 6 · 시작 LSN · 만든 서버 'MySQL 8.4.11'"]
        B1["블록 1<br/>체크포인트 1"]
        B2["블록 2<br/>암호화 정보"]
        B3["블록 3<br/>체크포인트 2"]
    end
    subgraph DATA["데이터 블록 512바이트씩"]
        D1["머리 12<br/>블록 번호 · 데이터 길이 · 첫 레코드 그룹 · epoch"]
        D2["redo 레코드 496바이트"]
        D3["꼬리 4<br/>CRC-32C"]
    end
    B0 --> B1 --> B2 --> B3 --> D1
    D1 --> D2 --> D3
    B1 -.->|"번갈아 기록, 큰 쪽이 최신"| B3
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class B0,B1,B2,B3,D1,D3 ctrl
    class D2 store
```

**redo 파일 `#innodb_redo/#ib_redoN`**

| 위치 | 크기 | 필드 | 뜻 |
| --- | --- | --- | --- |
| 0 | 4 | 형식 | 6 = 8.0.30 이후 형식(파일 여러 개, 크기 가변) |
| 8 | 8 | 시작 LSN | 이 파일 첫 데이터 블록의 LSN. **파일 offset = 2048 + (LSN − 시작 LSN)** |
| 16 | 32 | 만든 서버 | `MySQL 8.4.11` 문자열 |
| 512 · 1536 | 각 블록 | 체크포인트 1 · 2 | 블록 안 offset 8에 체크포인트 LSN 8바이트. 두 자리를 번갈아 써서, 쓰다 끊겨도 하나는 온전함 |
| 데이터 블록 +0 | 4 | 블록 번호 | 최상위 비트는 flush 표시 |
| +4 · +6 | 2 · 2 | 데이터 길이 · 첫 레코드 그룹 | 블록에 든 바이트 수, 블록 안에서 처음 시작하는 레코드 묶음 위치(복구 출발점) |
| +8 | 4 | epoch | 파일을 돌려 쓸 때 옛 블록과 구별 |
| +508 | 4 | CRC-32C | 블록 체크섬 |

**그 밖의 파일**

| 파일 | 형식 | 확인 |
| --- | --- | --- |
| `#ib_16384_0.dblwr` · `_1.dblwr` | 16KiB 칸의 연속, 칸마다 원래 페이지의 완전한 사본. 짝수 번호 = flush 목록, 홀수 = LRU·낱장 | LAB 2-8 |
| `undo_001` · `undo_002` | 테이블스페이스 형식. page 3 `RSEG_ARRAY`, 롤백 세그먼트 머리 128장, `UNDO_LOG` 페이지 | LAB 2-9 |
| `ibdata1` (공간 0) | 테이블스페이스 형식. page 3·4 change buffer 머리·루트, 5 트랜잭션 시스템 머리, 6 첫 롤백 세그먼트, 7 데이터 사전 머리 | LAB 2-9 |
| `ib_buffer_pool` | 텍스트. 한 줄에 `공간 ID,페이지 번호` | [00](00-overview-first-query.md) LAB 0-6 |

## 3. 동작 흐름

<a id="my03"></a>

### 3-1. 커밋과 페이지 쓰기는 따로 간다

**그림 2-4. 동작 흐름: UPDATE 커밋에서 체크포인트까지**

```mermaid
sequenceDiagram
    autonumber
    participant T as 트랜잭션
    participant BP as 버퍼 풀
    participant LB as 로그 버퍼
    participant R as redo 파일
    participant PC as 페이지 클리너
    participant D as .ibd 파일
    T->>BP: 페이지 수정 (더티 표시, undo 기록)
    T->>LB: redo 레코드 (LSN 증가)
    T->>R: COMMIT: 로그 버퍼 쓰기 + fsync
    R-->>T: 커밋 완료 → 클라이언트 OK
    Note over BP,D: 이 시점에 .ibd는 옛 페이지
    PC->>BP: 오래된 더티 페이지 선택
    PC->>D: doublewrite 거쳐 페이지 쓰기
    PC->>R: 체크포인트 LSN 전진
    Note over R: 체크포인트 이전 redo 공간은 재사용 가능
```

`innodb_flush_log_at_trx_commit`이 1(기본)이면 커밋마다 redo를 fsync합니다. 2는 운영체제 캐시까지만 쓰고 fsync는 약 1초마다, 0은 쓰기와 fsync 모두 약 1초마다입니다. 2나 0은 빨라지는 대신 서버 또는 OS가 죽으면 최근 커밋이 사라질 수 있습니다. "정확히 1초 이내 손실"도 보장이 아닙니다.

<a id="my04"></a>

### 3-2. 읽기 뷰는 언제 만들어지나

REPEATABLE READ(기본)에서는 **트랜잭션의 첫 일반 SELECT**가 읽기 뷰를 만들고, 커밋할 때까지 그 뷰를 다시 씁니다. `START TRANSACTION`만으로는 뷰가 생기지 않습니다(`START TRANSACTION WITH CONSISTENT SNAPSHOT`은 바로 만듦). READ COMMITTED는 SELECT마다 새 뷰를 만듭니다.

**그림 2-5. 동작 흐름: RR 트랜잭션 A와 자동 커밋 B (LAB 2-3의 시간표)**

```mermaid
sequenceDiagram
    autonumber
    participant A as 세션 A (RR)
    participant DB as 행 id=1
    participant B as 세션 B (autocommit)
    Note over DB: n=10
    A->>DB: START TRANSACTION (뷰 아직 없음)
    B->>DB: UPDATE n=20 → 커밋
    A->>DB: 첫 SELECT → 뷰 생성 → 20
    B->>DB: UPDATE n=30 → 커밋
    A->>DB: 같은 SELECT → 같은 뷰 → 20
    A->>DB: SELECT ... FOR UPDATE → 현재 읽기 → 30
    A->>DB: UPDATE n=40
    A->>DB: 일반 SELECT → 자기 변경은 보임 → 40
    A->>DB: COMMIT
```

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 버퍼 풀 상태 | `SELECT * FROM information_schema.INNODB_BUFFER_POOL_STATS\G`, `SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool%';` |
| 버퍼 풀 크기 변경 | `SET GLOBAL innodb_buffer_pool_size = 268435456;`(재시작 없이, 청크 단위로 조정) |
| redo 위치 | `SHOW GLOBAL STATUS LIKE 'Innodb_redo_log%';`(current·flushed·checkpoint LSN) |
| redo 용량 변경 | `SET GLOBAL innodb_redo_log_capacity = 209715200;`(재시작 없이) |
| 엔진 종합 상태 | `SHOW ENGINE INNODB STATUS\G`의 `LOG`, `BUFFER POOL AND MEMORY`, `TRANSACTIONS` |
| 격리 수준 | `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` |
| 즉시 뷰 만들기 | `START TRANSACTION WITH CONSISTENT SNAPSHOT;` |
| 긴 트랜잭션 찾기 | `SELECT * FROM information_schema.INNODB_TRX ORDER BY trx_started;` |
| purge 대기량 | `SELECT COUNT FROM information_schema.INNODB_METRICS WHERE NAME = 'trx_rseg_history_len';` |
| change buffer·AHI | `SELECT @@innodb_change_buffering, @@innodb_adaptive_hash_index;`, `INNODB_METRICS`의 `adaptive_hash_searches` |
| redo 파일 목록 | `SELECT * FROM performance_schema.innodb_redo_log_files;` |
| 파일 바이트 해석 | `ibf redo · dblwr · space`([innodb_files.py](../labs/innodb_files.py)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　변경 직전과 직후의 버퍼와 로그 → 캐시 적중과 redo 위치 변화

1. **Skydive에 요청** “이 실습에서 ‘변경 직전과 직후의 버퍼와 로그’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 버퍼 풀 크기와 캐시 적중’입니다.
3. **결과 확인** **캐시 적중과 redo 위치 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 2-2 직후 서버 전원이 꺼졌다면 2만 행 UPDATE는 살아남나요? 근거는?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 2-1. 버퍼 풀 크기와 캐시 적중

2만 행 테이블을 만들고 두 번 훑습니다. 방금 쓴 페이지는 버퍼 풀에 있으므로 디스크 읽기가 거의 늘지 않아야 합니다.

```sql
SET SESSION cte_max_recursion_depth = 20000;
CREATE TABLE acct (id INT PRIMARY KEY, balance INT NOT NULL, pad CHAR(100) NOT NULL DEFAULT '') ENGINE=InnoDB;
INSERT INTO acct
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n, 100, '' FROM s;

SELECT POOL_SIZE, POOL_SIZE * 16 / 1024 AS pool_mib FROM information_schema.INNODB_BUFFER_POOL_STATS;
SELECT @@innodb_old_blocks_pct, @@innodb_old_blocks_time;

SELECT VARIABLE_VALUE INTO @req0 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_read_requests';
SELECT VARIABLE_VALUE INTO @rd0 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_reads';
SELECT SUM(balance) FROM acct;
SELECT SUM(balance) FROM acct;
SELECT VARIABLE_VALUE INTO @req1 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_read_requests';
SELECT VARIABLE_VALUE INTO @rd1 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_reads';
SELECT @req1 - @req0 > 1000 AS many_page_requests, @rd1 - @rd0 <= 5 AS almost_no_disk_reads;
```

예상 출력:

<!-- lab: expect -->
```text
+-----------+----------+
| POOL_SIZE | pool_mib |
+-----------+----------+
|      8192 | 128.0000 |
+-----------+----------+
+-------------------------+--------------------------+
| @@innodb_old_blocks_pct | @@innodb_old_blocks_time |
+-------------------------+--------------------------+
|                      37 |                     1000 |
+-------------------------+--------------------------+
+--------------+
| SUM(balance) |
+--------------+
|      2000000 |
+--------------+
+--------------+
| SUM(balance) |
+--------------+
|      2000000 |
+--------------+
+--------------------+----------------------+
| many_page_requests | almost_no_disk_reads |
+--------------------+----------------------+
|                  0 |                    1 |
+--------------------+----------------------+
```

`Innodb_buffer_pool_read_requests`는 "버퍼 풀에 페이지를 요청한 횟수", `Innodb_buffer_pool_reads`는 "버퍼 풀에 없어서 디스크에서 읽은 횟수"입니다. 두 번 훑으며 페이지 요청은 수천 번이었지만 디스크 읽기는 거의 없습니다. 운영에서 `reads / read_requests`가 커지면 작업 데이터가 버퍼 풀보다 크다는 신호입니다.

### LAB 2-2. redo LSN과 체크포인트

2만 행을 한 번에 고치고 redo가 얼마나 늘었는지, 커밋 직후 체크포인트와 더티 페이지가 어떤지 봅니다. 이어서 체크포인트가 이 UPDATE의 redo 끝을 넘어설 때까지 기다립니다.

```bash
gs() { my -N -e "SELECT VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME = '$1'"; }
L0=$(gs Innodb_redo_log_current_lsn)
# UPDATE와 같은 접속에서 커밋 직후 값을 바로 읽음
read -r L1 C1 D1 < <(my -N efl_lab -e "UPDATE acct SET balance = balance + 1;
  SELECT MAX(IF(VARIABLE_NAME = 'Innodb_redo_log_current_lsn', VARIABLE_VALUE, NULL)),
         MAX(IF(VARIABLE_NAME = 'Innodb_redo_log_checkpoint_lsn', VARIABLE_VALUE, NULL)),
         MAX(IF(VARIABLE_NAME = 'Innodb_buffer_pool_pages_dirty', VARIABLE_VALUE, NULL))
  FROM performance_schema.global_status
  WHERE VARIABLE_NAME IN ('Innodb_redo_log_current_lsn', 'Innodb_redo_log_checkpoint_lsn', 'Innodb_buffer_pool_pages_dirty')")
echo "redo 증가 1MB 이상: $([ $((L1 - L0)) -gt 1000000 ] && echo 예 || echo 아니오)"
echo "커밋 직후 체크포인트가 UPDATE 끝보다 뒤: $([ "$C1" -lt "$L1" ] && echo 예 || echo 아니오)"
echo "커밋 직후 더티 페이지 있음: $([ "$D1" -gt 0 ] && echo 예 || echo 아니오)"
for i in $(seq 1 60); do
  [ "$(gs Innodb_redo_log_checkpoint_lsn)" -ge "$L1" ] && break
  sleep 1
done
echo "잠시 뒤 체크포인트가 UPDATE 끝을 넘음: $([ "$(gs Innodb_redo_log_checkpoint_lsn)" -ge "$L1" ] && echo 예 || echo 아니오)"
```

예상 출력:

<!-- lab: expect -->
```text
redo 증가 1MB 이상: 예
커밋 직후 체크포인트가 UPDATE 끝보다 뒤: 예
커밋 직후 더티 페이지 있음: 예
잠시 뒤 체크포인트가 UPDATE 끝을 넘음: 예
```

내 환경에서 redo는 약 1.7MB(행당 약 85바이트) 늘었습니다. 커밋은 끝났지만 체크포인트는 아직 뒤에 있고 더티 페이지가 남아 있습니다. 즉 **바뀐 페이지는 아직 `.ibd`에 없고 redo에만 있습니다.** 서버가 한가하면 페이지 클리너가 더티 페이지를 내려 쓰고, 몇 초 안에 체크포인트가 UPDATE의 redo 끝을 넘어섭니다. 그 뒤에 장애가 나면 이 UPDATE를 위해 다시 적용할 redo가 없습니다.

반대로 쓰기가 계속 많으면 체크포인트와 현재 LSN의 차이(체크포인트 나이)가 redo 용량에 가까워지고, InnoDB는 공간을 만들려고 페이지를 급하게 내려 쓰며 쓰기를 늦춥니다.

### LAB 2-3. RR 읽기 뷰 시간표

그림 2-5를 두 세션으로 실행합니다. A는 백그라운드로 돌며 `SLEEP`으로 차례를 기다리고, B는 그 사이에 자동 커밋 UPDATE를 합니다. 줄 순서는 실행마다 바뀔 수 있어 집합으로 비교합니다.

```bash
myl <<< "CREATE TABLE view_demo (id INT PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB; INSERT INTO view_demo VALUES (1, 10);"
my -N efl_lab -e "
  SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
  START TRANSACTION;
  DO SLEEP(2);
  SELECT 'A 첫 SELECT', n FROM view_demo WHERE id = 1;
  DO SLEEP(3);
  SELECT 'A 같은 SELECT', n FROM view_demo WHERE id = 1;
  SELECT 'A FOR UPDATE', n FROM view_demo WHERE id = 1 FOR UPDATE;
  UPDATE view_demo SET n = 40 WHERE id = 1;
  SELECT 'A 자기 변경 후', n FROM view_demo WHERE id = 1;
  COMMIT;" &
sleep 0.5
my efl_lab -e "UPDATE view_demo SET n = 20 WHERE id = 1" && echo "B n=20 커밋"
sleep 2.5
my efl_lab -e "UPDATE view_demo SET n = 30 WHERE id = 1" && echo "B n=30 커밋"
wait
```

예상 출력:

<!-- lab: expect match=lines -->
```text
B n=20 커밋
B n=30 커밋
A 첫 SELECT	20
A 같은 SELECT	20
A FOR UPDATE	30
A 자기 변경 후	40
```

A는 `START TRANSACTION` 뒤에 B가 커밋한 20을 봅니다. 뷰가 첫 SELECT 때 만들어졌기 때문입니다. 그 뒤 B가 30으로 커밋해도 A의 일반 SELECT는 같은 뷰로 20을 봅니다. 하지만 `FOR UPDATE`는 현재 읽기라 최신 30을 읽고 잠급니다. A가 직접 고친 40은 자기 변경이라 일반 SELECT에도 보입니다. **같은 트랜잭션 안에서도 읽는 방식에 따라 다른 시점의 값을 봅니다.**

### LAB 2-4. READ COMMITTED는 SELECT마다 새 뷰

같은 시간표를 READ COMMITTED로 바꿉니다.

```bash
myl <<< "UPDATE view_demo SET n = 10 WHERE id = 1;"
my -N efl_lab -e "
  SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
  START TRANSACTION;
  DO SLEEP(2);
  SELECT 'A 첫 SELECT', n FROM view_demo WHERE id = 1;
  DO SLEEP(3);
  SELECT 'A 같은 SELECT', n FROM view_demo WHERE id = 1;
  COMMIT;" &
sleep 0.5
my efl_lab -e "UPDATE view_demo SET n = 20 WHERE id = 1" && echo "B n=20 커밋"
sleep 2.5
my efl_lab -e "UPDATE view_demo SET n = 30 WHERE id = 1" && echo "B n=30 커밋"
wait
```

예상 출력:

<!-- lab: expect match=lines -->
```text
B n=20 커밋
B n=30 커밋
A 첫 SELECT	20
A 같은 SELECT	30
```

두 번째 SELECT가 30입니다. RC는 SELECT마다 새 뷰를 만들어 그 사이 커밋된 값을 봅니다. 같은 트랜잭션에서 같은 쿼리가 다른 결과를 내는 것(반복 불가능한 읽기)을 받아들이는 대신, 뷰를 오래 붙잡지 않아 undo가 덜 쌓입니다.

### LAB 2-5. 긴 읽기 뷰와 history list

읽기 뷰를 6초간 붙잡은 채 다른 세션이 5번 커밋합니다. 뷰가 열린 동안에는 그 5개 트랜잭션의 undo를 지울 수 없습니다.

```bash
hist() { my -N -e "SELECT COUNT FROM information_schema.INNODB_METRICS WHERE NAME = 'trx_rseg_history_len'"; }
my -N efl_lab -e "START TRANSACTION WITH CONSISTENT SNAPSHOT;
  SELECT 'A 시작 합계', SUM(balance) FROM acct; DO SLEEP(6);
  SELECT 'A 끝 합계', SUM(balance) FROM acct; COMMIT;" > "${LAB_TMP:-/tmp}/longview.out" &
sleep 1
for i in 1 2 3 4 5; do my efl_lab -e "UPDATE acct SET balance = balance + 1 WHERE id <= 200"; done
H1=$(hist)
wait
echo "뷰가 열린 동안 history list 5 이상: $([ "$H1" -ge 5 ] && echo 예 || echo 아니오)"
cat "${LAB_TMP:-/tmp}/longview.out"
myl <<< "SELECT SUM(balance) AS now_sum FROM acct;"
```

예상 출력:

<!-- lab: expect -->
```text
뷰가 열린 동안 history list 5 이상: 예
A 시작 합계	2020000
A 끝 합계	2020000
+---------+
| now_sum |
+---------+
| 2021000 |
+---------+
```

A는 시작과 끝에 같은 합계(2,020,000)를 봅니다. 그사이 B가 200행 × 5번 = 1,000을 더했지만 A의 뷰에서는 보이지 않고, A가 끝난 뒤에야 2,021,000이 보입니다. A가 옛 값을 읽으려면 그 5개 트랜잭션의 undo는 A가 끝날 때까지 purge할 수 없고, history list는 적어도 5입니다. 몇 시간짜리 트랜잭션(또는 `BEGIN` 후 방치된 접속)이 있으면 undo가 계속 쌓여 undo 테이블스페이스가 커지고, 읽기가 긴 버전 사슬을 거슬러 가느라 느려집니다.

### LAB 2-6. change buffer와 AHI: 8.4 기본값과 켰을 때의 차이

두 장치 모두 8.4에서 기본으로 꺼져 있습니다. AHI를 잠깐 켜고 PK 조회 4만 번(2만 행 조인 두 번)을 돌린 뒤, 해시로 끝난 탐색과 B-트리를 내려간 탐색 수를 비교합니다.

```sql
SELECT @@innodb_change_buffering, @@innodb_adaptive_hash_index, @@innodb_adaptive_hash_index_parts;
SET SESSION cte_max_recursion_depth = 20000;
SELECT COUNT INTO @h0 FROM information_schema.INNODB_METRICS WHERE NAME = 'adaptive_hash_searches';
SELECT COUNT INTO @b0 FROM information_schema.INNODB_METRICS WHERE NAME = 'adaptive_hash_searches_btree';
SET GLOBAL innodb_adaptive_hash_index = ON;
SELECT SUM(a.balance) INTO @s FROM (WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n FROM s) s JOIN acct a ON a.id = s.n;
SELECT SUM(a.balance) INTO @s FROM (WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n FROM s) s JOIN acct a ON a.id = s.n;
SELECT COUNT INTO @h1 FROM information_schema.INNODB_METRICS WHERE NAME = 'adaptive_hash_searches';
SELECT COUNT INTO @b1 FROM information_schema.INNODB_METRICS WHERE NAME = 'adaptive_hash_searches_btree';
SET GLOBAL innodb_adaptive_hash_index = OFF;
SELECT @h1 - @h0 > 20000 AS hash_hits_over_20000, @b1 - @b0 < 10000 AS btree_descents_under_10000;
```

예상 출력:

<!-- lab: expect -->
```text
+---------------------------+------------------------------+------------------------------------+
| @@innodb_change_buffering | @@innodb_adaptive_hash_index | @@innodb_adaptive_hash_index_parts |
+---------------------------+------------------------------+------------------------------------+
| none                      |                            0 |                                  8 |
+---------------------------+------------------------------+------------------------------------+
+----------------------+----------------------------+
| hash_hits_over_20000 | btree_descents_under_10000 |
+----------------------+----------------------------+
|                    1 |                          1 |
+----------------------+----------------------------+
```

조회 4만 번 중 2만 번 넘게 해시 표에서 바로 레코드를 찾았고, 루트부터 B-트리를 내려간 탐색은 1만 번도 안 됐습니다(내 실행에서는 해시 38,030번, B-트리 2,139번). 이 실습은 접속 하나라 이득만 보입니다. 접속이 많고 쓰기가 섞이면 해시 표 래치 경합과 정리 비용이 생기므로, 켤지는 운영 부하로 측정해 정합니다. change buffer는 `none`이라 보조 인덱스 변경도 바로 페이지를 읽어 반영합니다.

### LAB 2-7. redo 파일을 바이트로 읽기

지금 쓰는 중인 redo 파일(`IS_FULL = 0`)을 복사해 머리와 블록을 읽습니다. 체크포인트 LSN은 그 LSN이 들어 있는 파일의 머리에 기록되므로, 서버가 한가하면 쓰는 중인 파일에 최신 체크포인트가 있습니다.

```bash
gs() { my -N -e "SELECT VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME = '$1'"; }
mysh 'ls /var/lib/mysql/#innodb_redo | wc -l' | sed 's/^/redo 파일 수(쓰는 중 + 다 찬 파일 + 예비 _tmp): /'
myr -e "SELECT CONCAT('쓰는 중인 파일 수: ', SUM(IS_FULL = 0)) FROM performance_schema.innodb_redo_log_files"
NEW=$(myr -e "SELECT SUBSTRING_INDEX(FILE_NAME, '/', -1) FROM performance_schema.innodb_redo_log_files WHERE IS_FULL = 0")
C0=$(gs Innodb_redo_log_checkpoint_lsn)
mycp "/var/lib/mysql/#innodb_redo/$NEW" "${LAB_TMP:-/tmp}/redo"
C1=$(gs Innodb_redo_log_checkpoint_lsn)
L=$(gs Innodb_redo_log_flushed_to_disk_lsn)
ibf redo "${LAB_TMP:-/tmp}/redo" --lsn "$L"
CP=$(ibf redo "${LAB_TMP:-/tmp}/redo" | sed -n 's/.*checkpoint_lsn=\([0-9]*\).*/\1/p' | sort -n | tail -1)
echo "파일의 최신 체크포인트가 상태 변수(복사 전·후) 사이: $([ "$CP" -ge "$C0" ] && [ "$CP" -le "$C1" ] && echo 예 || echo 아니오)"
```

예상 출력:

<!-- lab: expect -->
```text
redo 파일 수(쓰는 중 + 다 찬 파일 + 예비 _tmp): 32
쓰는 중인 파일 수: 1
파일 redo: 3276800 바이트 = 블록 6400개(512바이트)
[블록 0 파일 머리] format=6 start_lsn=170295296 creator='MySQL 8.4.11' header_flags=없음
[블록 1 체크포인트1] checkpoint_lsn=171974504
[블록 3 체크포인트2] checkpoint_lsn=172062785
[블록 2] 암호화 정보 자리(암호화 안 하면 0으로 채움): 모두 0
data_blocks=3453 (블록 번호가 LSN과 이어지는 블록. 그 뒤는 재활용 전의 옛 내용)
[마지막 유효 블록] 머리 12바이트: hdr_no=336061 data_len=65 first_rec_group=37 epoch=1 / 꼬리 4바이트: crc32c=0x769af059 / 블록 시작 lsn=172062720
LSN → 파일 위치: offset = 2048 + (LSN − start_lsn), 그 블록에 적힌 번호가 LSN/512+1과 같음: 예
파일의 최신 체크포인트가 상태 변수(복사 전·후) 사이: 예
```

읽는 법:

- `#innodb_redo/`의 파일은 늘 32개입니다. 쓰는 중인 파일은 1개이고, 나머지는 다 찬 파일(`header_flags=FILE_FULL`)과 미리 만든 예비 파일(`_tmp`)입니다. 다 찬 파일은 체크포인트가 지나가도 공간이 필요해질 때까지 남아 있을 수 있습니다.
- 파일 크기 3,276,800바이트 = 블록 6,400개이고, 그중 앞 4블록(2,048바이트)이 머리입니다.
- 체크포인트가 블록 1과 3 두 곳에 있고 값이 다릅니다. InnoDB는 두 자리를 번갈아 쓰고 큰 값을 최신으로 씁니다. 그 최신 값이 `Innodb_redo_log_checkpoint_lsn`을 복사 전후로 읽은 값 사이에 있습니다.
- `LSN → 파일 위치` 줄은 "LSN은 redo의 바이트 위치"라는 뜻을 확인합니다. `offset = 2048 + (LSN − start_lsn)` 위치의 블록 머리에 적힌 번호가 `LSN / 512 + 1`과 같습니다. 그래서 복구는 체크포인트 LSN으로 파일과 offset을 바로 계산해 거기서부터 읽습니다.
- 예비 파일은 옛 파일을 비우지 않고 재활용하므로 파일 뒤쪽에는 예전 내용이 남아 있습니다. 도구는 블록 번호가 LSN과 이어지는 데까지만 유효 블록으로 셉니다. 복구도 같은 방식으로, 블록 번호나 CRC-32C가 어긋나는 곳을 redo의 끝으로 판단합니다. 마지막 유효 블록의 `data_len`이 512보다 작으면 아직 덜 찬 블록입니다.

### LAB 2-8. doublewrite 사본은 원래 페이지와 바이트까지 같다

```bash
myl <<'SQL'
CREATE TABLE dw (id INT PRIMARY KEY, v INT NOT NULL);
INSERT INTO dw VALUES (1, 10), (2, 20);
SQL
myl -e "UPDATE dw SET v = v + 1; FLUSH TABLES dw FOR EXPORT; UNLOCK TABLES;"
SP=$(myr -e "SELECT SPACE FROM information_schema.INNODB_TABLES WHERE NAME = 'efl_lab/dw'")
mycp /var/lib/mysql/efl_lab/dw.ibd "${LAB_TMP:-/tmp}/dw.ibd"
mycp "/var/lib/mysql/#ib_16384_0.dblwr" "${LAB_TMP:-/tmp}/d0"
mycp "/var/lib/mysql/#ib_16384_1.dblwr" "${LAB_TMP:-/tmp}/d1"
ibf dblwr "${LAB_TMP:-/tmp}/d0" "${LAB_TMP:-/tmp}/d1" --space "$SP" --page 4 --ibd "${LAB_TMP:-/tmp}/dw.ibd"
myr -e "SHOW GLOBAL STATUS LIKE 'Innodb_dblwr%'" | awk '{print $1, ($2 > 0 ? "0보다 큼" : 0)}'
```

예상 출력:

<!-- lab: expect -->
```text
doublewrite 파일 2개, 슬롯 1024개(16KiB씩), filled_slots=312
page 4 사본이 dw.ibd의 page 4와 16384바이트 모두 같음: 예
Innodb_dblwr_pages_written 0보다 큼
Innodb_dblwr_writes 0보다 큼
```

두 파일의 칸 1,024개(4MiB + 12MiB) 안에 `dw` 테이블 page 4의 사본이 있고, `.ibd`의 page 4와 16,384바이트가 모두 같습니다. 페이지 클리너는 이 사본을 먼저 쓰고 fsync한 뒤 제자리에 씁니다. 제자리 쓰기 도중 전원이 꺼져 `.ibd` 쪽 체크섬이 틀리면, 재시작 때 이 사본으로 페이지를 바꾼 다음 redo를 적용합니다.

### LAB 2-9. undo 테이블스페이스와 시스템 테이블스페이스의 페이지 지도

```bash
mycp /var/lib/mysql/undo_001 "${LAB_TMP:-/tmp}/undo_001"
mycp /var/lib/mysql/ibdata1 "${LAB_TMP:-/tmp}/ibdata1"
ibf space "${LAB_TMP:-/tmp}/undo_001" --limit 6
ibf space "${LAB_TMP:-/tmp}/ibdata1" --limit 8
```

예상 출력:

<!-- lab: expect -->
```text
파일 undo_001: 16777216 바이트 = 페이지 1024장 (16KiB)
FSP 머리(페이지 0, 38~): space_id=4294967279 (undo 테이블스페이스) size=1024페이지 flags=0x0
  flags 해석: 행 형식 표시 없음, 페이지 16KiB
  page 0: FSP_HDR
  page 1: IBUF_BITMAP
  page 2: INODE
  page 3: RSEG_ARRAY  ← 롤백 세그먼트 목록
  page 4: SYS  ← 롤백 세그먼트 머리(undo 슬롯 1024개)
  page 5: SYS  ← 롤백 세그먼트 머리(undo 슬롯 1024개)
유형별 페이지 수: FSP_HDR 1, IBUF_BITMAP 1, INODE 5, RSEG_ARRAY 1, SYS 128, UNDO_LOG 330, (빈 페이지) 558
파일 ibdata1: 12582912 바이트 = 페이지 768장 (16KiB)
FSP 머리(페이지 0, 38~): space_id=0 (시스템 테이블스페이스) size=768페이지 flags=0x4800
  flags 해석: 행 형식 표시 없음, 페이지 16KiB, 공유 테이블스페이스, SDI 있음
  page 0: FSP_HDR
  page 1: IBUF_BITMAP
  page 2: INODE
  page 3: SYS  ← change buffer 머리
  page 4: INDEX index_id=18446744069414584320 level=0 n_recs=0 prev=- next=-
  page 5: TRX_SYS  ← 트랜잭션 시스템 머리
  page 6: SYS  ← 첫 롤백 세그먼트
  page 7: SYS  ← 데이터 사전 머리
유형별 페이지 수: FSP_HDR 1, IBUF_BITMAP 1, INODE 1, SYS 3, INDEX 1, TRX_SYS 1, SDI 1, UNKNOWN 160, (빈 페이지) 599
```

undo 파일은 page 3의 롤백 세그먼트 목록 뒤에 세그먼트 머리 페이지(`SYS`) 128장을 두고, 실제 undo 레코드는 `UNDO_LOG` 페이지에 씁니다. 공간 ID가 4294967279처럼 큰 것은 undo 공간용으로 따로 떼어 둔 번호 범위이기 때문입니다. `ibdata1`의 page 3~7은 위치가 고정된 시스템 페이지이고, page 4가 change buffer B-트리의 루트입니다(인덱스 ID 18446744069414584320 = `0xFFFFFFFF00000000`). change buffer가 꺼져 있어 레코드는 0개입니다. 유형별 페이지 수의 `UNKNOWN`(유형 13) 160장 가운데 page 64~191의 128장(익스텐트 2개)은 8.0.20 전까지 doublewrite 버퍼로 쓰던 자리입니다. 지금은 doublewrite가 별도 `.dblwr` 파일로 옮겨 가서 비어 있습니다.

### 정리

```bash
myl <<< "DROP TABLE acct, view_demo, dw;"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 커밋 보장은 `innodb_flush_log_at_trx_commit=1` + 저장 장치가 fsync를 지킬 때만 | 0·2는 약 1초 주기 flush, 쓰기 캐시를 거짓 보고하는 장치도 있음 | 운영은 1 유지. 값을 낮추면 손실 허용 범위를 문서화 |
| redo가 가득 차면 쓰기가 느려짐 | 체크포인트 나이가 용량 한계에 닿으면 강제 flush | `innodb_redo_log_capacity`를 쓰기량에 맞게(재시작 없이 변경 가능), `Innodb_redo_log_*` 감시 |
| 버퍼 풀이 작업 데이터보다 작으면 디스크 읽기 폭증 | 캐시 적중률 하락 | `Innodb_buffer_pool_reads` 증가율 감시, 메모리의 50~75% 정도로 설정 |
| RR 읽기 뷰는 첫 SELECT 때 생성 | `START TRANSACTION`만으로는 시점이 고정되지 않음 | 시점을 먼저 고정하려면 `WITH CONSISTENT SNAPSHOT` |
| 일반 SELECT와 `FOR UPDATE`가 다른 값을 볼 수 있음 | 일관된 읽기 vs 현재 읽기 | 읽고 판단해서 쓰는 코드는 판단에 쓰는 읽기를 `FOR UPDATE`로([03](03-locking-transactions.md)) |
| 긴 트랜잭션은 undo를 붙잡음 | purge가 뷰보다 오래된 버전만 지울 수 있음 | `INNODB_TRX`의 `trx_started` 감시, 배치를 잘게 나눔 |
| `ROLLBACK`은 오래 걸릴 수 있음 | 고친 행 수만큼 undo를 거꾸로 적용 | 큰 변경은 나눠서 커밋. 롤백 중 서버를 죽여도 재시작 후 계속 롤백함 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 쓰기가 주기적으로 멈칫함 | 체크포인트 나이가 한계에 닿아 강제 flush | `SHOW ENGINE INNODB STATUS\G`의 `LOG` 절(LSN·체크포인트 차이), redo 용량 |
| 읽기가 점점 느려지고 undo 파일이 큼 | 긴 트랜잭션이 purge를 막음 | `SELECT trx_id, trx_started, trx_mysql_thread_id FROM information_schema.INNODB_TRX ORDER BY trx_started LIMIT 5;` |
| 다른 세션이 커밋한 값이 안 보임 | RR 읽기 뷰가 이미 만들어짐 | 같은 트랜잭션인지 확인, 새 트랜잭션에서 다시 읽기 |
| 재시작 후 시작이 오래 걸림 | 체크포인트 뒤 redo가 많아 복구 적용 | 에러 로그의 `Starting crash recovery`·`Apply batch completed` |
| 디스크 읽기가 많음 | 버퍼 풀 부족 또는 전체 스캔 | `Innodb_buffer_pool_reads` 증가량, [04](04-optimizer-execution.md)의 실행 계획 |

## 확인 문제

1. LAB 2-2 직후 서버 전원이 꺼졌다면 2만 행 UPDATE는 살아남나요? 근거는?
2. RR 트랜잭션에서 `START TRANSACTION` 직후 다른 세션이 커밋한 값은 보이나요?
3. 같은 RR 트랜잭션에서 `SELECT n`은 20, `SELECT n ... FOR UPDATE`는 30이 나왔습니다. 왜 다른가요?
4. history list가 수백만으로 늘었습니다. 무엇부터 확인하나요?

<details><summary>답 보기</summary>

1. 살아남습니다. 커밋 시 redo가 fsync됐으므로(`innodb_flush_log_at_trx_commit=1`), 재시작 때 체크포인트 이후 redo를 다시 적용해 더티였던 페이지 내용을 복구합니다.
2. 첫 일반 SELECT 전에 커밋됐다면 보입니다. RR의 읽기 뷰는 `START TRANSACTION`이 아니라 첫 일반 SELECT 때 만들어집니다.
3. 일반 SELECT는 읽기 뷰 시점의 버전을 undo로 재구성하는 일관된 읽기이고, `FOR UPDATE`는 최신 커밋 버전을 읽고 잠그는 현재 읽기입니다.
4. 가장 오래된 열린 트랜잭션입니다. `information_schema.INNODB_TRX`를 `trx_started` 순으로 보고, 해당 `trx_mysql_thread_id`의 접속(방치된 `BEGIN`, 긴 배치, 덤프)을 찾습니다.

</details>

---

[← 01 저장 구조](01-foundations-storage.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 트랜잭션 →](03-locking-transactions.md)
