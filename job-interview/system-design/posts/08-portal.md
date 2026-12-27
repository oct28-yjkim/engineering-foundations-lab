# 08. 개발자 셀프서비스 포털

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 개발자 셀프서비스](../../../platform-engineering/self-service/README.md)

하루 60건을 신청하고 한 건은 저장소·권한·배포·관측 네 단계입니다. 재시도 단위는 무엇일까요?

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

신청 API가 작업 ID를 발급하고 단계마다 목표와 완료 상태를 남깁니다. 사용자는 같은 주소에서 진행 상황과 담당 팀을 확인합니다.

## 규모 계산

정상 작업은 하루 240단계입니다. 마지막 단계에서만 6건 실패하면 해당 단계만 재시도해 총 246번 실행합니다.

## 대안 비교

하나의 스크립트는 시작이 쉽지만 중간 실패를 해석하기 어렵습니다. 단계별 기록에는 추가 저장 비용이 듭니다.

</details>

## 조건이 바뀌면

> 신규 등록에서 팀이 직접 결정할 범위는 어디까지입니까?
>
> Which parts of onboarding should remain under the team’s control?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>완료 응답이 사라졌다면 원격 자원의 소유 키를 읽습니다. 이미 존재하면 같은 신청에 연결하고 충돌할 때는 운영 검토로 보냅니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>팀은 서비스 소유자와 허용된 크기를 고릅니다. 플랫폼은 권한 범위를 검사하고 실제 적용 전에 변경 계획을 보여 줍니다.</p>
<p lang="en">I’d let teams choose the owner and a supported size. The platform checks permissions and shows the plan before applying it.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 기능 플래그 배포](09-flags.md)
