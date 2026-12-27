# 07. 전사 비밀값 교체

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 워크로드 신원과 접근 회수](../../../identity/workload-identity/README.md)

서비스 200개가 각각 자격 증명 두 개를 30일마다 교체합니다. 한 시간에 최대 20개를 검증할 수 있습니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

중앙 저장소에서 새 버전을 발급하고 소비자의 새 연결 성공을 확인한 뒤 이전 값을 회수합니다. 감사에는 버전과 결과만 남깁니다.

## 규모 계산

400개를 한꺼번에 시작하면 최소 20시간입니다. 날짜를 고르게 나누면 하루 평균 약 13.3개입니다.

## 대안 비교

짧은 임대는 노출 시간을 줄이지만 발급 서비스 장애에 민감합니다. 갱신 간격과 중단 허용 시간을 같이 정합니다.

</details>

## 조건이 바뀌면

> 트래픽을 유지하면서 자격 증명을 어떻게 교체합니까?
>
> How do you rotate credentials without losing active traffic?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>앱 하나만 이전 버전을 쓴다면 새 연결과 오래된 연결 풀을 구분합니다. 전환 확인이 없는 소비자는 예외로 기록하고 담당자를 호출합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>두 자격 증명이 유효한 구간에 새 연결부터 전환하겠습니다. 이전 자격 증명으로 연결하는 클라이언트가 남았는지 확인한 뒤 회수합니다.</p>
<p lang="en">I’d move new connections to the new credential during a short overlap. I’d revoke the old one once clients stop using it.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 개발자 셀프서비스 포털](08-portal.md)
