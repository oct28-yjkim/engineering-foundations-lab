# 09. 기능 플래그 배포

[시스템 설계 문제 목록](../README.md) · [관련 과정 · GitOps와 지속적 배포](../../../platform-engineering/gitops/README.md)

앱 인스턴스 2,400개가 30초마다 설정을 읽습니다. 긴급 중단 설정은 5초 안에 전달해야 합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

변경 승인과 설정 저장을 중앙에서 관리하고 앱은 검증된 최신 버전을 로컬에 보관합니다. 긴급 변경은 별도 통지 후 버전으로 대조합니다.

## 규모 계산

평균 조회량은 초당 80건입니다. 5초 주기로 바꾸면 480건이며 전송과 처리 지연까지 더하면 5초 목표를 넘길 수 있습니다.

## 대안 비교

폴링은 복구가 단순하고 푸시는 반영이 빠릅니다. 알림을 놓치는 경우를 대비해 주기적인 버전 대조도 둡니다.

</details>

## 조건이 바뀌면

> 연결이 끊겨 기능 설정이 오래되면 어떻게 합니까?
>
> What should an isolated instance do with stale flags?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>연결이 끊긴 인스턴스에는 기능별 만료 동작을 정합니다. 결제 보호 기능과 화면 실험의 실패 기본값을 다르게 둡니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>화면 설정은 마지막 정상값을 유지하겠습니다. 접근 권한과 관련된 설정은 유효 기간이 지나면 보수적으로 차단합니다.</p>
<p lang="en">I’d keep the last known layout settings. For an access flag, I’d deny access once the cached decision expires.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 공용 LLM 게이트웨이](10-gateway.md)
