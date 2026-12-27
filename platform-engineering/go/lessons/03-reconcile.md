# 03. 쓰기는 성공했는데 응답이 사라지면 다시 만들어야 할까요?

[← 앞 강의](02-pool.md) · [Go 인프라 프로그래밍](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../managed-cloud/gcp-reliability/lessons/15-retry.md) · [공식 참고 문서](https://kubernetes.io/docs/concepts/architecture/controller/)

주문 앱의 목표는 복제본 세 개입니다. 저장소가 값을 기록한 뒤 응답만 잃었다고 가정합니다. 두 번째 실행에서 같은 쓰기를 다시 보내야 할까요? 목표가 0인 경우도 함께 시험합니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 조정 루프 | 상태 맞추기 | 관측한 상태와 목표 상태를 비교해 필요한 작업을 결정합니다. |
| 존재 여부 | 기록 유무 | 값이 0인 기록과 한 번도 생성되지 않은 기록을 구분합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Go 표준 라이브러리와 메모리 저장소로 한 프로세스에서 실행합니다. 실제 Kubernetes API에 연결하지 않습니다.

**그림 03-1. 논리 구조: 저장소 재조회**

```mermaid
flowchart LR
    A["목표 상태"] --> B["저장소 재조회"]
    B --> C["필요한 경우에만 쓰기"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 필요한 경우에만 쓰기**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 저장소 재조회
    S->>P: -mode retry -target 3
    P-->>S: writes=1 retry_changed=false replicas=3
    S->>P: -mode retry -target 0
    P-->>S: writes=1 retry_changed=false replicas=0
```

재시도 전 메모리에는 첫 쓰기가 남아 있습니다. 0을 저장한 키를 찾았을 때와 키 자체가 없는 경우에 Read의 두 번째 반환값을 비교합니다.

## 4. 기능 한눈에

| [실행 코드](../labs/main.go)의 인자 | 확인할 점 |
| --- | --- |
| `-mode retry -target 3` | 저장소 재조회 |
| `-mode retry -target 0` | 필요한 경우에만 쓰기 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 필요한 경우에만 쓰기

1. **Skydive에 요청** “쓰기는 성공했는데 응답이 사라지면 다시 만들어야 할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 한 번 더 실행하면 로컬 데이터가 남을까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `-mode retry -target 3` 조건으로 시작한 뒤 `-mode retry -target 0` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Go 1.22 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
go -C platform-engineering/go/labs run . -mode retry -target 3
```

<!-- lab: expect match=exact -->
```text
writes=1 retry_changed=false replicas=3
```

### LAB 03-2. 비교 조건

```bash
go -C platform-engineering/go/labs run . -mode retry -target 0
```

<!-- lab: expect match=exact -->
```text
writes=1 retry_changed=false replicas=0
```

첫 Put은 저장한 뒤 errLost를 반환합니다. 다음 reconcile은 Read에서 존재 여부와 값을 모두 받습니다. 둘 다 맞으면 쓰지 않으므로 총 쓰기는 한 번입니다. 두 번째 입력에서는 키가 없을 때 0을 먼저 기록한 뒤 같은 방식으로 복구합니다.

## 6. 제약사항과 주의점

메모리 저장소를 이용한 컨트롤러 핵심 로직입니다. 실제 Kubernetes API, 감시 이벤트, 충돌 처리는 포함하지 않습니다. 실제 구현에서는 리소스 버전 충돌 시 최신 상태를 다시 읽고 계획합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 목표가 0인데 생성이 생략됨 | 키가 없을 때 반환된 숫자 0만 비교 | found 조건을 TestReconcile에서 확인합니다. |

## 확인 문제

<details>
<summary>한 번 더 실행하면 로컬 데이터가 남을까요?</summary>
<p>프로세스마다 메모리가 새로 만들어집니다. 재시도는 같은 실행 안에 있습니다.</p>
</details>

<details>
<summary>두 작업자가 동시에 없는 키를 읽으면요?</summary>
<p>현재 구현의 개별 잠금만으로 중복 쓰기를 막을 수 없습니다. 원자적인 조건부 쓰기가 필요합니다.</p>
</details>

<details>
<summary>실제 오퍼레이터라면 무엇을 더 기록하나요?</summary>
<p>관측한 세대와 준비 조건, 소유 자원과 마지막 실패 이유를 상태에 남깁니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
