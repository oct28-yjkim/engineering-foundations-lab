# 분산 시스템 성능 분석

<!-- reading:start -->

<a id="read"></a>

## 재고 조회가 네 배 빨라져도 주문 시간이 같은 이유는?

**Why did a fourfold speedup leave checkout unchanged?**

**해설 / Reading**　기초 / Basic

재고 확인 80밀리초와 결제 200밀리초를 동시에 시작하고 둘 다 끝나야 응답합니다. 재고 확인이 20밀리초로 줄어도 전체는 여전히 200밀리초입니다.

Stock lookup takes 80 ms and payment takes 200 ms. Both start together. Cutting lookup to 20 ms leaves checkout at 200 ms.

둘을 순서대로 실행했다면 280밀리초에서 220밀리초로 줄었습니다. 완료를 결정하는 가장 긴 의존 경로가 성능 개선의 출발점입니다.

In sequence, the same change cuts 280 ms to 220 ms. Find the critical path that determines completion.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

추적 기록에서 가장 긴 의존 경로를 그려 개선 효과를 예상한다.

Draw the critical path from a trace and predict the end-to-end gain.

[과제 자료 / Exercise material](lessons/06-critical-path.md) · [원리 더 읽기 / Further reading](lessons/00-orders.md) · [관련 글 / Related · 서비스 신뢰성 엔지니어링 / Site reliability](../../platform-engineering/sre/README.md#read)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › 분산 시스템 성능 분석

주문 한 건을 처리하려면 재고 수량과 결제 예정 금액이 모두 필요합니다. 두 서비스를 동시에 호출하고 재고 조회를 40ms에서 10ms로 줄였습니다. 그런데 주문은 여전히 120ms가 걸립니다. **어느 작업을 기다리느라 주문이 끝나지 않았을까요?**

[00강부터 시작](lessons/00-orders.md) · [실습 준비](#실습-준비) · [용어 사전](glossary.md) · [Docker 실습](labs/stack.md) · [실측 결과](labs/validation.md)

## 한 대에서 한 요청으로

[Linux 모니터링](../linux-monitoring/README.md)에서 익힌 Brendan Gregg의 [USE 방법](../linux-monitoring/lessons/08-use.md)은 문제가 생긴 서버를 조사할 때 유용합니다. 여기서는 먼저 서비스의 요청률, 오류, 지연을 보고 느린 요청이 거친 서비스를 추적합니다. 그중 응답을 늦춘 구간을 찾아 해당 인스턴스의 CPU, 실행 대기, 연결 풀을 조사합니다.

| 지금 궁금한 점 | 먼저 해 볼 실습 |
| --- | --- |
| 한 번의 주문이 왜 두 서비스 시간의 합보다 짧을까요? | [병렬 주문](lessons/00-orders.md) → [임계 경로](lessons/06-critical-path.md) |
| 세 API의 p99를 대시보드 한 칸에 어떻게 표시할까요? | [분포 합치기](lessons/03-histograms.md) → [부하 분배](lessons/08-balancing.md) |
| 지표에서 본 지연을 실제 주문 한 건과 연결하려면? | [문맥 전파](lessons/04-context.md) → [트레이스와 로그](lessons/05-traces.md) → [DB](lessons/09-database.md) |
| 변경 효과를 입증하고 싶다면? | [실측 표](labs/validation.md) → [장애 보고서](lessons/15-incident.md) |

## 실습 준비

**기본 실습**은 Linux 또는 WSL2의 Bash와 Python 3.10 이상을 사용합니다. [저장소](https://github.com/oct28-yjkim/engineering-foundations-lab)를 내려받은 뒤 최상위 폴더에서 실행하세요. 추가 패키지나 클라우드 계정은 필요 없습니다.

```bash
source observability/distributed-performance/labs/env.sh
lab_up
lab_check
dp_lab start
```

`matched=2/2 stock=3 total=18000`이 보이면 두 HTTP 작업자의 수량, 합계, 추적 헤더를 확인한 것입니다. `dp_lab start`는 순차와 병렬 조건에서 각각 다섯 건의 결과를 검사합니다. 새 터미널에서는 `source` 줄을 다시 실행하세요.

- **00·04·15강**에서는 같은 컴퓨터의 주문 프로세스와 두 HTTP 작업자가 실제로 통신합니다. 내부 서비스 시간은 타이머로 모사합니다.
- **나머지 기본 실습**은 [입력과 계산식](labs/study.py)이 공개된 연습 데이터를 해석합니다. [짧은 계산 예제](labs/basics.md)로 먼저 확인해도 좋습니다.
- **[선택 실습](labs/stack.md)**은 Docker Compose로 Nginx, 주문 API 세 대, 재고, 결제, Redis, PostgreSQL, Kafka와 관측 도구를 한 컴퓨터에 띄웁니다. 여러 물리 서버 사이의 전송 지연과 장애는 포함하지 않습니다.

기본 실습의 임시 프로세스는 명령마다 종료됩니다. 마무리는 `lab_down`입니다. 선택 실습을 시작했다면 별도로 `dp_stack down`을 실행합니다.

## 1부. 요청 한 건이 여러 서비스에 걸칠 때

| 강의 | 질문 | 확인할 결과 |
| --- | --- | --- |
| 00 | [재고 조회를 4배 빠르게 해도 주문은 왜 그대로일까요?](lessons/00-orders.md) | 순차·병렬 HTTP 요청과 정답 검증 |
| 01 | [SLI와 SLO로 느린 성공과 빠른 실패 구분하기](lessons/01-slo.md) | 좋은 요청의 조건과 남은 오류 예산 |
| 02 | [RED와 USE로 어느 인스턴스부터 조사할까요?](lessons/02-red-use.md) | 서비스 이상과 CPU 제한 연결 |
| 03 | [세상에 없던 260ms가 평균 p99에 나타난 이유](lessons/03-histograms.md) | 히스토그램 병합과 백분위 계산 |
| 04 | [OpenTelemetry는 세 서비스가 같은 주문을 처리한 줄 어떻게 알까요?](lessons/04-context.md) | HTTP 문맥 전파와 추적 누락 찾기 |
| 05 | [분산 트레이스에서 똑같은 120ms를 구별하는 법](lessons/05-traces.md) | Tempo·Loki·Prometheus 대조 |
| 06 | [임계 경로를 따라 어디부터 줄일까요?](lessons/06-critical-path.md) | 두 병렬 경로의 개선 효과 예측 |
| 07 | [팬아웃이 커질수록 드문 지연이 흔해지는 이유](lessons/07-tail.md) | 호출 수와 느린 응답 확률 계산 |

## 2부. 지연을 재현하고 원인을 좁힐 때

| 강의 | 질문 | 확인할 결과 |
| --- | --- | --- |
| 08 | [로드 밸런서 뒤에서 한 대만 바쁜 이유](lessons/08-balancing.md) | Nginx 가중치와 인스턴스별 분포 |
| 09 | [PostgreSQL 연결을 기다렸을까요, 쿼리가 늦었을까요?](lessons/09-database.md) | 연결 풀 경합·SQL 실행·복제 지연 구분 |
| 10 | [Kafka에 한 건만 남았는데 왜 영수증이 늦을까요?](lessons/10-kafka.md) | 파티션별 지연과 처리 완료 추적 |
| 11 | [타임아웃 뒤 재시도는 언제 부하를 키울까요?](lessons/11-retries.md) | 호출 증폭과 시간 예산 |
| 12 | [대기열을 줄이면 장애가 해결될까요?](lessons/12-backpressure.md) | 역압·거부·회복 시간 비교 |
| 13 | [쿠버네티스 노드에 여유가 있는데 파드가 왜 멈출까요?](lessons/13-kubernetes.md) | CPU 한도와 제한 주기의 분모 |
| 14 | [eBPF 기록과 분산 트레이스를 어떻게 맞출까요?](lessons/14-ebpf.md) | 스레드의 조건 대기와 실행 대기 |
| 15 | [주문 지연의 원인과 회복을 어떻게 입증할까요?](lessons/15-incident.md) | 두 가설을 검증하고 변경과 원복 보고 |

## 수료 과제

같은 주문의 재고 시간, 결제 시간, 연결 획득, SQL 실행을 기록하세요. 한 조건만 바꿔서 무엇이 빨라졌는지 확인하고, 원래 조건으로 돌아간 뒤 결과도 함께 제출합니다. [15강 보고 예시](lessons/15-incident.md)와 비교한 다음 [온프레미스 모니터링](../onprem-monitoring/README.md)에서 수집 환경을 구성할 수 있습니다.
