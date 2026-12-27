# 서비스 신뢰성 엔지니어링 24단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 21문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [한 시간 오류율이 높아도 지금 당직자를 깨워야 할까요?](lessons/01-burn.md)
2. [평소 처리량 70%가 한 구역 고장을 버틸 수 있을까요?](lessons/02-reserve.md)
3. [5분 만에 응답이 돌아왔는데 왜 주문 접수를 미룰까요?](lessons/03-restore.md)

## 사용자 기준과 경보

함께 읽기 · [기존 SLO 강의](../../observability/distributed-performance/lessons/01-slo.md) · [알림 설계](https://sre.google/workbook/alerting-on-slos/) · [규칙 테스트](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)

### 04. SLI 분모

주문 요청 1,000건 중 건강 확인 100건과 주문 실패 9건이 있습니다. 주문 성공률은?

<details>
<summary>풀이와 확인 기준</summary>
<p>건강 확인은 빼고 891 ÷ 900 = 99%입니다. 제외할 경로는 장애 전에 정합니다.</p>
</details>

### 05. 목표와 계약

내부 목표가 99.95%, 계약 예시가 99.9%입니다. 관측값 99.92%를 어떻게 설명할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>측정 범위가 같다는 가정에서 내부 목표는 미달합니다. 계약 판단에는 별도 기간과 제외 기준도 필요합니다.</p>
</details>

### 06. 요청 단위 예산

유효 요청 200만 건에 목표 99.9%라면 허용 실패량은?

<details>
<summary>풀이와 확인 기준</summary>
<p>2,000건입니다. 이미 1,500건이 실패했다면 500건이 남습니다.</p>
</details>

### 07. 시간 단위 예산

30일 동안 시간 가용성 목표 99.9%라면 허용 중단 시간은?

<details>
<summary>풀이와 확인 기준</summary>
<p>43,200분의 0.1%인 43.2분입니다. 요청 수가 균등하지 않다면 요청 기준과 결과가 다릅니다.</p>
</details>

### 08. 완만한 소진

하루 종일 허용치의 3배로 실패하면 30일 예산을 며칠 만에 쓸까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>균등 부하라면 10일입니다. 짧고 급한 경보와 별도로 지속적인 소진을 담당할 업무를 배정합니다.</p>
</details>

### 09. 빈 구간

오류와 성공 수가 모두 0입니다. 무조건 100%로 표시할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>요청 부재와 계측 장애를 구분합니다. 수집 상태와 외부 합성 요청을 대조합니다.</p>
</details>

### 10. 규칙 단위 테스트

기준이 14.4배 초과입니다. 어떤 입력 세 개로 경계를 검증할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>두 구간 중 하나를 15로 유지하고 다른 것을 14.3·14.4·14.5로 바꿉니다. 마지막에만 호출합니다.</p>
</details>

## 관측 데이터의 신뢰성

함께 읽기 · [Prometheus 기초](../../observability/onprem-monitoring/lessons/01-prometheus-node-exporter.md) · [추적 문맥](https://opentelemetry.io/docs/concepts/context-propagation/) · [지표 설계](https://prometheus.io/docs/practices/instrumentation/)

### 11. 라벨 수

경로 20개와 상태 5개에 사용자 ID 1만 개를 붙이면 조합 상한은?

<details>
<summary>풀이와 확인 기준</summary>
<p>최대 100만 개입니다. 요청별 값은 추적에서 확인하고 지표에는 제한된 차원만 둡니다.</p>
</details>

### 12. 히스토그램

소규모와 대규모 서버의 p99를 평균해도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>표본 수와 분포가 다릅니다. 같은 경계의 버킷별 건수를 합친 뒤 분위수를 다시 계산합니다.</p>
</details>

### 13. Collector 대기열

초당 800건이 들어오고 600건을 내보냅니다. 4,000칸은 몇 초 뒤 찰까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>처음 비어 있고 속도가 일정하면 20초입니다. 거절 수와 재시도 적체를 함께 확인합니다.</p>
</details>

### 14. Thanos 조회

동일 대상을 수집하는 두 사본을 합산했더니 요청이 두 배입니다. 첫 검사는?

<details>
<summary>풀이와 확인 기준</summary>
<p>사본 구분 라벨과 중복 제거 설정을 확인하고 단일 수집기 결과를 기준으로 맞춥니다.</p>
</details>

### 15. Mimir 테넌트

한 팀의 대량 지표가 다른 팀 조회에 영향을 줍니다. 무엇을 분리할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>팀별 입력률과 활성 시계열, 조회 대기 시간을 분리해 한도를 적용하기 전후의 영향을 측정합니다.</p>
</details>

### 16. 로그와 추적

오류 로그 열 건 중 추적이 세 건만 보입니다. 일곱 건이 실행되지 않았을까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>추적 표본 정책, 문맥 전파, 내보내기 실패를 확인합니다. 기록 부재만으로 실행 여부를 단정할 수 없습니다.</p>
</details>

### 17. 시간 오차

하위 호출이 부모보다 200ms 앞선 기록입니다. 원인은?

<details>
<summary>풀이와 확인 기준</summary>
<p>시계 동기화와 표준 시간대 변환, 부모 식별자를 대조하고 각 프로세스의 경과 시간도 확인합니다.</p>
</details>

## 당직·장애 실험·복구

함께 읽기 · [장애 보고서](../../observability/distributed-performance/lessons/15-incident.md) · [복구 목표](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_planning_for_recovery_objective_defined_recovery.html) · [장애 실험 양식](../../foundations/templates/incident-review.md)

### 18. 당직 전환

두 팀의 같은 장애 알림이 60건입니다. 어떻게 줄일까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>같은 영향 범위를 묶어 주 담당자 한 명과 단계별 인계를 정합니다. 독립된 증상의 알림은 유지합니다.</p>
</details>

### 19. 초기 대응

발견 10시 04분, 영향 시작 10시, 완화 10시 12분입니다. 어떤 두 시간을 남길까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>감지까지 4분, 감지 후 완화까지 8분입니다. 사용자 영향은 총 12분입니다.</p>
</details>

### 20. 역할 분리

복구 담당자가 상황 공지까지 쓰느라 대응이 늦습니다. 무엇을 분리할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>사고 지휘, 기술 대응, 상황 전파 담당을 정하고 다음 갱신 시각을 공유합니다.</p>
</details>

### 21. 사후 검토

회고 결론이 ‘다음부터 주의’입니다. 검증 가능한 작업으로 바꾸면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>잘못된 설정을 재현하는 테스트와 배포 차단 조건을 추가하고 담당자·완료일·재검증 기록을 남깁니다.</p>
</details>

### 22. 장애 실험

시험용 환경의 오류율이 사전 중단선 2%에 도달했습니다. 예정된 5분을 채울까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>도달 시 중단하기로 했다면 즉시 주입을 멈추고 정상 대조 요청으로 복구를 확인합니다.</p>
</details>

### 23. 복구 대역폭

600GB 사본을 초당 200MB로 읽을 때 최소 몇 분일까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>십진 단위로 3,000초인 50분입니다. 로그 재생과 검증은 별도라 45분 목표는 이 조건에서 불가능합니다.</p>
</details>

### 24. 출시 재개

최근 오류는 없지만 기존 결제 중복 세 건의 상태가 미정입니다. 재개 조건은?

<details>
<summary>풀이와 확인 기준</summary>
<p>세 건의 원장 대조와 재처리 방지, 담당자 확인을 명시합니다. 기술 복구와 고객 영향 정리를 구분합니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
