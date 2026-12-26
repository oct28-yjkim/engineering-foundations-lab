# Qdrant LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 벡터 유사도가 높아도 필터 조건에 따라 후보와 순위가 달라지는 이유를 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 벡터로 검색한 뒤 팀 조건을 추가합니다. 결과 ID와 점수, 허용되지 않은 팀의 혼입 여부를 확인하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[과정](../README.md) · [환경](../environment.md) · [운영 신호](../operations.md) · [기능 지도](../feature-map.md) · [검증 기록](validation.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 강의 00~07의 LAB을 실제 Qdrant 1.19.1 서버에서 복사해 실행하고, 출력이 강의의 예상 출력과 같은지 확인합니다. |
| 관련 강의 | [00 개요](../lessons/00-overview-first-search.md) ~ [07 분산](../lessons/07-distributed.md). LAB은 모두 강의 본문 `## 5. LAB` 칸에 있습니다. |
| 구조 | 단일 노드는 [강의 00 그림 0-1](../lessons/00-overview-first-search.md#2-구조), 3노드는 [강의 07 그림 7-1](../lessons/07-distributed.md#2-구조). |
| 제약 | 노트북 한 대의 Docker. 합성 데이터만 쓰고 인증은 06강 LAB 6-4의 별도 컨테이너에서만 켭니다. 비용 $0, 이미지 다운로드 약 80MB(풀면 약 290MB), 이미지를 받은 뒤 전체 실행 약 1분. |

## 1. 준비

Ubuntu 24.04 또는 Amazon Linux 2023에 `bash`, `docker`(Compose 플러그인 포함), `python3`, `curl`, `jq`가 있으면 됩니다. Windows는 WSL2 Ubuntu에서 실행합니다. 리포 루트에서 시작합니다.

```bash
source search/qdrant/labs/env.sh
lab_up        # compose.yaml로 단일 노드를 띄우고 /readyz를 기다림
lab_check     # 버전 1.19.1, 포트 16333 확인
```

`env.sh`가 만드는 함수는 [과정 README의 LAB 환경 표](../README.md)에 정리되어 있습니다. 자주 쓰는 것은 `qd METHOD 경로 [JSON]`(REST 호출, 응답의 `time` 제거), `qd_new`(실행마다 새 컬렉션 이름), `qd_fixture 이름`(점 6개 고정 데이터)입니다.

## 2. LAB 지도

| 강의 | LAB | 확인하는 것 | 서버 |
| --- | --- | --- | --- |
| [00](../lessons/00-overview-first-search.md) | 0-1~0-5 | 서버 기동, 컬렉션·포인트, 유사도 검색과 필터, 상태 읽기, 통합 점검 스크립트 | 단일 |
| [01](../lessons/01-vectors-distance.md) | 1-1~1-5 | 네 가지 거리, Cosine 정규화, named vector·uint8, 쓰기·검색 오류, 멀티벡터 MaxSim | 단일 |
| [02](../lessons/02-payload-filter.md) | 2-1~2-5 | must·should·must_not, 타입 불일치 0건, nested, 빈 값 구분, 페이로드 인덱스·facet | 단일 |
| [03](../lessons/03-write-path-storage.md) | 3-1~3-5 | wait, 조건부 쓰기, 페이로드 갱신·삭제, 저장 디렉터리, 강제 종료 뒤 WAL 재생 | 단일 |
| [04](../lessons/04-hnsw-quantization.md) | 4-1~4-4 | full scan 임계값, hnsw_ef와 recall, 엉성한 그래프, int8 양자화 크기·근사 점수 | 단일 |
| [05](../lessons/05-query-api.md) | 5-1~5-6 | dense·sparse, RRF·DBSF, 재순위, group_by, recommend, formula | 단일 |
| [06](../lessons/06-operations-features.md) | 6-1~6-4 | strict mode, 별칭 전환, 스냅샷 복원, API 키·JWT | 단일 + 인증 컨테이너 |
| [07](../lessons/07-distributed.md) | 7-1~7-5 | 3노드 피어, 샤드×복제본, 노드 정지 중 쓰기·읽기 일관성, 복귀 | 3노드 |
| [07 심화](proxy.md) | 7-6 | 공용 LB·READ/WRITE 프록시·API 경로 분기와 개별 장애 | 3노드 + HAProxy 3개, 별도 실행 |

07강은 `compose.cluster.yaml`의 독립 3노드(호스트 포트 16343~16345, 컨테이너 합계 3GiB·3CPU)를 씁니다. 단일 노드 파일과 합치지 않습니다.

[LAB 7-6](proxy.md)은 07강 서버를 종료한 뒤 `python3 search/qdrant/labs/proxy/run.py`로 따로 실행합니다. 기본 강의 러너에는 포함되지 않습니다.

## 3. 러너로 한 번에 확인

강의의 `<!-- lab: expect -->` 블록은 공통 러너가 실제 출력과 비교합니다. 리포 루트에서 실행합니다.

```bash
python3 scripts/lab_run.py search/qdrant            # 강의 00~07 전체(띄우기·정리 포함)
python3 scripts/lab_run.py search/qdrant 04         # 한 강의만
python3 scripts/lab_run.py search/qdrant 05 --no-up --no-down   # 이미 띄운 서버에서
```

비교 규칙은 [LAB 표준](../../../foundations/lab-standard.md)을 따릅니다. 실행마다 바뀌는 컬렉션 이름은 `efl_qdrant_<RUN>`으로 가립니다(`lab.yaml`의 `runner.masks`). 04강 recall처럼 실행마다 ±0.03 흔들리는 값은 정규식으로 범위만 비교하고, 실제 숫자는 강의의 "출력 예시"에 남깁니다.

## 4. 통합 점검 스크립트 qdrant_lab.py

00강 LAB 0-5에서 쓰는 `qdrant_lab.py`는 강의 LAB과 별도로 같은 6점 데이터를 처음부터 검사하는 스크립트입니다. 표준 라이브러리만 씁니다.

| scenario | 하는 일 |
| --- | --- |
| basics | 새 컬렉션, `wait=true` 쓰기, exact count 6, dense·tenant 필터 순위와 점수 |
| features | 페이로드 인덱스 전후 결과 동일, sparse·RRF 검산, 갱신·원복, 삭제·재삽입 |
| incidents | 잘못된 차원 400 → 복구, 문자열 rating 필터 0건 → 정수로 수정, 잘못된 벡터 이름 400 |
| all | 위 전체와 최종 6점 복구 검증 |

- `--plan`(기본)은 서버를 부르지 않고 만들 이름과 요청만 출력합니다.
- 대상은 `http://127.0.0.1:16333`만 받습니다. 원격 URL·API 키·기존 컬렉션 이름은 받지 않습니다.
- 요청 최대 64개, 실행 180초. 만든 컬렉션은 지우지 않으므로 `lab_down`으로 정리합니다.

```bash
python3 -B search/qdrant/labs/qdrant_lab.py --plan --scenario all
```

네트워크 없이 스크립트 계약만 확인하는 단위 테스트입니다(가짜 전송 계층, 실제 서버 미사용).

```bash
python3 -B -m unittest discover -s search/qdrant/labs -p 'test_*.py'
```

## 5. 정리

```bash
lab_down      # 단일 노드·3노드·인증 컨테이너와 볼륨을 지우고 남은 개수를 출력
```

`lab_down`은 라벨 `efl.lab=qdrant`가 붙은 컨테이너가 0개인지 확인합니다. 07강을 중간에 멈췄다면 `$QDCC down -v`로 3노드 볼륨도 지웁니다.

## 6. 다른 LAB 문서

| 문서 | 내용 |
| --- | --- |
| [benchmark.md](benchmark.md) | ANN-Benchmarks 방식 recall↔QPS 측정. 기본 러너에서 빠지고 따로 실행합니다. |
| [advanced.md](advanced.md) | 옛 "고급 기능" 절차가 어느 강의 LAB으로 옮겨졌는지 안내 |
| [cluster.md](cluster.md) | 옛 "3노드" 절차가 07강으로 옮겨졌음을 안내 |
| [validation.md](validation.md) | 실측 기록 |

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?](../lessons/08-placement-and-transfer.md)

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)
