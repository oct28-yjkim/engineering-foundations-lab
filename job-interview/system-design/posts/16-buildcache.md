# 16. 빌드 캐시 설계

[시스템 설계 문제 목록](../README.md) · [관련 과정 · GitOps와 지속적 배포](../../../platform-engineering/gitops/README.md)

하루 800회 빌드가 의존성 준비에 3분씩 씁니다. 적중 시 30초, 적중률은 75%입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

신뢰 범위별로 저장소를 나누고 도구 버전과 잠금 파일을 키에 포함합니다. 캐시가 없어도 같은 산출물을 만들 수 있게 합니다.

## 규모 계산

600회 × 2.5분으로 하루 1,500분을 아낍니다. 저장과 전송 비용, 실패 재시도는 따로 계산합니다.

## 대안 비교

전역 공유는 적중률을 높이지만 잘못된 결과의 영향도 커집니다. 외부 기여 코드와 배포 빌드의 쓰기 권한을 구분합니다.

</details>

## 조건이 바뀌면

> 캐시 결과를 재사용해도 되는지 어떻게 확인합니까?
>
> How would you verify a cache hit is safe to reuse?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>동시에 같은 키가 사라졌다면 최초 생성 작업만 시작하고 나머지 작업의 대기 시간을 제한합니다. 장기 장애에는 캐시 없이 진행합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>소스와 의존성, 도구 버전이 캐시 키에 포함됐는지 확인합니다. 다른 신뢰 영역에서 생성된 결과는 따로 검증합니다.</p>
<p lang="en">I’d check that the key covers the source, dependencies, and toolchain. I’d verify the origin of artifacts from another trust domain before reuse.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 분산 추적 수집망](17-traces.md)
