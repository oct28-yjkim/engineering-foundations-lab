# Go 인프라 프로그래밍 24단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 21문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [서버를 두 대에서 세 대로 바꿀 때 CLI는 무엇을 보여 줄까요?](lessons/01-plan.md)
2. [취소한 배포 요청이 작업 대기열에 남아 있을까요?](lessons/02-pool.md)
3. [쓰기는 성공했는데 응답이 사라지면 다시 만들어야 할까요?](lessons/03-reconcile.md)

## 명령행과 동시성

함께 읽기 · [실행 코드](../../platform-engineering/go/labs/main.go) · [테스트](../../platform-engineering/go/labs/main_test.go) · [Go 동기화 도구](https://pkg.go.dev/sync)

### 04. 입력 검증

허용 목표가 0~10입니다. 테스트 경계 네 개를 고르세요.

<details>
<summary>풀이와 확인 기준</summary>
<p>-1과 11은 실패, 0과 10은 통과합니다. 숫자로 읽을 수 없는 입력도 별도 검사합니다.</p>
</details>

### 05. 표준 출력

계획을 다른 프로그램에 전달하는데 진단 메시지가 함께 섞입니다. 어떻게 나눌까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>기계가 읽을 계획은 stdout, 진단은 stderr로 보내고 실패 시 종료 코드를 검증합니다.</p>
</details>

### 06. 오류 래핑

저장소 오류에 작업 키를 붙인 뒤에도 원인을 구분하려면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>fmt.Errorf의 %w로 감싸고 errors.Is로 기존 오류를 찾는 테스트를 만듭니다. 문자열 일치에 의존하지 않습니다.</p>
</details>

### 07. 인터페이스

Read가 실패한 뒤 Put이 호출됐는지 검사하려면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>Store의 시험 구현이 읽기 오류를 반환하게 하고 쓰기 횟수가 0인지 단언합니다.</p>
</details>

### 08. 고루틴 수

독립 작업 100개에 작업자 4개라면 실행 중인 work 수의 상한은?

<details>
<summary>풀이와 확인 기준</summary>
<p>각 작업자가 직렬로 하나씩 실행하므로 4개입니다. 준비된 작업 수와 실제 동시성을 분리합니다.</p>
</details>

### 09. 채널 종료

수신자 두 개가 모두 채널을 닫으면 어떤 문제가 생기나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>중복 종료로 패닉이 발생할 수 있습니다. 예제처럼 유일한 송신자가 작업 전송을 끝낸 뒤 한 번 닫습니다.</p>
</details>

### 10. Context 기한

전체 500ms 중 앞 단계가 420ms를 사용했습니다. 후속 작업에 300ms를 줄까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>부모 기한 안에 남은 시간은 최대 80ms입니다. 정리 여유를 빼고 새 시도를 허용할지 정합니다.</p>
</details>

## 운영 도구 만들기

함께 읽기 · [Go Context](https://pkg.go.dev/context) · [재시도](../../observability/distributed-performance/lessons/11-retries.md) · [관측 지표](https://prometheus.io/docs/practices/instrumentation/)

### 11. HTTP 프록시

사용자가 연결을 닫았는데 하위 요청이 끝까지 실행됩니다. 무엇을 시험할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>httptest 서버에서 상위 요청 취소를 전달하고 하위 핸들러의 컨텍스트가 종료되는지 확인합니다.</p>
</details>

### 12. 속도 제한

초기 4개, 초당 2개를 추가하는 토큰 버킷이 있습니다. 첫 순간 요청 7개 중 허용 수는?

<details>
<summary>풀이와 확인 기준</summary>
<p>시작 시 4개이고 남은 3개는 대기하거나 거절됩니다. 다음 충전까지의 대기 상한을 정합니다.</p>
</details>

### 13. 재시도

각 시도 100ms, 대기 50ms와 100ms입니다. 기한 400ms에 세 번 가능한가요?

<details>
<summary>풀이와 확인 기준</summary>
<p>총 450ms라 마지막 호출은 기한을 넘습니다. 남은 시간을 확인하고 시작하기 전에 중단합니다.</p>
</details>

### 14. 회로 차단

연속 실패 5회 후 새 호출을 막았습니다. 복구 확인은 어떻게 제한하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>대기 후 소수의 시험 요청만 허용합니다. 실패하면 다시 차단하고 성공 기준을 충족하면 서서히 개방합니다.</p>
</details>

### 15. Exporter

작업 25개 중 3개가 실패했습니다. 어떤 지표를 낼까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>성공 22와 실패 3을 제한된 결과 라벨로 셉니다. 작업별 ID는 로그에 남깁니다.</p>
</details>

### 16. AWS SDK

목록 응답이 100개이고 다음 페이지 토큰이 있습니다. 완료로 처리할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>토큰이 끝날 때까지 페이지를 읽고 중간 실패를 분리합니다. 모의 응답 두 페이지로 누락을 검사합니다.</p>
</details>

### 17. 경합 검사

쓰기 횟수 증가를 잠금 밖으로 옮겼습니다. 어떤 검사를 추가할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>독립 키 여러 개를 동시에 갱신하는 테스트와 go test -race를 함께 사용합니다. 통과한 실행 경로의 증거만 남습니다.</p>
</details>

## 인프라 제어 코드

함께 읽기 · [오퍼레이터 패턴](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) · [서버 측 적용](https://kubernetes.io/docs/reference/using-api/server-side-apply/) · [Terraform 상태](../../provisioning/terraform/lessons/03-state-plan.md)

### 18. client-go

목록 조회 뒤 감시 연결이 끊어졌습니다. 이벤트를 빠뜨리지 않으려면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>저장한 리소스 버전에서 재개할 수 있는지 확인하고 이력이 만료됐다면 다시 목록을 동기화합니다.</p>
</details>

### 19. 작업 키

서로 다른 네임스페이스에 이름이 같은 앱이 두 개입니다. 큐에 무엇을 넣을까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>네임스페이스와 이름을 함께 넣습니다. 여러 클러스터가 섞이면 클러스터도 포함합니다.</p>
</details>

### 20. CRD

서비스 소유자가 복제본 수를 바꾸고 작업자가 준비 상태를 기록합니다. 필드를 어떻게 나눌까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>사용자 목표는 spec에, 관측 결과와 반영한 세대는 status에 둡니다. 상태 변경 권한도 분리합니다.</p>
</details>

### 21. 충돌 처리

읽은 버전은 7인데 쓰기 직전에 8이 됐습니다. 기존 값을 강제로 쓸까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>최신값을 재조회하고 담당 필드만 다시 계산합니다. 무조건 덮어쓰면 다른 주체의 변경이 사라집니다.</p>
</details>

### 22. Finalizer

외부 DB 정리가 실패했습니다. 완료 표시를 먼저 지워도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>정리 여부를 재조회하고 성공 또는 이미 없음이 확인돼야 제거합니다. 반복 실패는 운영자에게 알립니다.</p>
</details>

### 23. Terraform Provider

생성 요청이 성공했지만 응답을 잃었습니다. 새 자원을 또 만들기 전 순서는?

<details>
<summary>풀이와 확인 기준</summary>
<p>안정적인 식별자로 원격 자원을 찾아 상태 연결 가능성을 검토합니다. 기존 소유권을 확인한 뒤 읽기와 계획을 반복합니다.</p>
</details>

### 24. 플랫폼 API

같은 키로 요청 두 개를 동시에 보냈습니다. 개별 Read와 Put의 잠금만으로 충분할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>두 읽기가 모두 부재를 볼 수 있습니다. 키별 직렬화나 조건부 생성으로 한 번만 생성되는 동시성 테스트를 만듭니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
