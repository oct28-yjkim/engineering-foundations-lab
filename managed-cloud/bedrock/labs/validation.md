# 서점 상담 실습 검증 기록

[실습 환경](../environment.md) · [강의 목록](../README.md#practice) · [코드](shop.py) · [테스트](test_shop.py)

Windows의 Python 3.12.14와 Botocore 1.45.5에서 로컬 단위 테스트 11개를 통과했습니다. 그중 SDK 검사 한 건은 강의별 요청 8개와 관리형 검색 설정 3개를 합친 11가지 요청 형태를 확인합니다. Botocore의 서비스 모델로 필드와 자료형을 대조했습니다.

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

## 기능별 실습 9편

각 글의 첫 LAB은 합성 입력으로 조건을 바꾸고 실제 Python 출력과 본문의 예상 출력을 비교합니다. 두 번째 LAB은 [요청 예제](requests.json)를 읽습니다. [단위 테스트](test_requests.py)는 예제와 본문이 일치하는지 검사합니다. Botocore 1.45.5가 있으면 SDK 입력 17건을 서비스 모델과 대조합니다. SDK 외부 설정과 모델 고유 본문의 의미, IAM 권한, 리전별 가용성은 이 검사로 판정할 수 없습니다. AWS 자원 생성, 유료 추론과 실제 결제는 실행하지 않았습니다.

| 강의 | 바꿔 볼 조건 | 통과할 때 | 그 외 |
| --- | --- | --- | --- |
| [36a Harness와 Runtime](../lessons/36a-harness-runtime.md#result) | 조회 예산이 남았나? | 첫 조회 허용 | 추가 조회 보류 |
| [37a Registry](../lessons/37a-registry.md#result) | 승인한 대상과 일치하나? | 연결 후보로 선택 | 담당자 재검토 |
| [37b Gateway](../lessons/37b-gateway.md#result) | 명세와 인자가 일치하나? | 주문 한 건 조회 | 호출 전 거절 |
| [37c Identity와 Policy](../lessons/37c-identity-policy.md#result) | 담당 주문의 읽기인가? | 최소 필드 반환 | 요청 거절 |
| [46 Memory](../lessons/46-memory.md#result) | 같은 사용자와 세션인가? | 현재 주문 맥락 사용 | 선호만 다시 검색 |
| [48 Code Interpreter](../lessons/48-code-interpreter.md#result) | 결제액과 일치하나? | 검토용 초안 | 차액 조사 |
| [49 Payments](../lessons/49-payments.md#result) | 승인 범위 안의 새 요청인가? | 처리 대기 등록 | 기존 상태 확인 |
| [50a Observability](../lessons/50a-observability.md#result) | 두 구간이 겹치나? | 중복 시간 제외 | 순차 시간 합산 |
| [50b Evaluations와 Optimization](../lessons/50b-evaluations.md#result) | 정확도 향상과 권한 준수를 모두 만족하나? | 제한된 비교 실험 | 기존 버전 유지 |
