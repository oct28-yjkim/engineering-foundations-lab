# 서점 상담 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 환경](../environment.md) · [강의 목록](../README.md#practice) · [코드](shop.py) · [테스트](test_shop.py)

Windows의 Python 3.12.14와 Botocore 1.45.5에서 단위 테스트 13개를 통과했습니다. 입문 8강용 11개와 기능별 실습용 2개입니다. 입문 강의의 SDK 검사는 강의별 요청 8개와 관리형 검색 설정 3개를 합친 11가지 요청 형태를 확인합니다. Botocore의 서비스 모델로 필드와 자료형을 대조했습니다.

| 강의 | 실습에서 바꾼 조건 | 관찰한 결과 |
| --- | --- | --- |
| [05](../lessons/05-schema.md#result) | 기한 3, 7, 문자열 ‘3’ | 안내, 검토, 형식 오류로 구분 |
| [09](../lessons/09-filter.md#result) | 행사 도서 규정 1~3판 | P2-v1, P2-v2, 일치 없음 |
| [10](../lessons/10-retrieve.md#result) | 두 번째 후보를 일반 도서로 교체 | 상위 두 건에서 적중이 1에서 0으로 바뀜 |
| [11](../lessons/11-citations.md#result) | 같은 답변에 배송 안내와 반품 규정 인용 | 배송 안내는 보류, P2-v2는 통과 |
| [20](../lessons/20-apply.md#result) | 개입 없음, 정책 개입, 결과 누락 | 진행, 보류, 보류 |
| [21](../lessons/21-grounding.md#result) | 구판·적용판과 7일·3일 조합 | P2-v2와 3일만 두 검사 모두 통과 |
| [25](../lessons/25-cache.md#result) | 가상 단가와 읽기 0·1·3회 | 절감량 −20, 12, 76 |
| [37](../lessons/37-tools.md#result) | B-102 조회, B-101 조회, 환불 | 3일 반환, 거절, 거절 |

## 브라우저와 연결한 범위

[Browser 02강](../../../ai-agents/agentcore-browser/lessons/02-remote-session.md)의 Playwright로 로컬 Chrome을 열고 가상 서점을 조회했습니다. 두 줄의 출력을 `37 --from-browser`로 전달해 B-102, P2-v2, 3일을 확인했습니다. 응답에서 금액과 메모를 제외하는 조건은 단위 테스트로 검사했습니다.

## AWS에서 따로 확인할 범위

실제 모델, 지식 기반, 가드레일과 원격 브라우저를 호출하지 않았습니다. 요청 예시의 ID는 자리표시자입니다. 실제 모델의 기능 지원 여부, IAM 권한, 검색 순위, 판정 점수, 캐시 적중률과 청구액은 이 결과로 확인할 수 없습니다. [선택 실습](../environment.md)에 유료 모델 호출 범위를 따로 표시했습니다.

<a id="cases"></a>

## 기능별 실습 57편

각 글의 첫 LAB은 합성 입력으로 조건을 바꾸고 실제 Python 출력과 본문의 예상 출력을 비교합니다. 두 번째 LAB은 [요청 예제](requests.json)를 읽습니다. [단위 테스트](test_requests.py)는 예제와 본문이 일치하는지 검사합니다. Botocore 1.45.5가 있으면 SDK 입력 86건을 서비스 모델과 대조합니다. SDK 외부 설정과 모델 고유 본문의 의미, IAM 권한, 리전별 가용성은 이 검사로 판정할 수 없습니다. AWS 자원 생성, 유료 추론과 실제 결제는 실행하지 않았습니다.

| 강의 | 바꿔 볼 조건 | 통과할 때 | 그 외 |
| --- | --- | --- | --- |
| [03a InvokeModel 직접 호출](../lessons/03a-invoke.md#result) | 모델과 본문 규격이 맞나? | 본문 전송 | 요청 형식 수정 |
| [03b OpenAI 및 Anthropic 호환 API](../lessons/03b-compat.md#result) | 이전 맥락이 연결됐나? | 후속 질문 처리 | 주문 다시 확인 |
| [03c Bedrock API 키](../lessons/03c-api-keys.md#result) | 세션과 키가 모두 유효한가? | 권한 확인 | 자격 갱신 |
| [04a 응답 스트리밍](../lessons/04a-stream.md#result) | 정상 종료 이벤트가 있었나? | 답변 확정 | 부분 응답 표시 |
| [04b 모델 추론 설정](../lessons/04b-reasoning.md#result) | 시간 안에 예외를 맞혔나? | 후보 유지 | 설정 재검토 |
| [05a Prompt Management](../lessons/05a-prompt-version.md#result) | 버전과 입력을 기록했나? | 같은 조건으로 재시험 | 비교 보류 |
| [05b 프롬프트 최적화](../lessons/05b-optimize.md#result) | 기존 조건보다 개선됐나? | 후보 저장 | 기존 설정 유지 |
| [06a 문서 한 건으로 질문하기](../lessons/06a-one-document.md#result) | 조항이 실제로 있나? | 인용과 함께 안내 | 추가 문서 요청 |
| [06b Managed Knowledge Base와 고객 관리형 지식 기반](../lessons/06b-kb-choice.md#result) | 기존 벡터 저장소를 유지해야 하나? | 지원 저장소 연결 검토 | 관리형 커넥터 검토 |
| [07 문서 수집과 동기화](../lessons/07-sync.md#result) | 변경분이 검색에 보이나? | 새 판본 사용 | 게시 보류 |
| [08 벡터 저장소와 문서 분할](../lessons/08-chunking.md#result) | 조건과 기한이 함께 있나? | 근거 후보 유지 | 분할 재검토 |
| [12 하이브리드 검색](../lessons/12-hybrid.md#result) | 원하는 코드가 상위에 있나? | 판본 대조 | 검색 설정 확인 |
| [13 재순위 모델과 Rerank API](../lessons/13-rerank.md#result) | 후보에 정답이 있나? | 순서 재평가 | 검색 범위 점검 |
| [14a 커넥터와 문서별 접근 제어](../lessons/14a-document-acl.md#result) | 원본 열람 권한이 있나? | 후보에 포함 | 검색 단계에서 제외 |
| [14b Kendra GenAI 인덱스 연결](../lessons/14b-kendra.md#result) | 같은 원본을 찾았나? | 본문 판본 비교 | 연결과 권한 조사 |
| [15 정형 데이터 쿼리](../lessons/15-structured.md#result) | 요청한 주문 한 건인가? | 주문일 대조 | 실행 또는 응답 보류 |
| [16 Neptune Analytics 기반 GraphRAG](../lessons/16-graph.md#result) | 상품에서 조항까지 연결됐나? | 두 출처 확인 | 빠진 관계 조사 |
| [17 Agentic Retrieval](../lessons/17-agentic.md#result) | 두 조건에 모두 근거가 있나? | 안내 후보 작성 | 미확인 항목 보류 |
| [18a RAG 평가 지표](../lessons/18a-rag-metrics.md#result) | 필수 조항이 모두 검색됐나? | 답변 근거 평가 | 검색 단계 점검 |
| [18b Bedrock RAG 평가 작업](../lessons/18b-rag-jobs.md#result) | 양쪽에 같은 질문이 있나? | 단계별 결과 비교 | 미완료로 분리 |
| [19 모델 평가와 LLM 심사](../lessons/19-judge.md#result) | 사람과 심사 결과가 일치하나? | 집계 포함 | 원문 재검토 |
| [20a Bedrock Guardrails](../lessons/20a-guardrail-policy.md#result) | 검사를 끝내고 허용했나? | 허용한 내용만 사용 | 전송 보류 |
| [22 Automated Reasoning checks](../lessons/22-automated-reasoning.md#result) | 적용 조건과 경과일이 명확한가? | 규칙 대조 | 추가 질문 |
| [23 조직 단위 Guardrails 적용](../lessons/23-org-guardrails.md#result) | 버전과 적용 결과가 모두 맞나? | 단계적 확대 | 확대 중지 |
| [26a 배치 추론](../lessons/26a-batch.md#result) | 모든 ID에 성공 결과가 있나? | 요약 게시 | 실패와 누락 분리 |
| [26b 비동기 단건 추론](../lessons/26b-async.md#result) | 완료했고 결과도 있나? | 다운로드 허용 | 상태 확인 |
| [26c 서비스 등급](../lessons/26c-tiers.md#result) | 일반 호출 여유가 충분한가? | 계획대로 전송 | 야간 요청 지연 |
| [27a Provisioned Throughput](../lessons/27a-throughput.md#result) | 입력과 출력 요구량을 모두 충족하나? | 비용 비교 | 용량 다시 산정 |
| [27b 지연 최적화 추론 · 미리보기](../lessons/27b-latency.md#result) | 최적화가 실제 적용됐나? | 최적화 표본으로 집계 | 기본 표본으로 분리 |
| [28a 애플리케이션 추론 프로필](../lessons/28a-profile.md#result) | 프로필이 팀과 일치하나? | 팀별 사용량 합산 | 미분류로 조사 |
| [28b Projects](../lessons/28b-projects.md#result) | 호출이 지정한 프로젝트에 속하나? | 업무별 집계 | 잘못된 경로 확인 |
| [29a LiteLLM과 Bedrock 연결](../lessons/29a-litellm.md#result) | 승인된 경로이고 예산 안인가? | 테스트 호출 | 경로 점검 |
| [29b Intelligent Prompt Routing](../lessons/29b-prompt-routing.md#result) | 언어별 목표를 충족하나? | 비교 범위 확대 | 기존 모델 유지 |
| [29c Bedrock Gateway 및 Smart Routing · 제한 미리보기](../lessons/29c-smart-routing.md#result) | 예산과 검증 기준을 충족하나? | 제한적 적용 검토 | 관찰 유지 |
| [30a AWS PrivateLink](../lessons/30a-privatelink.md#result) | 해석한 주소가 대상 인터페이스에 속하나? | 연결과 권한 점검 | DNS 경로 수정 |
| [30b 데이터 보존 정책](../lessons/30b-retention.md#result) | 원문 저장 경로를 모두 점검했나? | 정책 준수 검토 | 저장 경로 조사 |
| [31a 멀티모달 입력](../lessons/31a-multimodal.md#result) | 합계에서 할인을 빼면 승인액인가? | 주문 원장 대조 | 사람 검토 |
| [31b Bedrock Data Automation](../lessons/31b-automation.md#result) | 필수 필드가 있고 원장과 맞나? | 정산표 후보 | 검수 대기 |
| [32 임베딩 모델 직접 호출](../lessons/32-embeddings.md#result) | 기대 조항이 상위에 있나? | 표현별 성능 집계 | 실패 표현 수집 |
| [33 지도 미세 조정과 강화 미세 조정](../lessons/33-tuning.md#result) | 채점 규칙이 오답을 가려내나? | 보상 기반 방식 검토 | 모범 답변과 기준 보완 |
| [34 모델 증류](../lessons/34-distill.md#result) | 독립 정답 기준을 통과했나? | 지연과 비용 비교 | 오답 유형 보완 |
| [35a Custom Model Import](../lessons/35a-import.md#result) | 파일과 형식이 모두 맞나? | 등록 후 예제 비교 | 원본 패키지 점검 |
| [35b Bedrock Marketplace](../lessons/35b-marketplace.md#result) | 시험 종료 후 자원이 남았나? | 소유자와 정리 확인 | 청구 내역 대조 |
| [36a Harness와 Runtime](../lessons/36a-harness-runtime.md#result) | 조회 예산이 남았나? | 첫 조회 허용 | 추가 조회 보류 |
| [36b Bedrock Flows](../lessons/36b-flows.md#result) | 유효한 조항이 한 건인가? | 안내 생성 | 담당자 검토 |
| [36c Agents Classic · 기존 고객용](../lessons/36c-classic.md#result) | 동작과 결과가 모두 일치하나? | 전환 후보 | 기존 별칭 유지 |
| [36d Claude Managed Agents for Amazon Bedrock · 미리보기](../lessons/36d-managed-agents.md#result) | 정상 종료하고 결과도 확인했나? | 검토 요청 | 이벤트별 후속 처리 |
| [37a Registry](../lessons/37a-registry.md#result) | 승인한 대상과 일치하나? | 연결 후보로 선택 | 담당자 재검토 |
| [37b Gateway](../lessons/37b-gateway.md#result) | 명세와 인자가 일치하나? | 주문 한 건 조회 | 호출 전 거절 |
| [37c Identity와 Policy](../lessons/37c-identity-policy.md#result) | 담당 주문의 읽기인가? | 최소 필드 반환 | 요청 거절 |
| [46 Memory](../lessons/46-memory.md#result) | 같은 사용자와 세션인가? | 현재 주문 맥락 사용 | 선호만 다시 검색 |
| [47a 웹 검색 도구](../lessons/47a-web-search.md#result) | 공개 자료로 확인할 내용인가? | 웹 공지 출처 표시 | 사내 규정으로 분리 |
| [47b 양방향 음성 스트리밍](../lessons/47b-speech.md#result) | 현재 답변에 속한 음성인가? | 재생 대기 | 이전 조각 폐기 |
| [48 Code Interpreter](../lessons/48-code-interpreter.md#result) | 결제액과 일치하나? | 검토용 초안 | 차액 조사 |
| [49 Payments](../lessons/49-payments.md#result) | 승인 범위 안의 새 요청인가? | 처리 대기 등록 | 기존 상태 확인 |
| [50a Observability](../lessons/50a-observability.md#result) | 두 구간이 겹치나? | 중복 시간 제외 | 순차 시간 합산 |
| [50b Evaluations와 Optimization](../lessons/50b-evaluations.md#result) | 정확도 향상과 권한 준수를 모두 만족하나? | 제한된 비교 실험 | 기존 버전 유지 |
