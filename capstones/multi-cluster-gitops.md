# 멀티 클러스터 배포 실전 프로젝트

[1. 서비스 신청과 재시도](developer-platform.md) → **2. 동쪽 시험과 서쪽 배포** → [3. AI 호출과 비용 정산](enterprise-ai-gateway.md)

서점 API를 동쪽에서 먼저 시험합니다. **동쪽에서 주문 100건 중 5건이 실패하면 서쪽에 어떤 버전이 남고 AI 비용은 얼마일까요?**

**배포 실패**를 누른 뒤 동쪽과 서쪽의 최종 버전을 확인하세요. **정상 흐름**과 비교하면 같은 신청이 어느 조건에서 AI 호출까지 이어지는지 보입니다.

<div id="bookstore-flow" data-step="deploy"><a href="https://oct28-yjkim.github.io/engineering-foundations-lab/capstones/multi-cluster-gitops/#bookstore-flow">브라우저에서 서점 실습 열기</a> · 아래 표와 명령으로도 결과를 확인할 수 있습니다.</div>

단계별 카드를 누르면 선택한 조건이 유지됩니다. 화면은 Python과 SQLite로 미리 실행한 216가지 결과를 보여 줍니다. **실행 기록과 전달된 JSON 보기**에서 같은 조건의 명령과 원본 데이터를 확인하세요. 클러스터와 AI 요청은 가상입니다.

## 첫 단계의 신청을 실제로 읽는 지점

배포 단계는 저장된 `plan.service.replicas`와 `approval.digest`를 읽습니다. 신청서가 없거나 대장만 있으면 먼저 멈춥니다. 승인한 계획과 후보의 식별값이 다르면 동쪽 시험을 시작하지 않습니다.

### 1. 자리 하나로 소형과 중형을 비교하기

이 예제의 CPU 사용률은 90%, 목표는 60%입니다. 필요한 복제본은 현재 개수에 90 ÷ 60을 곱해 올림합니다. **자리 부족**을 누르고 크기만 바꾸세요.

| 신청 | 현재 | 목표 | 추가로 필요한 자리 | 빈자리 1개일 때 |
| --- | ---: | ---: | ---: | --- |
| 중형 | 3 | 5 | 2 | 한 자리 부족, 시험 중단 |
| 소형 | 1 | 2 | 1 | 동쪽에서 시험 가능 |

노드 배치를 단순화한 예입니다. 실제 클러스터에서는 요청량, 구역, 저장소 조건까지 확인해야 합니다.

### 2. 동쪽에서 시험하고 서쪽을 보호하기

후보 요청 수가 최소 50건이고 오류가 3% 이하여야 두 구역 모두 v2로 전환합니다. 아래의 수치는 가상 요청 기록입니다.

| 배포 검사 | 판단과 이유 | 동쪽 | 서쪽 | v2 호출 가능 |
| --- | --- | --- | --- | --- |
| 100건 중 1건 실패 | 1%로 통과 | v2 | v2 | 가능 |
| 100건 중 5건 실패 | 5%로 중단 | v1으로 복귀 | v1 | 불가 |
| 49건만 관측 | 오류가 없어도 표본 부족 | 후보 시험 유지 | v1 | 불가 |
| 승인본 불일치 | 시험 전에 중단 | v1 | v1 | 불가 |

### 3. 정산 단계가 읽는 값

성공한 경우만 `artifacts.release`가 만들어집니다. 이 기록에는 서쪽 버전, 두 구역의 상태, 목표 복제본 수, 신청 단계에서 허용한 모델 목록과 승인 식별값이 들어갑니다. 서쪽 v1은 기존 서비스를 계속 제공하지만 이번 v2 상담 기능은 제공하지 않습니다.

**반례**　오류율 0%인 49건과 1%인 100건 중 무엇을 확대할까요? 표본 기준을 충족하는 두 번째 경우에만 배포 기록이 생깁니다.

## 먼저 로컬에서 확인하기

[저장소를 내려받고](../foundations/preparation.md) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 같은 자리에 신청 크기만 바꿉니다. 첫 결과의 `missing`은 1이고 두 번째의 `missing`은 0입니다. 두 번째에만 `release`가 있어야 합니다.

```bash
python3 -B capstones/flow.py --slots 1 --size medium
python3 -B capstones/flow.py --slots 1 --size small
```

### 한 신청을 다음 단계로 넘기기

아래 명령은 같은 SQLite 파일에서 실행 ID `books-42`의 기록을 이어 읽습니다. 앞 페이지에서 끝낸 단계는 건너뛰어도 됩니다. 같은 명령을 다시 실행하면 저장된 결과가 나옵니다.

```bash
python3 -B capstones/flow.py apply --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py deploy --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py show --db lab-workspaces/books.sqlite --run books-42
```

`artifacts.approval.digest`와 `artifacts.release.digest`를 비교하세요. [다음 단계](enterprise-ai-gateway.md)에서 이 배포 기록으로 `serve`를 실행합니다.

## 8주 동안 확장하기

| 기간 | 직접 해 볼 일 |
| --- | --- |
| 1~2주 | 승인값, 두 구역의 버전, 요청 건수와 오류율, 배포 기록 유무를 한 줄로 남깁니다. |
| 3~4주 | 동쪽 표본을 49건과 50건으로 바꿔 검사합니다. 정확히 3%인 100건 중 3건과 4건일 때의 차이도 확인하세요. |
| 5~6주 | 서쪽에서 상태 보고가 오지 않는 경우를 추가합니다. 동쪽이 통과해도 서쪽 배포를 확정하지 못하게 하고 원복 절차를 기록하세요. |
| 7~8주 | 정상·실패 두 경우의 JSON을 비교합니다. 다음 단계에 미친 영향과 복구 조건을 [설계 결정 기록](../foundations/templates/design-review.md)에 남깁니다. |

## 발표 전에

**동쪽에서 원복한 직후 동기화를 다시 시작하면 어느 버전을 기준으로 삼아야 할까요?** [검사 코드](test_flow.py)에서 해당 조건을 찾고 `python3 -B capstones/test_flow.py`로 확인하세요.

[실전 프로젝트](README.md) · [표본에 따른 출시 판단](../platform-engineering/gitops/lessons/03-gate.md) · [파드 수와 수용량](../platform-engineering/kubernetes/lessons/02-scaling.md) · [세 단계 실행 코드](flow.py)
