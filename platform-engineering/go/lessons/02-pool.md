# 02. 취소한 배포 요청이 작업 대기열에 남아 있을까요?

[← 앞 강의](01-plan.md) · [Go 인프라 프로그래밍](../README.md) · [다음 강의 →](03-reconcile.md) · [관련 기초](../../../foundations/posix-linux/lessons/03-processes.md) · [공식 참고 문서](https://pkg.go.dev/context)

동쪽, 서쪽, 테스트 환경의 작업을 동시에 두 개까지만 실행합니다. 작업을 보내기 전 취소한 경우와 정상적으로 끝나는 경우를 비교합니다. 반환할 때 작업자가 남아 있지 않도록 기다리는 코드도 확인하세요.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| context | 취소 알림 | 작업 경계를 넘어 중단 신호를 전달합니다. |
| WaitGroup | 완료 확인표 | 시작한 고루틴의 종료를 기다립니다. |

## 2. 구조

**물리 구조: 해당 없음** — Go 표준 라이브러리와 메모리 저장소로 한 프로세스에서 실행합니다. 실제 Kubernetes API에 연결하지 않습니다.

**그림 02-1. 논리 구조: 작업자 두 개**

```mermaid
flowchart LR
    A["작업 송신자"] --> B["작업자 두 개"]
    B --> C["완료 건수와 오류"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 완료 건수와 오류**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 작업자 두 개
    S->>P: -mode pool
    P-->>S: done=3 canceled=false
    S->>P: -mode pool -cancel
    P-->>S: done=0 canceled=true
```

송신자가 채널을 닫으면 작업자가 반복문을 빠져나옵니다. 호출자가 기다리는 위치와 작업자가 취소를 확인하는 위치를 코드에서 찾으세요.

## 4. 기능 한눈에

| [실행 코드](../labs/main.go)의 인자 | 확인할 점 |
| --- | --- |
| `-mode pool` | 작업자 두 개 |
| `-mode pool -cancel` | 완료 건수와 오류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 완료 건수와 오류

1. **Skydive에 요청** “취소한 배포 요청이 작업 대기열에 남아 있을까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 한 고루틴이 먼저 실패하면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `-mode pool` 조건으로 시작한 뒤 `-mode pool -cancel` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Go 1.22 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
go -C platform-engineering/go/labs run . -mode pool
```

<!-- lab: expect match=exact -->
```text
done=3 canceled=false
```

### LAB 02-2. 비교 조건

```bash
go -C platform-engineering/go/labs run . -mode pool -cancel
```

<!-- lab: expect match=exact -->
```text
done=0 canceled=true
```

세 키는 서로 독립적입니다. 송신자는 채널을 닫고 작업자들이 끝날 때까지 기다립니다. 취소된 컨텍스트를 받은 작업자는 새 일을 수행하기 전에 반환합니다. 처리 중 오류가 나면 sync.Once로 첫 오류를 보존하고 나머지 작업에 취소를 알립니다.

## 6. 제약사항과 주의점

취소는 이미 커밋된 작업을 되돌리지 않습니다. 실행 도중 취소하면 완료 수가 일정하지 않습니다. 실습은 전송 전에 취소합니다. 실제 작업 함수도 컨텍스트를 확인해야 합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 종료가 지연됨 | 작업 함수가 중단 신호를 확인하지 않음 | 송신 대기와 저장소 호출 양쪽에 종료 경로가 있는지 봅니다. |

## 확인 문제

<details>
<summary>한 고루틴이 먼저 실패하면요?</summary>
<p>해당 오류를 보존하고 나머지 작업자의 종료를 기다립니다.</p>
</details>

<details>
<summary>왜 원자적 카운터를 쓰나요?</summary>
<p>여러 작업자가 완료 수를 동시에 증가시킬 수 있습니다.</p>
</details>

<details>
<summary>같은 키가 여러 번 동시에 도착한다면요?</summary>
<p>키별 직렬화나 저장소의 버전 조건을 추가해야 합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 쓰기는 성공했는데 응답이 사라지면 다시 만들어야 할까요?](03-reconcile.md)

## 실행 중 취소 / Cancellation during work

작업자 한 명이 동쪽 작업을 시작한 직후 취소합니다. 서쪽 작업이 시작되지 않았는지와 동쪽 작업이 종료됐는지를 따로 검사합니다. 저장소 루트에서 실행하세요.

Cancel as soon as the only worker starts the east job. Check both that the west job never started and that the east job exited. Run from the repository root.

```bash
go -C platform-engineering/go/labs test -run '^TestCancelDuringWork$' -count=10 ./...
```

[검사 코드 / Test](../labs/main_test.go) · 성공 조건은 시작 1건, 종료 1건, 완료 0건입니다.

The test expects one start, one exit and zero completed jobs.
