# 17. 분산 추적 수집망

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 서비스 신뢰성 엔지니어링](../../../platform-engineering/sre/README.md)

초당 요청 2,000건에 요청당 12개 구간, 구간당 평균 500바이트입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

수집기에서 필요한 필드를 남기고 같은 추적의 구간을 모읍니다. 오류와 느린 요청을 우선 보존하는 규칙을 둡니다.

## 규모 계산

평균 초당 24,000개 구간에 12MB/s입니다. 하루 약 1.04TB이며 균일한 10% 보존이면 약 104GB입니다.

## 대안 비교

처음에 표본을 고르면 부하가 줄고 마지막에 고르면 오류를 살리기 쉽습니다. 후자는 판단 대기 중 저장 공간이 필요합니다.

</details>

## 조건이 바뀌면

> 실패한 요청을 보존해야 한다면 어디에서 표본을 고릅니까?
>
> Where do you sample if you must retain failed requests?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>10초 동안 전체 구간을 기다리면 원문만 약 120MB입니다. 늦게 온 구간과 초과 폐기량을 확인합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>추적 결과가 모이는 수집기에서 결정하겠습니다. 늦게 도착한 오류를 놓치는지 보기 위해 시간 초과와 버퍼 초과를 측정합니다.</p>
<p lang="en">I’d sample at the collector once the outcome is known. I’d track timeouts and buffer overflows to see which late failures we might miss.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 여러 팀의 MCP 도구 등록소](18-mcp.md)
