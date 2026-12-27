# 01. 서비스 신청서에 노드 종류까지 물어봐야 할까요?

[개발자 셀프서비스](../README.md) · [다음 강의 →](02-resume.md) · [관련 기초](../../../provisioning/terraform/lessons/04-modules-lifecycle.md) · [공식 참고 문서](https://backstage.io/docs/features/software-catalog/descriptor-format/)

서점 팀은 검색 API 하나를 신청하려고 합니다. 팀 이름과 서비스 이름은 이미 정해졌습니다. 크기만 small이나 medium으로 고르면 누가 어떤 값에 책임을 지는지 추적할 수 있을까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 카탈로그 | 서비스 대장 | 컴포넌트와 담당 그룹을 연결합니다. |
| 표준 경로 | 미리 정한 선택지 | 반복되는 구성을 기본값으로 제공하고 변경 가능한 입력을 좁힙니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 크기와 소유 팀 검증**

```mermaid
flowchart LR
    A["개발팀 신청서"] --> B["크기와 소유 팀 검증"]
    B --> C["카탈로그와 배포 입력"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 카탈로그와 배포 입력**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 크기와 소유 팀 검증
    S->>P: template small
    P-->>S: name=books-catalog replicas=1
    S->>P: template large
    P-->>S: rejected=size outside catalog
```

두 신청의 팀과 서비스 이름은 같습니다. 크기가 허용되지 않은 경우에도 배포 입력이 출력되는지 확인하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/self_service_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `template small` | 크기와 소유 팀 검증 |
| `template large` | 카탈로그와 배포 입력 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 카탈로그와 배포 입력

1. **Skydive에 요청** “서비스 신청서에 노드 종류까지 물어봐야 할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 대형 서비스가 반드시 필요하면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `template small` 조건으로 시작한 뒤 `template large` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py template small
```

<!-- lab: expect match=exact -->
```text
name=books-catalog replicas=1
```

### LAB 01-2. 비교 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py template large
```

<!-- lab: expect match=exact -->
```text
rejected=size outside catalog
```

small은 복제본 1개, medium은 3개입니다. large는 허용 목록에 없어 입력 단계에서 멈춥니다. 첫 명령 끝에 `--json`을 붙이면 Backstage Component 형식의 소유 팀과 별도 배포 입력을 대조할 수 있습니다. 크기 변경으로 소유 팀이 바뀌지 않는지 확인하세요.

## 6. 제약사항과 주의점

예제에서 팀은 고정입니다. 실제 포털은 로그인 주체가 신청할 수 있는 그룹을 검증해야 합니다. 그룹의 존재 여부와 신청 권한을 모두 확인합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 다른 팀의 동명 서비스와 충돌 | 서비스 이름만 키로 사용 | 팀과 서비스 이름이 함께 들어가는지 검사합니다. |

## 확인 문제

<details>
<summary>대형 서비스가 반드시 필요하면요?</summary>
<p>예외 요청 경로와 만료일을 정해 검토하고 임의 숫자를 바로 반영하지 않습니다.</p>
</details>

<details>
<summary>누가 크기별 복제본을 정하나요?</summary>
<p>여기서는 플랫폼 팀이 크기표를, 서비스 팀이 크기 선택과 결과 검증을 맡습니다.</p>
</details>

<details>
<summary>신청서만으로 실제 앱이 배포될까요?</summary>
<p>생성된 두 구조는 입력 데이터입니다. 등록 및 배포 작업이 별도로 필요합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 카탈로그에만 등록된 서비스를 다시 신청하면 두 개가 생길까요?](02-resume.md)
