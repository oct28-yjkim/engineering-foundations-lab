# Bedrock 서점 실습 환경

[학습 지도](README.md) · [입문 문제](labs/basics.md) · [검증 기록](labs/validation.md)

## 1. AWS 계정 없이 시작하기

[저장소](https://github.com/oct28-yjkim/engineering-foundations-lab)를 내려받고 최상위 폴더에서 Python 3.10 이상으로 실행합니다. Windows에서는 `python3` 대신 `py -3`를 써도 됩니다. 아래 명령은 AWS 자격 증명과 인터넷 연결을 사용하지 않습니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 05
python3 -B managed-cloud/bedrock/labs/shop.py 05 --request
```

첫 명령은 가상 주문 B-102의 기한을 3일, 7일, 문자열 ‘3’으로 바꿔 보며 각각 안내·검토·형식 오류로 분류합니다. 두 번째는 SDK에 전달할 JSON을 출력합니다. `--request`는 전송 기능이 없습니다.

### 기능별 실습 57편 실행하기

[AgentCore 실전 9강](README.md#agentcore)부터 읽는다면 아래 두 요청을 비교하세요. 첫 번째는 도구 검색, 두 번째는 대상 목록과 호출에 쓰이는 데이터입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 37a
python3 -B managed-cloud/bedrock/labs/inspect_request.py 37b
```

각 글의 첫 실습은 Bash에서 Python 예제를 바로 실행합니다. PowerShell에서는 `python3 - <<'PY'`와 마지막 `PY` 사이의 Python 본문만 복사해 파일로 저장한 뒤 `py -3 파일명.py`로 실행할 수 있습니다. 두 번째 실습은 위 명령의 마지막 강의 번호를 바꿔 실행하세요.

- `service`가 `example`인 항목은 앱 설정, 분석용 표, SDK 외부의 프로토콜 예시입니다.
- 나머지 항목은 SDK 클라이언트·작업 이름·입력 필드를 보여 줍니다. 프로그램은 파일만 읽으며 API로 전송하지 않습니다.
- 리소스 식별자와 ARN은 가상의 값입니다. 실제 사용 전 모델과 리전, 매개변수 제한, 권한과 비용을 확인하세요. `Create`와 `Start`로 시작하는 요청은 실제로 전송하면 리소스를 만들거나 작업을 시작할 수 있습니다.

[기능별 실습과 결과 목록](labs/validation.md#cases)에서 비교할 판정과 출력 예시를 찾을 수 있습니다.

## 2. 검색 요청 바꾸기

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 09 --request --version 3
python3 -B managed-cloud/bedrock/labs/shop.py 09 --request --managed --version 3
```

두 요청은 모두 3판을 찾습니다. 첫 번째는 고객 관리형 벡터 지식 기반, 두 번째는 관리형 지식 기반에 맞춘 검색 설정입니다. [09강의 로컬 후보](lessons/09-filter.md#result)에 3판이 없을 때는 안내를 보류합니다.

| 강의 | SDK 클라이언트 | 메서드 | 실제 연결 전에 확인할 사항 |
| --- | --- | --- | --- |
| 05, 37 | `bedrock-runtime` | `converse` | 구조화 출력 또는 도구 호출 지원 모델과 리전 |
| 09, 10 | `bedrock-agent-runtime` | `retrieve` | 지식 기반 ID, 동기화 완료, 메타데이터 형식 |
| 11 | `bedrock-agent-runtime` | `retrieve_and_generate` | 지식 기반 ID, 사용할 모델 ARN과 접근 권한 |
| 20, 21 | `bedrock-runtime` | `apply_guardrail` | 가드레일 ID와 버전, 언어, 필터 설정 |
| 25 | `bedrock-runtime` | `count_tokens` | 대상 모델의 지원 여부와 실제 입력 |

[Browser 02강](../../ai-agents/agentcore-browser/lessons/02-remote-session.md)의 로컬 실행 결과가 있으면 [37강](lessons/37-tools.md)에서 직접 연결할 수 있습니다. 이 단계에만 Playwright와 브라우저가 필요합니다.

## 3. 선택 실습 · 구조화 출력 한 건을 AWS로 보내기

**여기부터 모델 사용료가 발생할 수 있습니다.** 테스트 계정에서 [구조화 출력 지원 모델](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html)과 [요금](https://aws.amazon.com/bedrock/pricing/)을 확인하세요. 해당 모델을 호출할 수 있는 임시 자격 증명과 최신 Boto3를 준비합니다. `AWS_REGION`과 `BEDROCK_MODEL_ID`를 본인이 쓸 값으로 설정하고 `RUN_BEDROCK`을 `yes`로 지정한 경우에만 실행됩니다. 이 블록은 자동 실습에서 제외합니다.

<!-- lab: paid tier=cloud -->
```bash
python3 -B - <<'PY'
import json
import os
import sys
if os.getenv("RUN_BEDROCK") != "yes":
    raise SystemExit("set RUN_BEDROCK=yes to make a paid request")
import boto3
from botocore.config import Config
sys.path.insert(0, "managed-cloud/bedrock/labs")
from shop import request, decision

args = request("05")
args["modelId"] = os.environ["BEDROCK_MODEL_ID"]
args["inferenceConfig"] = {"maxTokens": 512}
client = boto3.client("bedrock-runtime", region_name=os.environ["AWS_REGION"],
                      config=Config(retries={"total_max_attempts": 1}))
reply = client.converse(**args)
if reply.get("stopReason") != "end_turn":
    raise SystemExit("review: incomplete response")
parts = reply["output"]["message"]["content"]
text = "".join(part.get("text", "") for part in parts)
try:
    verdict = decision(json.loads(text))
except json.JSONDecodeError:
    verdict = "invalid"
print(verdict, reply.get("usage", {}))
PY
```

종료 사유, 검증 결과와 사용량을 비교하세요. `review`가 나오면 [05강](lessons/05-schema.md)에서 기한과 규정 ID를 대조합니다. 실습을 마치면 `RUN_BEDROCK` 설정을 해제합니다. 위 예시는 새 지식 기반이나 브라우저 세션을 만들지 않습니다. [Converse 요청·응답 형식](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html)을 참고하세요.

## 4. 다시 검사하기

```bash
python3 -B -m unittest discover -s managed-cloud/bedrock/labs -p 'test_*.py'
```

Botocore가 없으면 SDK 형식 검사 두 건을 건너뜁니다. 검증에 사용한 버전은 [실행 기록](labs/validation.md)에서 확인할 수 있습니다.
