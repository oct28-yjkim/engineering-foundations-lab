# AWS 운영 심화 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

- **목적** · 주문 처리 과정의 수치와 저장 결과를 독립적인 기댓값과 대조합니다.
- **관련 강의** · [강의와 실습 순서](../README.md)
- **구조** · 2026-12-13, Ubuntu(WSL) Python 3.12.3, SQLite 3.45.1. 강의마다 같은 PC에서 별도 명령으로 실행했습니다.
- **제약** · AWS 리소스를 생성하거나 외부 서비스를 호출하지 않았습니다. 표의 값은 로컬 예제의 결과입니다.

| 강의 | 확인한 결과 | 범위 |
| --- | --- | --- |
| 23 | 100건이 한꺼번에 미적중했을 때 SELECT 100·1·4회 | SQLite SQL 실행과 앱별 작업 목록 모형 |
| 24 | 6,000건 적체, 초당 120건으로 재개하면 300초 후 해소 | 초 단위 선입선출 계산 |
| 25 | 키로만 읽으면 보고서 1개, 버전을 고정하면 18,000원과 21,000원 두 개 | 메모리 CSV와 합성 알림 |
| 26 | 전송 누락, 중복 전달, 별도 취소와 두 트랜잭션의 실패 시 롤백 | SQLite SQL 실행과 큐 목록 |
| 27 | 전체 5,000밀리초 중 대기 4,800 또는 워커 작업 4,840밀리초 | 합성 시각 기록 |
| 28 | A 900건일 때 B 대기 p95가 9,940에서 1,890밀리초로 변화 | 고정 작업 길이와 교대 배정 모형 |
| 29 | 예약 성공 2건과 1건, 두 경우 모두 잔량 0 | SQLite와 선택 실습 DynamoDB Local |
| 30 | 거절을 두 번 받아도 재고 1, 보상 중 오류 시 예약 상태 유지 | SQLite와 실패 주입 |
| 31 | 기존 배송 계산은 3건 중 1건, 변경 후 3건 일치 | 소비자 함수와 고정된 기대 수량 |
| 32 | 가시성 30·60초는 권장값 미달, 61초는 충족 | 템플릿 속성 검사와 별도의 CDK 합성 |

## 다시 확인하기

저장소 최상위 폴더에서 실행합니다. 첫 명령은 표준 라이브러리만 사용합니다. 두 번째는 [공통 러너](../../../foundations/lab-standard.md) 환경이 필요합니다.

```bash
python3 -B -m unittest discover -s managed-cloud/aws-reliability/labs -p 'test_*.py'
python3 -B scripts/lab_run.py managed-cloud/aws-reliability
```

단위 테스트 28개와 강의의 명령 블록 20개가 통과했습니다. 공통 러너가 예상 출력과 실행 결과를 대조했습니다. 출력 불일치, 실행 실패와 건너뛴 블록은 모두 0개입니다. Windows의 Python 3.12.14에서도 단위 테스트를 실행했습니다.

<a id="dynamo-local"></a>

## DynamoDB Local로 조건부 갱신 확인하기

선택 실습입니다. Docker가 실행되는 Linux 또는 WSL의 Bash에서 저장소 최상위 폴더로 이동합니다. 가상 환경에 Boto3 1.40.60을 설치하고 아래 블록을 실행합니다. 컨테이너는 루프백 주소의 임시 포트만 사용합니다. [검증 코드](dynamo_local.py)는 임시 테이블 하나만 만들고 정리합니다.

```bash
venv=$(mktemp -d)
python3 -m venv "$venv"
source "$venv/bin/activate"
python3 -m pip install boto3==1.40.60
(
set -eu
cid=$(docker run -d --rm -p 127.0.0.1::8000 amazon/dynamodb-local:3.0.0 -jar DynamoDBLocal.jar -inMemory -sharedDb)
trap 'docker stop "$cid" >/dev/null' EXIT
addr=$(docker port "$cid" 8000/tcp)
python3 -B managed-cloud/aws-reliability/labs/dynamo_local.py "${addr##*:}"
)
```

DynamoDB Local 3.0.0에서 두 번 읽은 뒤 같은 버전으로 두 번 썼습니다. 첫 요청은 성공했고 두 번째 요청은 조건 불일치로 거절됐습니다. 최종 출력은 `accepted conflict left=0 version=1`입니다.

<a id="cdk-local"></a>

## AWS CDK 템플릿 합성

Node.js 24와 Python 3.12, aws-cdk-lib 2.220.0으로 [합성 코드](cdk_local.py)를 실행했습니다. 별도의 Python 가상 환경에서 진행하세요. 예제의 역할 ARN은 가상 값이며 배포하지 않습니다.

```bash
python3 -m pip install aws-cdk-lib==2.220.0
python3 -B managed-cloud/aws-reliability/labs/cdk_local.py
```

세 줄에서 차례로 큐 가시성, 운영 권장값, 연결 시간 요건, 재시도 여유 충족 여부를 읽습니다.

```text
cdk 30 61 True False
cdk 60 61 True False
cdk 61 61 True True
```

두 선택 실습은 수동으로 확인했습니다. 기본 자동 검사에는 외부 패키지와 Docker가 필요 없습니다.
