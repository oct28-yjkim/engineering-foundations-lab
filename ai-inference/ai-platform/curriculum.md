# 공용 AI 플랫폼 운영 20단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 17문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [가장 싼 모델이 살아 있는데 왜 요청을 보류할까요?](lessons/01-fallback.md)
2. [한 질문에 비용 기록이 세 번 왔습니다. 얼마를 정산할까요?](lessons/02-ledger.md)
3. [도구 호출 로그가 있는데 왜 상담 기록에는 빠져 있을까요?](lessons/03-trace.md)

## 공용 게이트웨이의 운영 기준

함께 읽기 · [LiteLLM 구성](../../ai-inference/litellm/lessons/02-proxy-config.md) · [장애 훈련](../../ai-inference/litellm/lessons/08-operations.md) · [MCP 등록](../../ai-agents/mcp-gateway-registry/backend-onboarding.md)

### 04. 모델 별칭

상담 앱은 같은 이름을 호출하는데 비용이 두 배가 됐습니다. 어떤 개정을 비교하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>게이트웨이 라우팅 설정, 공급자 모델 버전, 실제 입력·출력 사용량과 캐시 비율을 요청 단위로 대조합니다.</p>
</details>

### 05. 사용자와 봇

한 직원의 권한 회수 뒤 야간 정산 봇도 멈췄습니다. 어떤 의존성이 의심되나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>봇이 개인 자격에 의존하는지 확인합니다. 전용 주체와 담당 팀을 정하고 사람·봇의 허용 작업을 따로 시험합니다.</p>
</details>

### 06. 도구 승인

모델 전환 후 같은 이름의 도구가 다른 창고를 가리킵니다. 무엇을 고정하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>서버 식별자와 도구 이름, 입력 규격 버전, 승인 주체를 함께 확인합니다. 이름만으로 실행 대상을 고르지 않습니다.</p>
</details>

### 07. 시간 예산

사용자 제한은 4초, 첫 공급자 대기는 3초, 마무리는 400ms입니다. 대체 모델에 남은 시간은?

<details>
<summary>풀이와 확인 기준</summary>
<p>최대 600ms입니다. 이 안에 끝나기 어렵다면 무조건 재시도하지 않고 중단 사유를 반환합니다.</p>
</details>

### 08. 스트리밍

사용자가 이미 50토큰을 본 뒤 연결이 끊겼습니다. 다른 모델의 처음부터 이어 붙일까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>부분 응답을 표시하고 재시작 조건을 구분합니다. 도구 실행이 있었다면 결과부터 대조해 중복을 피합니다.</p>
</details>

### 09. 캐시

같은 질문이라도 팀별 규정이 다릅니다. 조회 결과를 공유해도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>팀과 접근 범위, 근거 문서 버전 등 결과를 바꾸는 조건을 분리합니다. 회수된 권한으로 이전 결과가 보이지 않는지 검사합니다.</p>
</details>

## 지연과 비용

함께 읽기 · [사용량 집계](../../ai-inference/litellm/lessons/04-virtual-keys-budgets.md) · [관측](../../ai-inference/litellm/lessons/06-observability.md) · [vLLM 지표](https://docs.vllm.ai/en/stable/usage/metrics/)

### 10. TTFT

게이트웨이에 100ms, 대기 700ms, 첫 토큰 계산 200ms가 순차로 걸립니다. 첫 응답까지는?

<details>
<summary>풀이와 확인 기준</summary>
<p>지정한 경계에서 1초입니다. 모델 계산만 줄이면 700ms의 대기는 남습니다.</p>
</details>

### 11. TPOT

첫 토큰 이후 20개 토큰을 더 받는 데 800ms가 걸렸습니다. 평균 간격은?

<details>
<summary>풀이와 확인 기준</summary>
<p>800 ÷ 20 = 40ms입니다. 첫 토큰 대기 시간과 별도로 보고합니다.</p>
</details>

### 12. 토큰 단가

가상 단가는 1,000개당 입력 2점, 출력 8점입니다. 입력 3,000개와 출력 500개는?

<details>
<summary>풀이와 확인 기준</summary>
<p>입력 6점과 출력 4점으로 합계 10점입니다. 요청 건수가 같아도 길이가 다르면 사용액이 달라집니다.</p>
</details>

### 13. 비용 예약

잔액 10점에 최대 7점인 요청 두 건이 동시에 옵니다. 모두 받을까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>동시 예약 합은 14점입니다. 먼저 7점을 예약하고 나머지는 보류합니다. 실제 비용이 확정되면 차액을 반환합니다.</p>
</details>

### 14. 비용 귀속

모델 호출 비용 90점과 공용 GPU 유휴 비용 30점이 있습니다. 팀 비용표를 어떻게 만들까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>직접 비용과 공통 비용을 나눕니다. 유휴분을 별도 항목으로 두거나 합의한 배분 기준으로 나눠 총 120점을 맞춥니다.</p>
</details>

### 15. 품질과 속도

p95가 절반이 됐지만 근거가 맞는 답은 100개 중 95개에서 87개로 줄었습니다. 최소 90개가 기준이면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>후보 확대를 멈춥니다. 같은 질문과 정답 근거로 모델·검색·캐시 변화의 영향을 분리합니다.</p>
</details>

## GPU와 장애 복구

함께 읽기 · [GPU 공유](../../ai-inference/gpu-observability/labs/06-sharing.md) · [메모리 산정](../../ai-mlops/gpu-capacity-planning/lessons/02-memory-sizing.md) · [노드 확장](../../ai-inference/cloud-gpu-serving/lessons/02-autoscaling.md)

### 16. GPU 메모리

24GiB 중 모델 14GiB, 실행 버퍼 4GiB, 요청당 캐시 0.5GiB라면 이론상 몇 개가 들어갈까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>6GiB가 남아 12개입니다. 단편화와 길이 증가에 대비해 실제 부하에서 안전 여유를 측정합니다.</p>
</details>

### 17. MIG와 공유

대화형 팀과 야간 팀을 같은 장비에 둡니다. 어떤 실험으로 구성을 고를까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>지원 장치의 분할 구성과 시간 공유에서 같은 부하를 재생합니다. 대화형 p99, 배치 완료 시간, 사용 가능 메모리를 비교합니다.</p>
</details>

### 18. 증설 대기

새 GPU가 준비되는 데 4분, 초당 초과 유입 5건입니다. 쌓일 요청은?

<details>
<summary>풀이와 확인 기준</summary>
<p>4 × 60 × 5 = 1,200건입니다. 증설 후 순 감소 속도가 초당 10건이면 해소에 2분이 더 걸립니다.</p>
</details>

### 19. 모델 준비

컨테이너가 시작된 뒤 모델 적재에 90초가 걸립니다. 트래픽은 언제 보내나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>대표 입력으로 첫 추론과 필요한 의존성 확인을 마친 뒤 보냅니다. 프로세스 시작과 서비스 준비 시간을 구분합니다.</p>
</details>

### 20. 운영 재개

대체 공급자 사용 중 주 공급자가 돌아왔습니다. 모두 복귀하기 전 조건은?

<details>
<summary>풀이와 확인 기준</summary>
<p>소량 요청의 품질, 지연, 비용, 승인 범위와 미정산 시도 건수를 대조합니다. 확대를 멈출 조건도 기록합니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
