# 개발자 플랫폼 실전 프로젝트

**1. 서비스 신청과 재시도** → [2. 동쪽 시험과 서쪽 배포](multi-cluster-gitops.md) → [3. AI 호출과 비용 정산](enterprise-ai-gateway.md)

가상 서점이 상품 상담 기능을 추가하려고 합니다. 카탈로그를 만든 직후 작업자가 멈췄습니다. **신청서를 다시 보냈을 때 배포할 서비스가 정확히 하나만 생길까요?**

**신청 중단**을 눌러 보세요. 대장만 남으면 배포와 정산도 멈춥니다. **정상 흐름**을 누르면 같은 신청을 재시도한 결과와 마지막 추가 쓰기 횟수가 보입니다.

<div id="bookstore-flow" data-step="apply"><a href="https://oct28-yjkim.github.io/engineering-foundations-lab/capstones/developer-platform/#bookstore-flow">브라우저에서 서점 실습 열기</a> · 아래 표와 명령으로도 결과를 확인할 수 있습니다.</div>

단계별 카드를 누르면 선택한 조건이 유지됩니다. 화면은 Python과 SQLite로 미리 실행한 216가지 결과를 보여 줍니다. **실행 기록과 전달된 JSON 보기**에서 같은 조건의 명령과 원본 데이터를 확인하세요. 클러스터와 AI 요청은 가상입니다.

## 왜 신청이 끝나야 배포를 시작할 수 있을까요?

`books` 팀의 배포 역할에는 자기 팀의 애플리케이션을 변경할 권한만 있습니다. 신청이 허용되면 서비스 이름은 `books-catalog`로 정해집니다. 담당 그룹을 나타내는 카탈로그와, 몇 개를 실행할지 정하는 배포 명세는 별개로 저장됩니다.

| 시도 | 읽은 상태 | 새로 기록한 항목 | 배포 가능 여부 |
| --- | --- | --- | --- |
| 첫 신청 | 비어 있음 | 서비스 대장 `component` | 명세를 쓰기 전에 작업 중단 |
| 같은 키로 재시도 | 이미 등록된 대장 | 배포 명세 `deployment` | 두 항목이 모여 계획 생성 |
| 같은 키로 재확인 | 대장과 명세 | 없음 | 같은 계획 유지 |

이 실습에서는 작업 중단 지점을 코드로 재현합니다. 첫 시도에서 대장을 읽을 수 있어도 **배포 명세와 승인 기록이 모두 있어야** 다음 단계에서 v2를 검토할 수 있습니다. 실제 프로세스를 강제 종료하는 실험은 아닙니다.

### 결과에서 찾아야 할 세 값

1. **신청 처리**를 **권한 없는 팀**으로 바꾸면 대상이 `orders`가 됩니다. `artifacts`가 비어 있어야 합니다.
2. **등록 직후 중단**을 선택하면 `component`만 남고 배포 계획은 없습니다. 이때 서쪽은 시험조차 시작할 수 없습니다.
3. **중단 후 재시도**를 선택하고 서비스 크기를 바꿔 보세요. `deployment.replicas`가 3에서 1로 바뀌면 승인 대상인 `plan`의 식별값도 달라집니다.

### 다음 단계에 전달하는 값

```json
{
  "service": {"namespace": "books", "name": "books-catalog", "replicas": 3},
  "revision": "v2",
  "models": ["primary", "backup"]
}
```

위 내용이 `artifacts.plan`입니다. 이 계획을 정렬해 직렬화한 뒤 계산한 값이 `artifacts.approval.digest`에 기록됩니다. 뒤에서 계획과 후보를 비교할 수 있도록 만든 실습용 승인 기록입니다. 실제 이미지 서명이나 사람의 승인을 대신하지 않습니다.

**반례**　같은 신청 ID에 다른 크기를 넣으면 기존 신청을 조용히 바꾸지 않고 충돌로 처리합니다. 의도적인 변경은 새 실행 ID로 비교하세요.

## 먼저 로컬에서 확인하기

[저장소를 내려받고](../foundations/preparation.md) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 신청 직후 중단과 정상 재시도를 각각 실행합니다. 두 번째 출력에서 `writes`의 마지막 배열이 비어 있는지 확인하세요.

```bash
python3 -B capstones/flow.py --access stop
python3 -B capstones/flow.py --access retry
```

### 한 신청을 다음 단계로 넘기기

아래 명령은 같은 SQLite 파일에서 실행 ID `books-42`의 기록을 이어 읽습니다. 앞 페이지에서 끝낸 단계는 건너뛰어도 됩니다. 같은 명령을 다시 실행하면 저장된 결과가 나옵니다.

```bash
python3 -B capstones/flow.py apply --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py show --db lab-workspaces/books.sqlite --run books-42
```

`artifacts`에서 서비스 대장과 명세를 찾고 승인 식별값을 복사하세요. [다음 단계](multi-cluster-gitops.md)에서 같은 파일로 `deploy`를 실행하면 후보와 비교할 수 있습니다.

## 8주 동안 확장하기

| 기간 | 직접 해 볼 일 |
| --- | --- |
| 1~2주 | 서비스 대장만 기록된 시점과 완성된 명세를 비교하고, 재시도 때 대장이 중복되지 않았다는 증거를 적습니다. |
| 3~4주 | 대장이 두 번 생성되면 실패하는 검사를 작성합니다. 다른 팀이 같은 이름을 요청하면 어느 키로 구분할지 결정하세요. |
| 5~6주 | 두 작업자가 같은 신청서를 동시에 처리해도 배포 명세가 하나인지 검증합니다. |
| 7~8주 | 정상·실패 두 경우의 JSON을 비교합니다. 다음 단계에 미친 영향과 복구 조건을 [설계 결정 기록](../foundations/templates/design-review.md)에 남깁니다. |

## 발표 전에

**같은 신청을 재시도할 때 어떤 기록이 있어야 중복 생성을 피할까요?** [검사 코드](test_flow.py)에서 해당 조건을 찾고 `python3 -B capstones/test_flow.py`로 확인하세요.

[실전 프로젝트](README.md) · [셀프서비스 신청](../platform-engineering/self-service/lessons/02-resume.md) · [역할의 범위](../identity/workload-identity/lessons/02-scope.md) · [세 단계 실행 코드](flow.py)
