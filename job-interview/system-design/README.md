# System Design

[심화 시스템 디자인 70강 / Advanced System Design](advanced/README.md) · [장애 실험 15개 / Labs](advanced/studio.html) · [시니어 면접 10세트 / Cases](advanced/studio.html#case-1)

[기초부터 배우는 30강 / 30 lessons](course/README.md) · [계산 실습 10개 / Labs](course/studio.html) · [영어 모의 면접 / English mocks](course/studio.html#mock-1)

<!-- reading:start -->

<a id="read"></a>

## 주문 알림을 재시도하면 문자가 두 번 갈까?

**Can a retried notification arrive twice?**

**해설 / Reading**　기초 / Basic

알림을 보낸 직후 응답을 잃으면 발신자는 성공 여부를 모릅니다. 새 번호로 다시 보내면 수신 측은 별도 요청으로 볼 수 있습니다.

A lost acknowledgement leaves the sender unsure whether a notification went out. A new ID can make the retry look like a separate request.

면접 답변 예시　같은 알림에는 같은 요청 키를 쓰고, 수신 측이 처리 결과를 얼마나 오래 보존하는지 확인하겠습니다.

Interview answer — I’d reuse the same request key and check how long the receiver remembers completed work.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

동시에 처리할 수 있는 수가 달라질 때 복구 시간을 계산하고 대안을 설명한다.

Compute recovery time at different levels of parallelism and defend an alternative.

[과제 자료 / Exercise material](posts/15-restore.md) · [원리 더 읽기 / Further reading](posts/01-notifications.md)

<!-- reading:end -->

---

설계 면접에서는 요청 한 건을 따라가며 어디에서 실패할 수 있는지 설명해 보세요. 주문이 저장된 직후와 발송 응답이 사라진 직후를 따로 살펴봅니다.

[주문 알림을 안전하게 재시도하기](posts/01-notifications.md)

[Kafka에서 메시지를 다시 읽는 법](../../streaming/kafka/lessons/00-overview-first-message.md) · [Job Interview](../README.md)

## 플랫폼 엔지니어 설계 면접 20문제

아래 수치는 규모를 계산하기 위한 가정입니다. 각 문제에서 요구사항을 먼저 좁히고, 어림 계산과 실패 시 동작을 설명한 뒤 영어 후속 질문에 답해 보세요. 풀이를 펼치면 한 가지 설계 예시와 선택 근거를 확인할 수 있습니다.

| 설계 문제 | 출발 조건 | 연관 실습 |
| --- | --- | --- |
| [02. 개발자 500명의 빌드 대기열](posts/02-runners.md) | 각자 하루 두 번 빌드하고 8시간에 고르게 도착합니다. | [GitOps와 지속적 배포](../../platform-engineering/gitops/README.md) |
| [03. 클러스터 100곳의 공통 변경](posts/03-clusters.md) | 클러스터별 변경과 확인에 4분이 걸립니다. | [GitOps와 지속적 배포](../../platform-engineering/gitops/README.md) |
| [04. 하루 10TB의 로그 수집](posts/04-logs.md) | 십진 단위로 원본 10TB를 매일 받아 7일 보관합니다. | [서비스 신뢰성 엔지니어링](../../platform-engineering/sre/README.md) |
| [05. 여러 AWS 계정의 통합 로그인](posts/05-accounts.md) | 팀 12개가 각자 개발·운영 계정을 사용합니다. | [워크로드 신원과 접근 회수](../../identity/workload-identity/README.md) |
| [06. 두 리전의 주문 접수](posts/06-regions.md) | 평시 초당 6,000건을 양쪽에 같은 비율로 분배합니다. | [서비스 신뢰성 엔지니어링](../../platform-engineering/sre/README.md) |
| [07. 전사 비밀값 교체](posts/07-secrets.md) | 서비스 200개가 각각 자격 증명 두 개를 30일마다 교체합니다. | [워크로드 신원과 접근 회수](../../identity/workload-identity/README.md) |
| [08. 개발자 셀프서비스 포털](posts/08-portal.md) | 하루 60건을 신청하고 한 건은 저장소·권한·배포·관측 네 단계입니다. | [개발자 셀프서비스](../../platform-engineering/self-service/README.md) |
| [09. 기능 플래그 배포](posts/09-flags.md) | 앱 인스턴스 2,400개가 30초마다 설정을 읽습니다. | [GitOps와 지속적 배포](../../platform-engineering/gitops/README.md) |
| [10. 공용 LLM 게이트웨이](posts/10-gateway.md) | 초당 30개 요청, 평균 응답 4초입니다. | [공용 AI 플랫폼 운영](../../ai-inference/ai-platform/README.md) |
| [11. GPU 클러스터 할당](posts/11-gpus.md) | GPU 32개 중 추론에 12개를 예약했습니다. | [공용 AI 플랫폼 운영](../../ai-inference/ai-platform/README.md) |
| [12. 여러 팀이 함께 쓰는 오퍼레이터](posts/12-operator.md) | 관리할 앱 1,200개를 60초마다 모두 확인합니다. | [Go 인프라 프로그래밍](../../platform-engineering/go/README.md) |
| [13. 야간 장애 알림 라우팅](posts/13-alerts.md) | 공통 DB 장애로 30개 서비스가 각각 분당 4건씩 10분간 알립니다.. | [서비스 신뢰성 엔지니어링](../../platform-engineering/sre/README.md) |
| [14. 공유 클러스터의 자원 격리](posts/14-tenants.md) | CPU 100개 중 시스템에 12개를 남기고 여덟 팀에 최소 8개씩 보장합니다.. | [Kubernetes 운영 심화](../../platform-engineering/kubernetes/README.md) |
| [15. 복구 훈련 자동화](posts/15-restore.md) | 서비스 12개를 각각 25분에 복구할 수 있고 세 개를 병렬로 시험할 수 있습니다.. | [서비스 신뢰성 엔지니어링](../../platform-engineering/sre/README.md) |
| [16. 빌드 캐시 설계](posts/16-buildcache.md) | 하루 800회 빌드가 의존성 준비에 3분씩 씁니다. | [GitOps와 지속적 배포](../../platform-engineering/gitops/README.md) |
| [17. 분산 추적 수집망](posts/17-traces.md) | 초당 요청 2,000건에 요청당 12개 구간, 구간당 평균 500바이트입니다.. | [서비스 신뢰성 엔지니어링](../../platform-engineering/sre/README.md) |
| [18. 여러 팀의 MCP 도구 등록소](posts/18-mcp.md) | 팀 20개가 각자 도구 15개를 공개합니다. | [공용 AI 플랫폼 운영](../../ai-inference/ai-platform/README.md) |
| [19. 비용을 팀별로 정산하는 원장](posts/19-cost.md) | 지난달 비용 1,200점 중 900점은 팀에 귀속되고 나머지는 공용입니다. | [공용 AI 플랫폼 운영](../../ai-inference/ai-platform/README.md) |
| [20. PR마다 만드는 개발 환경](posts/20-preview.md) | 하루 120개 PR이 고르게 생성되고 평균 환경 수명이 6시간입니다. | [개발자 셀프서비스](../../platform-engineering/self-service/README.md) |
| [21. 여러 리전의 API 사용량 제한](posts/21-edge.md) | 팀 한 곳에 초당 900건을 허용하고 리전 세 곳에 똑같이 할당합니다. | [Go 인프라 프로그래밍](../../platform-engineering/go/README.md) |

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md)
