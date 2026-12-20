# AgentCore Browser 실습 환경

[8강 목차](README.md) · [가상 서점](labs/bookshop.html) · [실험 기록](labs/validation.md)

## 1. 로컬에서 먼저 실행하기

Python 3.10 이상과 Bash를 준비합니다. 아래 명령은 저장소 루트에서 실행합니다. 설치에는 인터넷 연결이 필요합니다. 각 실습은 저장소의 HTML을 탭에 로드합니다.

<!-- lab: skip reason="개인 가상 환경에 브라우저 의존성을 설치하는 최초 준비" -->
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r ai-agents/agentcore-browser/labs/requirements.txt
python3 -m playwright install chromium
python3 -B ai-agents/agentcore-browser/labs/run.py 1
```

Windows PowerShell에서는 `py -3 -m venv .venv`로 만든 뒤 `.\.venv\Scripts\Activate.ps1`을 실행하고 이후 `python3` 자리에 `python`을 씁니다. 이미 Chrome을 설치했다면 Chromium 설치를 생략하고 실행 명령 끝에 `--channel chrome`을 붙입니다. Edge는 `--channel msedge`를 씁니다.

<!-- lab: skip reason="Playwright와 로컬 브라우저 설치 후 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py all --snapshot lab-workspaces/browser
```

`all`은 로컬 전용입니다. 각 강의가 끝날 때 화면을 저장합니다. 별도 설치 없이 손으로 따라가려면 [브라우저로 여는 가상 서점](labs/bookshop.html)을 사용하세요.

<a id="aws"></a>

## 2. 선택 실습으로 AWS 연결하기

**유료입니다.** [AWS 요금표](https://aws.amazon.com/bedrock/agentcore/pricing/)에서 Browser의 CPU와 메모리 과금 기준을 확인하세요. 녹화와 프로필 저장 등에는 별도 비용이 생길 수 있습니다. `--hold`도 열린 세션에서 기다립니다. 4강은 두 번 시작하며 나머지 명령은 한 번씩 시작합니다. 새 브라우저 리소스를 만드는 단계는 기본 실습에 없습니다.

1. [AWS 환경 준비](../../managed-cloud/aws/environment.md)를 참고해 실습용 계정에서 임시 자격 증명을 사용합니다. 리전 예시는 `us-west-2`입니다. [지원 리전](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html)의 Built-in Tools와 사용할 부가 기능을 확인하세요.
2. [공식 권한 예제](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart.html)와 [서비스 권한표](https://docs.aws.amazon.com/service-authorization/latest/reference/list_bedrock-agentcore.html)를 보고 역할을 확인합니다. 필요한 작업은 아래와 같습니다. 접두사는 `bedrock-agentcore:`입니다.
3. [Playwright 연결 방식](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart-playwright.html)은 원격 Chrome을 사용합니다. 원격만 실행한다면 로컬 Chromium 바이너리를 설치할 필요가 없습니다.

| 목적 | 확인할 작업 |
| --- | --- |
| 시작·자동화·정리 | `StartBrowserSession`, `ConnectBrowserAutomationStream`, `StopBrowserSession` |
| 도구 및 세션 확인 | `GetBrowser`, `ListBrowsers`, `GetBrowserSession`, `ListBrowserSessions` |
| 화면 관찰과 조작 전환 | `ConnectBrowserLiveViewStream`, 제어 변경 시 `UpdateBrowserStream` |

<!-- lab: skip reason="계정과 AWS CLI가 준비된 환경에서 수동 확인" -->
```bash
python3 -m pip install -r ai-agents/agentcore-browser/labs/requirements-aws.txt
aws sts get-caller-identity
aws bedrock-agentcore get-browser-session --generate-cli-skeleton input
```

계정과 역할을 확인하고, SDK와 AWS CLI가 같은 프로필을 사용하도록 설정합니다. 최신 명령이 보이지 않으면 AWS CLI v2의 설치 버전을 확인하세요. 자동화 URL, 임시 서명 헤더, Live View 링크는 공유하지 마세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 2 --aws --region us-west-2 --hold 30
```

실행 중 출력된 세션 ID를 보관하세요. 콘솔에서 같은 리전의 AgentCore → Browsers → 해당 브라우저 → 세션 ID → Live View를 엽니다. `aws.browser.v1`은 AWS 관리형 브라우저입니다. 녹화와 다시 보기는 [6강](lessons/06-replay.md)에서 따로 다룹니다.

<a id="stop"></a>

## 3. 종료 요청과 상태 확인

코드는 세션 수명을 **180초**로 명시하고 예외가 나도 `client.stop()`을 호출하도록 작성했습니다. 브라우저 연결이 끊어졌다고 AWS 세션도 끝났다고 볼 수는 없습니다. 종료 요청 후에도 같은 ID로 상태를 확인합니다. 아래 명령은 Bash 기준이며 실습에서 쓴 리전과 도구 ID로 맞추세요.

<!-- lab: paid tier=cloud -->
```bash
REGION=us-west-2
BROWSER_ID=aws.browser.v1
read -r -p "이번 실습 세션 ID " SESSION_ID
aws bedrock-agentcore get-browser-session --region "$REGION" \
  --browser-identifier "$BROWSER_ID" --session-id "${SESSION_ID:?}" --query status
```

`TERMINATED`면 정리됐습니다. `READY`가 계속되고 본인이 만든 실습 세션임을 확인한 경우에만 다음 명령을 실행합니다. 이미 종료된 세션에는 다시 요청할 필요가 없습니다.

<!-- lab: paid tier=cloud -->
```bash
aws bedrock-agentcore stop-browser-session --region "${REGION:?}" \
  --browser-identifier "${BROWSER_ID:?}" --session-id "${SESSION_ID:?}"
aws bedrock-agentcore get-browser-session --region "$REGION" \
  --browser-identifier "$BROWSER_ID" --session-id "$SESSION_ID" --query status
```

ID를 받기 전에 응답이 유실됐다면 [세션 목록 조회](https://docs.aws.amazon.com/cli/latest/reference/bedrock-agentcore/list-browser-sessions.html)로 생성 시각과 대상 도구를 비교하세요. [조회](https://docs.aws.amazon.com/cli/latest/reference/bedrock-agentcore/get-browser-session.html)와 [종료](https://docs.aws.amazon.com/cli/latest/reference/bedrock-agentcore/stop-browser-session.html)는 하나의 세션을 대상으로 합니다. 사용자 지정 브라우저, 프로필, S3 기록은 세션 종료와 별도로 관리합니다.
