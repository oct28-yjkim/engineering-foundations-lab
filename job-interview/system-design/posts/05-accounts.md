# 05. 여러 AWS 계정의 통합 로그인

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 워크로드 신원과 접근 회수](../../../identity/workload-identity/README.md)

팀 12개가 각자 개발·운영 계정을 사용합니다. 팀별 읽기와 배포를 분리합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

계정 원장, 신원 공급자 그룹, 권한 세트 할당을 연결합니다. 사람은 연합 로그인으로, 자동화는 전용 주체로 기록합니다.

## 규모 계산

계정 24개에 두 권한 묶음을 각각 할당하면 검토할 조합은 48개입니다. 사용자를 직접 할당하면 인원 변동마다 검토량이 커집니다.

## 대안 비교

역할을 공유하면 관리가 단순해지는 대신 예외가 섞일 수 있습니다. 공통 정책과 운영 승인 예외를 분리합니다.

</details>

## 조건이 바뀌면

> 접근 권한 회수를 어떻게 입증하겠습니까?
>
> How do you demonstrate that access was removed?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>퇴사 이벤트 전달이 15분 늦어지면 새 발급과 이미 발급된 세션을 별도로 확인합니다. 마지막 성공과 첫 거부 시각을 남깁니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>새 로그인과 이미 열린 세션을 따로 시험하겠습니다. 각 계정에서 마지막 성공 시각과 첫 거절 시각을 남기겠습니다.</p>
<p lang="en">I’d test a fresh login and an existing session separately. For each account, I’d record the last success and the first denial.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 두 리전의 주문 접수](06-regions.md)
