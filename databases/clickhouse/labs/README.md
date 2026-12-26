# ClickHouse LAB 도구

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 열 단위 저장이 대량 집계에서 어떤 데이터를 읽게 만드는지 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 범위에 대해 필요한 열을 바꾸고 결과와 read_rows, read_bytes를 나란히 보세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[ClickHouse 코스](../README.md) · [학습 순서](../learning-path.md)

| 파일 | 역할 |
| --- | --- |
| [env.sh](env.sh) | `chq`(SQL → TSV), `chj`(SQL → JSON 한 줄씩), `newid`(쿼리 ID), `qlog`(쿼리 영수증) 함수와 표준 함수 `lab_up`·`lab_check`·`lab_down`. 저장소 루트에서 `source databases/clickhouse/labs/env.sh` |
| [lab.yaml](lab.yaml) | LAB 메타데이터(버전·검증 상태·CI·비교에서 가리는 값) |

## 사용

```bash
source databases/clickhouse/labs/env.sh
lab_up                                           # 기동 + seed 확인
chq "SELECT version()"
lab_check                                        # OK: lab.events 500000행, 쓰기·읽기 정상
lab_down                                         # 컨테이너·볼륨 삭제
```

강의 전체 검증은 저장소 루트에서 공통 러너로 합니다([LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py databases/clickhouse          # 00~07 전체(약 1분), 예상 출력 비교
python3 scripts/lab_run.py databases/clickhouse 04 07    # 일부 강의만
```

강의가 일부러 내는 오류(메모리 한도 241, part 폭증 252, 실패 mutation 등)도 **예상 출력**에 들어 있어서 같은 오류가 나야 통과합니다.

## 검증 기록

| 날짜 | 버전 | 결과 |
| --- | --- | --- |
| 2026-12-06 | ClickHouse 26.8.56.12 (`clickhouse/clickhouse-server:26.8.56.12`), 4 vCPU 컨테이너 | `lab_run.py` 전체 통과(블록 70개(skip 2), 예상 출력 56곳 실측, 연속 2회). 시간·메모리·part 행 수 배분은 `lab.yaml`의 `masks`로 가림 |

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 접수 서버는 균등한데 왜 한 샤드만 바쁠까?](../lessons/08-cluster-operations.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
