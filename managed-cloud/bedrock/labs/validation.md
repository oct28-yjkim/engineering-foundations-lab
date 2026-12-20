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
