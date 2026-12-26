# Apache Flink 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

- **목적** · 두 시각을 1분 고정 창으로 묶은 결과를 비교합니다.
- **관련 강의** · [00강 주문 시각과 처리 시각](../lessons/00-windows.md)
- **구조** · 2026-12-13, Ubuntu(WSL) Python 3.12.3과 별도의 로컬 Docker 컨테이너를 사용했습니다.
- **제약** · 유한한 입력 두 건입니다. 실제 스트림의 지연이나 관리형 서비스 성능을 측정하지 않습니다.

## 기본 실습

저장소 최상위 폴더에서 실행합니다. [경계값 등 단위 테스트 4개](test_windows.py)와 두 명령 블록의 출력을 확인했습니다.

```bash
python3 -B -m unittest discover -s data-processing/flink/labs
python3 -B scripts/lab_run.py data-processing/flink
```

<a id="flink-sql"></a>

## 실제 Flink SQL로 비교하기

[SQL 파일](orders.sql)은 정오 이후 주문 두 건으로 임시 뷰를 만듭니다. Docker를 실행하고 Bash에서 아래 명령을 사용합니다. 처음에는 이미지를 다운로드합니다. 컨테이너에서 네트워크 연결을 끄고 내장 SQL 클라이언트로 작업을 끝낸 뒤 컨테이너를 자동 정리합니다.

```bash
docker run --rm -i --network none --hostname localhost flink:1.20.2-scala_2.12-java17 bash -c "cat > /tmp/orders.sql && /opt/flink/bin/sql-client.sh -f /tmp/orders.sql" < data-processing/flink/labs/orders.sql
```

Flink 1.20.2와 Java 17로 실행한 결과입니다. 행은 정렬하지 않으므로 표시 순서가 다를 수 있습니다.

| clock_name | window_start | orders_count |
| --- | --- | --- |
| event | 2026-01-01 12:00:00.000 | 1 |
| event | 2026-01-01 12:01:00.000 | 1 |
| processing | 2026-01-01 12:01:00.000 | 2 |

`processing`은 처리 시각을 저장한 열에 붙인 이름입니다. 두 쿼리 모두 기록된 시간 열을 사용합니다. 비어 있는 창은 SQL 결과에 행이 없고 기본 실습은 0을 표시합니다.

AWS Samples 원본은 로컬에서 실행할 때도 Kinesis 스트림이 필요합니다. 이 SQL은 독립적으로 실행하며 스트림을 만들지 않습니다.
