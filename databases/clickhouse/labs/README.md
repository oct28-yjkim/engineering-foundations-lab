# ClickHouse LAB 도구

[ClickHouse 코스](../README.md) · [학습 순서](../learning-path.md)

| 파일 | 역할 |
| --- | --- |
| [env.sh](env.sh) | `chq`(SQL → TSV), `chj`(SQL → JSON 한 줄씩), `newid`(쿼리 ID), `qlog`(쿼리 영수증) 함수. 저장소 루트에서 `source databases/clickhouse/labs/env.sh` |
| [run_lessons.py](run_lessons.py) | 강의 00~07의 `bash` 블록을 순서대로 실행하고 `Code: NNN` 오류 줄을 요약 |

## 사용

```bash
docker compose -f databases/clickhouse/compose.yaml up -d --wait clickhouse
source databases/clickhouse/labs/env.sh
chq "SELECT version()"
python3 -I databases/clickhouse/labs/run_lessons.py 00 07   # 강의 일부만 검증
```

`run_lessons.py`가 보여 주는 오류는 대부분 강의가 일부러 내는 오류입니다(메모리 한도 241, part 폭증 252, 실패 mutation 등). 강의 본문의 예상 출력과 대조합니다.

## 검증 기록

| 날짜 | 버전 | 결과 |
| --- | --- | --- |
| 2026-12-06 | ClickHouse 26.8.56.12 (`clickhouse/clickhouse-server:26.8`, Docker Hub에서 정상 수신), 4 vCPU·16 GiB 컨테이너 | 강의 00~07 bash 블록 전체 실행. 나온 오류는 모두 강의가 의도한 것(00: 60, 03: 241·394, 04: 48, 05: 344, 06: 191, 07: 252·6) |
