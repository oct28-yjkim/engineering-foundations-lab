# 02. 두 클러스터에 동기화했는데 한 곳만 바뀌는 이유는?

[← 앞 강의](01-promotion.md) · [GitOps와 지속적 배포](../README.md) · [다음 강의 →](03-gate.md) · [관련 기초](../../../provisioning/terraform/lessons/05-testing-drift.md) · [공식 참고 문서](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-List/)

동쪽은 이미 v2이고 서쪽과 테스트 환경은 v1입니다. 이번 변경에서 테스트 환경을 제외하려고 합니다. 동기화 대상 수와 실제 변경 수가 같아야 할까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| ApplicationSet | 앱 생성 규칙 | 대상별 입력을 템플릿에 넣어 Argo CD Application을 만듭니다. |
| 드리프트 | 목표와의 차이 | Git에서 의도한 상태와 실제 상태가 어긋난 부분입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 현재 버전 대조**

```mermaid
flowchart LR
    A["대상 목록"] --> B["현재 버전 대조"]
    B --> C["변경할 클러스터"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 변경할 클러스터**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 현재 버전 대조
    S->>P: sync 1
    P-->>S: targets=1 change=- test=v1
    S->>P: sync 2
    P-->>S: targets=2 change=west test=v1
```

대상 목록은 동쪽부터 한 곳씩 늘립니다. 테스트 환경은 어느 요청에도 포함되지 않아야 합니다.

## 4. 기능 한눈에

| [실행 코드](../labs/gitops_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `sync 1` | 현재 버전 대조 |
| `sync 2` | 변경할 클러스터 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 변경할 클러스터

1. **Skydive에 요청** “두 클러스터에 동기화했는데 한 곳만 바뀌는 이유는? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 동쪽과 서쪽이 모두 v2면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `sync 1` 조건으로 시작한 뒤 `sync 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py sync 1
```

<!-- lab: expect match=exact -->
```text
targets=1 change=- test=v1
```

### LAB 02-2. 비교 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py sync 2
```

<!-- lab: expect match=exact -->
```text
targets=2 change=west test=v1
```

인자는 이번 비교에 포함할 운영 클러스터 수입니다. 첫 번째 동쪽은 목표와 같아 변경이 없습니다. 서쪽을 포함하면 변경 목록에 west만 남습니다. [예제 선언](../labs/applicationset.yaml)에서 두 요소와 경로를 대조해 보세요. 이 계산은 실제 동기화를 수행하지 않습니다.

## 6. 제약사항과 주의점

비교 목록에서 잠시 빼는 작업과 실제 생성기에서 대상을 삭제하는 작업은 효과가 다릅니다. 삭제 정책과 생성될 Application 차이를 먼저 검토합니다. 예제 주소는 연결되지 않습니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 테스트 환경이 변경 목록에 등장 | 대상 선택 범위가 너무 넓음 | 선택된 클러스터 이름과 목적지 서버를 승인 기록과 비교합니다. |

## 확인 문제

<details>
<summary>동쪽과 서쪽이 모두 v2면요?</summary>
<p>비교 두 건, 변경 0건입니다.</p>
</details>

<details>
<summary>현재 버전을 얻지 못하면 바로 적용할까요?</summary>
<p>이 예제는 차이로 표시합니다. 운영에서는 관측 실패와 실제 부재를 구분한 뒤 보류합니다.</p>
</details>

<details>
<summary>Git 변경을 되돌렸는데 다시 동기화가 필요할까요?</summary>
<p>되돌린 커밋이 실제 대상 브랜치에 반영됐는지, 그 버전이 적용됐는지 따로 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 신규 버전 오류가 0건이어도 왜 배포를 보류할까요?](03-gate.md)
