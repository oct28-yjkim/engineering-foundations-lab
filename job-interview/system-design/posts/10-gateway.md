# 10. 공용 LLM 게이트웨이

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 공용 AI 플랫폼 운영](../../../ai-inference/ai-platform/README.md)

초당 30개 요청, 평균 응답 4초입니다. 요청당 평균 출력은 500토큰입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

요청 주체와 팀을 확인하고 비용을 예약한 뒤 승인된 모델만 선택합니다. 각 시도와 스트리밍 종료를 따로 기록합니다.

## 규모 계산

정상 상태 평균 동시 요청은 30 × 4 = 120개, 출력 수요는 초당 15,000토큰입니다. 입력 토큰과 긴 응답은 별도로 산정합니다.

## 대안 비교

팀마다 전용 용량을 두면 격리가 쉽지만 유휴 비용이 큽니다. 최소 보장량 위에서 남는 용량을 공유합니다.

</details>

## 조건이 바뀌면

> 대체 모델을 호출할 때 팀 예산을 어떻게 지킵니까?
>
> How do you keep provider failover within a tenant’s budget?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>주 공급자가 중단되면 신규 요청부터 예비 모델로 전환합니다. 이미 전송 중인 답변은 부분 응답으로 표시하고 도구 실행 결과부터 확인합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>처음 시도의 미확정 비용을 남겨 두고 대체 모델 비용까지 예약할 수 있는지 확인하겠습니다. 정산은 시도별로 한 번만 합니다.</p>
<p lang="en">I’d keep the first attempt’s pending cost on hold and check whether we can reserve the fallback cost too. I’d settle each attempt once.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · GPU 클러스터 할당](11-gpus.md)
