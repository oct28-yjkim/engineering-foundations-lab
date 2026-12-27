# 02. 카탈로그에만 등록된 서비스를 다시 신청하면 두 개가 생길까요?

[← 앞 강의](01-template.md) · [개발자 셀프서비스](../README.md) · [다음 강의 →](03-onboarding.md) · [관련 기초](../../../capstones/reproducible-infrastructure.md) · [공식 참고 문서](https://kubernetes.io/docs/concepts/architecture/controller/)

서비스 대장을 기록한 직후에 작업자가 멈췄습니다. 신청자는 완료 화면을 보지 못했습니다. 전체 작업을 다시 요청해도 누락된 배포만 만들 수 있을까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 멱등성 | 반복 후 같은 결과 | 같은 목표를 반복해도 최종 자원에 중복이 생기지 않는 성질입니다. |
| 부분 실패 | 일부만 완료 | 앞의 쓰기는 성공했지만 뒤의 단계가 끝나지 않았습니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 리소스별 현재값 비교**

```mermaid
flowchart LR
    A["같은 신청 키"] --> B["리소스별 현재값 비교"]
    B --> C["누락된 쓰기"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 누락된 쓰기**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 리소스별 현재값 비교
    S->>P: retry
    P-->>S: writes=1,1,0 resources=2
    S->>P: template medium
    P-->>S: name=books-catalog replicas=3
```

첫 번째 명령은 같은 신청을 세 차례 처리합니다. 두 번째는 새 크기에 대응하는 복제본 수를 별개로 확인합니다.

## 4. 기능 한눈에

| [실행 코드](../labs/self_service_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `retry` | 리소스별 현재값 비교 |
| `template medium` | 누락된 쓰기 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 누락된 쓰기

1. **Skydive에 요청** “카탈로그에만 등록된 서비스를 다시 신청하면 두 개가 생길까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 무조건 첫 항목을 삭제한 뒤 재실행해도 될까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `retry` 조건으로 시작한 뒤 `template medium` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py retry
```

<!-- lab: expect match=exact -->
```text
writes=1,1,0 resources=2
```

### LAB 02-2. 비교 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py template medium
```

<!-- lab: expect match=exact -->
```text
name=books-catalog replicas=3
```

한 번의 retry 실행 안에서 세 차례 작업합니다. 첫 번째는 대장만 기록하고 둘째는 배포 입력만 추가합니다. 마지막은 쓰기 0건입니다. 두 번째 명령은 크기가 바뀐 신청의 목표를 보여줍니다. 단위 테스트는 그 변경을 같은 대장에 적용해 배포 항목만 바뀌는지도 확인합니다.

## 6. 제약사항과 주의점

한 프로세스 안의 사전이 저장소 역할을 합니다. 프로세스를 종료하면 기록이 사라집니다. 영속 저장소에서는 고유 키와 조건부 갱신, 실패 시 읽기 절차를 확인합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 재시도 때마다 새 항목이 생김 | 시도마다 임의의 서비스 ID 발급 | 서비스 키와 실행 ID를 구분합니다. |

## 확인 문제

<details>
<summary>무조건 첫 항목을 삭제한 뒤 재실행해도 될까요?</summary>
<p>이미 다른 작업이 이용 중일 수 있습니다. 소유권과 참조부터 확인합니다.</p>
</details>

<details>
<summary>세 번째 쓰기가 0이면 무엇을 입증하나요?</summary>
<p>이 입력에서 현재 상태가 목표와 같음을 보입니다. 동시 실행까지 증명하지는 않습니다.</p>
</details>

<details>
<summary>크기만 바뀌면 어떤 항목을 유지할까요?</summary>
<p>이름과 담당 그룹이 같은 카탈로그 항목은 유지합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 첫 배포 시간이 30분에서 10분으로 줄었는데 왜 불만이 늘었을까요?](03-onboarding.md)
