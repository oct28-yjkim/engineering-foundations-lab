# 19. 비용을 팀별로 정산하는 원장

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 공용 AI 플랫폼 운영](../../../ai-inference/ai-platform/README.md)

지난달 비용 1,200점 중 900점은 팀에 귀속되고 나머지는 공용입니다. 두 팀의 공용 사용량 비는 2대 1입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

원천 명세를 변경하지 않고 귀속 규칙과 개정별 계산 결과를 보존합니다. 미확인 비용은 별도 계정으로 둡니다.

## 규모 계산

공용분 300점을 200점과 100점으로 나눕니다. 직접 비용 합계와 더해 1,200점이 맞는지 확인합니다.

## 대안 비교

모두 사용량으로 배부하면 정산이 쉽지만 유휴 약정 책임이 흐려집니다. 고정비와 변동비를 분리하는 대안도 비교합니다.

</details>

## 조건이 바뀌면

> 수정된 월 청구액은 어떻게 감사합니까?
>
> How do you audit a revised monthly charge?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>마감 후 30점 환불이 오면 기존 기간의 계산을 덮지 않고 조정 내역을 연결합니다. 총액 1,170점을 다시 대조합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>기존 1,200점 청구를 보존하고 30점 환불을 연결하겠습니다. 두 기록으로 1,170점이 재현되는지 검산합니다.</p>
<p lang="en">I’d keep the original 1,200-credit charge and link a 30-credit adjustment. An auditor should be able to reproduce the 1,170-credit total.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · PR마다 만드는 개발 환경](20-preview.md)
