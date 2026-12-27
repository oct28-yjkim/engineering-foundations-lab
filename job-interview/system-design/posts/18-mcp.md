# 18. 여러 팀의 MCP 도구 등록소

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 공용 AI 플랫폼 운영](../../../ai-inference/ai-platform/README.md)

팀 20개가 각자 도구 15개를 공개합니다. 그중 5개 이름은 팀마다 반복됩니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

팀·서버·도구·버전을 고유 키로 두고 표시 이름과 호출 경로를 분리합니다. 조회와 실제 호출 권한을 각각 확인합니다.

## 규모 계산

등록 항목은 300개이며 반복되는 이름 5개만으로 100개 항목을 가리킵니다. 이름 하나로 대상을 정하면 모호합니다.

## 대안 비교

팀별 별칭은 짧지만 이관 때 의미가 달라질 수 있습니다. 실제 실행 기록에는 고정 식별자를 남깁니다.

</details>

## 조건이 바뀌면

> 클라이언트가 도구 목록을 저장해 두면 어떻게 권한을 회수합니까?
>
> How do you revoke a tool when clients cache the catalog?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>소유 팀이 바뀌면 기존 승인을 재검토하고 이전 경로로 호출이 중단되는지 확인합니다. 목록 캐시도 함께 검사합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>실행 시점에 게이트웨이가 현재 정책을 다시 확인합니다. 오래된 목록에서 호출해도 백엔드에 요청이 도착하지 않는지 시험합니다.</p>
<p lang="en">I’d recheck policy at the gateway on every invocation. I’d use a stale catalog to verify that a revoked call never reaches the backend.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 비용을 팀별로 정산하는 원장](19-cost.md)
