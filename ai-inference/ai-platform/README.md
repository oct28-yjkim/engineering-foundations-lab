# 공용 AI 플랫폼 운영

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

공급자 전환과 도구 호출에 걸친 한 요청을 추적하고 팀별 사용량과 비용을 맞춥니다.

## 먼저 손으로 풀어 보기

서점 상담 팀은 주 모델과 예비 모델만 승인했습니다. 주 모델이 중단됐고 예비 모델의 예상 비용은 6점입니다. 별도 외부 모델은 1점에 동작합니다. 남은 예산이 5점이면 어디로 보낼까요?

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 가장 싼 모델이 살아 있는데 왜 요청을 보류할까요?](lessons/01-fallback.md) | 모델 선택 또는 보류 | [03. 라우팅·재시도·fallback·cooldown](../../ai-inference/litellm/lessons/03-routing-fallback.md) |
| [02. 한 질문에 비용 기록이 세 번 왔습니다. 얼마를 정산할까요?](lessons/02-ledger.md) | 팀별 사용액 | [04. 가상 키·팀·예산·rate limit](../../ai-inference/litellm/lessons/04-virtual-keys-budgets.md) |
| [03. 도구 호출 로그가 있는데 왜 상담 기록에는 빠져 있을까요?](lessons/03-trace.md) | 누락 단계 확인 | [MCP 백엔드 온보딩 가이드 초안](../../ai-agents/mcp-gateway-registry/backend-onboarding.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py fallback 5
```

첫 실행 결과에 `choice=hold`가 보이면 [첫 실습](lessons/01-fallback.md)에서 조건을 바꿔 보세요.

[전체 20단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/ai_platform_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
