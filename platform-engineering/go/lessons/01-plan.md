# 01. 서버를 두 대에서 세 대로 바꿀 때 CLI는 무엇을 보여 줄까요?

[Go 인프라 프로그래밍](../README.md) · [다음 강의 →](02-pool.md) · [관련 기초](../../../provisioning/terraform/lessons/03-state-plan.md) · [공식 참고 문서](https://pkg.go.dev/flag)

복제본 수를 바꾸기 전에 몇 개가 추가되고 제거될지 먼저 보여 주는 Go 명령을 작성합니다. 현재는 두 개입니다. 목표를 3과 1로 바꿔 쓰기 전에 확인할 내용을 비교해 보세요.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| flag | 명령의 옵션 | Go 표준 라이브러리로 숫자와 모드 인자를 읽습니다. |
| 계획 | 변경 미리보기 | 외부 상태를 바꾸기 전에 차이만 계산합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Go 표준 라이브러리와 메모리 저장소로 한 프로세스에서 실행합니다. 실제 Kubernetes API에 연결하지 않습니다.

**그림 01-1. 논리 구조: 현재값과 목표값 비교**

```mermaid
flowchart LR
    A["명령행 인자"] --> B["현재값과 목표값 비교"]
    B --> C["추가·제거 개수"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 추가·제거 개수**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 현재값과 목표값 비교
    S->>P: -mode plan -target 3
    P-->>S: add=1 remove=0
    S->>P: -mode plan -target 1
    P-->>S: add=0 remove=1
```

터미널 인자는 flag 패키지가 읽습니다. 계산 결과에서 add와 remove가 동시에 양수가 될 수 있는지 확인하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/main.go)의 인자 | 확인할 점 |
| --- | --- |
| `-mode plan -target 3` | 현재값과 목표값 비교 |
| `-mode plan -target 1` | 추가·제거 개수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 추가·제거 개수

1. **Skydive에 요청** “서버를 두 대에서 세 대로 바꿀 때 CLI는 무엇을 보여 줄까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 몰래 기본값으로 바꾸지 않는 이유는? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `-mode plan -target 3` 조건으로 시작한 뒤 `-mode plan -target 1` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Go 1.22 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
go -C platform-engineering/go/labs run . -mode plan -target 3
```

<!-- lab: expect match=exact -->
```text
add=1 remove=0
```

### LAB 01-2. 비교 조건

```bash
go -C platform-engineering/go/labs run . -mode plan -target 1
```

<!-- lab: expect match=exact -->
```text
add=0 remove=1
```

main.go의 plan 함수는 양의 차이를 추가 수로, 반대 방향의 양의 차이를 제거 수로 반환합니다. CLI가 범위를 확인하고 계산 함수는 입출력과 분리됩니다. 입력이 2일 때 둘 다 0인지 TestPlan에서 확인하세요.

## 6. 제약사항과 주의점

현재값 2는 고정한 연습 입력입니다. 실제 CLI에서는 조회 시각과 버전을 표시하고 실행 직전에 다시 읽습니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 음수 입력이 거절됨 | 연습에서 허용하는 목표는 0~10 | 잘못된 입력과 목표 0을 구분합니다. |

## 확인 문제

<details>
<summary>몰래 기본값으로 바꾸지 않는 이유는?</summary>
<p>잘못된 입력이 의도하지 않은 규모 변경으로 이어질 수 있습니다.</p>
</details>

<details>
<summary>계획만으로 성공했다고 볼 수 있나요?</summary>
<p>실제 반영과 준비 상태는 따로 확인해야 합니다.</p>
</details>

<details>
<summary>계산 함수에 표 형태 테스트를 쓰는 이유는?</summary>
<p>늘림·유지·줄임이라는 경계를 입력과 기대값 한 쌍씩 비교할 수 있습니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 취소한 배포 요청이 작업 대기열에 남아 있을까요?](02-pool.md)
