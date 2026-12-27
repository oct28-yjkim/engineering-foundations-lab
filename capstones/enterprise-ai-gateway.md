# 공용 AI 게이트웨이 실전 프로젝트

[1. 서비스 신청과 재시도](developer-platform.md) → [2. 동쪽 시험과 서쪽 배포](multi-cluster-gitops.md) → **3. AI 호출과 비용 정산**

서쪽에 배포된 v2가 상품 상담 요청을 받았습니다. **모델을 한 번 호출했는데 청구 알림이 두 번 도착하고, 그사이 사용자 권한까지 회수됐다면 얼마를 기록해야 할까요?**

**정상 흐름**에서 호출 1건과 청구 알림 2건을 비교해 보세요. **권한 회수**를 선택하면 이번에는 호출 전에 권한을 확인하므로 비용이 0점입니다.

<div id="bookstore-flow" data-step="serve"><a href="https://oct28-yjkim.github.io/engineering-foundations-lab/capstones/enterprise-ai-gateway/#bookstore-flow">브라우저에서 서점 실습 열기</a> · 아래 표와 명령으로도 결과를 확인할 수 있습니다.</div>

단계별 카드를 누르면 선택한 조건이 유지됩니다. 화면은 Python과 SQLite로 미리 실행한 216가지 결과를 보여 줍니다. **실행 기록과 전달된 JSON 보기**에서 같은 조건의 명령과 원본 데이터를 확인하세요. 클러스터와 AI 요청은 가상입니다.

## 먼저 어느 버전이 요청을 처리했는지 확인합니다

첫 단계에서 허용한 모델은 `primary`와 `backup`입니다. 두 번째 단계가 기록한 `release.versions.west`가 v2여야 상담 기능을 사용합니다. 배포가 멈추면 모델을 선택하지 않습니다. 요청이 등록된 서비스, 허용 목록과 승인한 계획의 식별값도 대조합니다.

### 1. 똑같이 0점인데 원인이 세 가지라면

| 조건 | 마지막으로 통과한 지점 | 호출하지 않은 이유 |
| --- | --- | --- |
| 배포 실패 | 신청 | 서쪽이 v1이어서 상담 요청을 받지 않음 |
| 접근 회수 | v2 배포 | 7분부터 기존 세션 사용도 거절 |
| 잔액 5점 | 세션 확인 | 승인된 예비 모델은 6점이 필요함 |

주 모델은 장애 상태라고 가정합니다. 외부 모델 가격은 1점이지만 승인 목록에 없습니다. 정상 조건에서는 6점을 사용할 수 있으므로 예비 모델을 고릅니다. 점수는 연습용이며 실제 공급자 요금이 아닙니다.

### 2. 호출 시각과 청구 시각을 분리하기

| 경과 시간 | 사건 | 새 원장 행 | 누적 비용 |
| --- | --- | ---: | ---: |
| 4분 | 허용된 예비 모델 호출 | 0 | 0점 |
| 5분 | 새 세션 발급 중단 | 0 | 0점 |
| 7분 | 기존 세션도 차단 | 0 | 0점 |
| 8분 | 4분에 사용한 금액의 첫 알림 | 1 | 6점 |
| 8분 | 같은 시도의 알림 재전송 | 0 | 6점 |

권한 회수는 이후의 호출을 막습니다. 이미 완료된 호출의 정산은 남아야 합니다. `artifacts.receipt`에서 팀, 실행 ID, 시도 ID, 버전, 확정 금액을 읽어 보세요.

### 3. 중복 기록이 생기지 않는 이유

SQLite의 `charges` 표는 실행·팀·요청·시도를 묶어 고유 키로 사용합니다. 두 알림을 각각 넣어도 행은 하나입니다. 별도로 AI 과정의 정산 함수로 집계한 합계와 대조합니다.

**반례**　두 알림의 금액이 다르면 단순 중복으로 처리할 수 없습니다. 원천 명세를 확인하고 차액을 밝혀야 합니다. [비용 원장 강의](../ai-inference/ai-platform/lessons/02-ledger.md)의 충돌 검사에서 다룹니다.

## 먼저 로컬에서 확인하기

[저장소를 내려받고](../foundations/preparation.md) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 배포된 버전이 v2인 상태에서 호출 시각과 잔액을 각각 바꿉니다. 두 실행 모두 `calls`와 `billed`는 0이지만 `status`는 `revoked`와 `budget`으로 다릅니다.

```bash
python3 -B capstones/flow.py --policy revoked
python3 -B capstones/flow.py --policy budget
```

### 한 신청을 다음 단계로 넘기기

아래 명령은 같은 SQLite 파일에서 실행 ID `books-42`의 기록을 이어 읽습니다. 앞 페이지에서 끝낸 단계는 건너뛰어도 됩니다. 같은 명령을 다시 실행하면 저장된 결과가 나옵니다.

```bash
python3 -B capstones/flow.py apply --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py deploy --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py serve --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py show --db lab-workspaces/books.sqlite --run books-42
```

`serve`를 한 번 더 실행하세요. `stages.serve.rows`와 `stages.serve.billed`는 각각 1과 6이어야 합니다. 다른 실험은 새 실행 ID로 시작하세요.

## 8주 동안 확장하기

| 기간 | 직접 해 볼 일 |
| --- | --- |
| 1~2주 | 배포된 버전, 세션 판정 시각, 호출 수, 알림 수, 원장 행 수, 최종 비용을 기록합니다. |
| 3~4주 | 같은 청구 알림을 세 번 전달해도 6점인지 검증합니다. 다음에는 다른 시도 ID의 알림을 추가해 합계를 비교하세요. |
| 5~6주 | 같은 시도 ID에 다른 금액이 오면 충돌을 기록하고 재검토할 수 있도록 만드세요. 최초 원장의 금액이 보존되는지 검사합니다. |
| 7~8주 | 정상·실패 두 경우의 JSON을 비교합니다. 다음 단계에 미친 영향과 복구 조건을 [설계 결정 기록](../foundations/templates/design-review.md)에 남깁니다. |

## 발표 전에

**비용이 0점인 사건을 받으면 어떤 기록으로 세 원인을 구분할까요?** [검사 코드](test_flow.py)에서 해당 조건을 찾고 `python3 -B capstones/test_flow.py`로 확인하세요.

[실전 프로젝트](README.md) · [AI 모델 선택](../ai-inference/ai-platform/lessons/01-fallback.md) · [기존 세션 회수](../identity/workload-identity/lessons/03-revocation.md) · [세 단계 실행 코드](flow.py)
