# 03. 첫 배포 시간이 30분에서 10분으로 줄었는데 왜 불만이 늘었을까요?

[← 앞 강의](02-resume.md) · [개발자 셀프서비스](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../observability/distributed-performance/lessons/03-histograms.md) · [공식 참고 문서](https://prometheus.io/docs/practices/instrumentation/)

포털을 바꾸기 전과 후에 다섯 팀씩 첫 배포를 시도했습니다. 이전에는 20·25·30·35·40분이 걸렸습니다. 변경 뒤에는 8·10·12분이 기록됐고 나머지 두 팀은 같은 관찰 기간 안에 끝내지 못했습니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 완료율 | 끝까지 간 비율 | 신청한 팀 전체 중 첫 배포까지 도달한 팀의 비율입니다. |
| 중앙값 | 가운데 기록 | 완료 시간을 정렬해 중앙에 있는 값을 구합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 완료와 미완료 구분**

```mermaid
flowchart LR
    A["신청 다섯 건"] --> B["완료와 미완료 구분"]
    B --> C["완료율과 중앙값"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 완료율과 중앙값**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 완료와 미완료 구분
    S->>P: latency before
    P-->>S: completed=5/5 median_min=30
    S->>P: latency after
    P-->>S: completed=3/5 median_min=10
```

완료된 기록만 정렬한 뒤 시작한 팀 수를 다시 봅니다. 관찰 종료 시점까지 남은 두 팀을 분모에 포함하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/self_service_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `latency before` | 완료와 미완료 구분 |
| `latency after` | 완료율과 중앙값 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 완료율과 중앙값

1. **Skydive에 요청** “첫 배포 시간이 30분에서 10분으로 줄었는데 왜 불만이 늘었을까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 미완료를 0분으로 넣으면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `latency before` 조건으로 시작한 뒤 `latency after` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py latency before
```

<!-- lab: expect match=exact -->
```text
completed=5/5 median_min=30
```

### LAB 03-2. 비교 조건

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py latency after
```

<!-- lab: expect match=exact -->
```text
completed=3/5 median_min=10
```

완료한 팀의 중앙값은 20분 줄었지만 전체 완료율은 100%에서 60%로 내려갑니다. 빠진 두 팀이 권한 승인 단계에서 기다리는지, 빌드가 실패했는지 이벤트를 나눠 봐야 합니다. 이 표만으로 포털 변경의 인과관계를 결정할 수는 없습니다.

## 6. 제약사항과 주의점

완료 건만 집계하면 끝내지 못한 사용자의 경험이 빠집니다. 동일한 관찰 기간과 시작 사건을 정하고 미완료 수도 남깁니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 중앙값이 비어 있음 | 완료된 요청이 없음 | 0분으로 치환하지 말고 미완료 수를 표시합니다. |

## 확인 문제

<details>
<summary>미완료를 0분으로 넣으면요?</summary>
<p>가장 빠른 성공처럼 보이므로 완료 시간 분포가 왜곡됩니다.</p>
</details>

<details>
<summary>시작 시각을 어디로 정할까요?</summary>
<p>이 실습은 신청 접수 시각입니다. 승인 대기 시간을 포함할지 먼저 합의합니다.</p>
</details>

<details>
<summary>추가로 수집할 사건은 무엇일까요?</summary>
<p>접수, 승인, 첫 빌드, 첫 정상 응답 시각과 각 단계의 실패 사유입니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
