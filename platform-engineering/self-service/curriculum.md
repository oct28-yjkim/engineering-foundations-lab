# 개발자 셀프서비스 20단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 17문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [서비스 신청서에 노드 종류까지 물어봐야 할까요?](lessons/01-template.md)
2. [카탈로그에만 등록된 서비스를 다시 신청하면 두 개가 생길까요?](lessons/02-resume.md)
3. [첫 배포 시간이 30분에서 10분으로 줄었는데 왜 불만이 늘었을까요?](lessons/03-onboarding.md)

## 내부 사용자의 문제 정의

함께 읽기 · [Backstage 템플릿](https://backstage.io/docs/features/software-templates/writing-templates/) · [소프트웨어 카탈로그](https://backstage.io/docs/features/software-catalog/descriptor-format/)

### 04. 플랫폼 제품 범위

서비스 신청 30건 중 권한 대기 18건, 저장소 개설 3건입니다. 첫 개선은?

<details>
<summary>풀이와 확인 기준</summary>
<p>권한 대기의 소요 시간을 확인합니다. 빈도와 지연의 곱이 큰 단계를 먼저 줄여 같은 기간으로 비교합니다.</p>
</details>

### 05. 표준 경로

신규 팀이 14개 옵션 중 11개를 항상 기본값으로 둡니다. 줄여도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>결정이 필요한 세 항목부터 보여 주고 나머지 기본값의 적용 결과와 예외 신청 경로를 공개합니다.</p>
</details>

### 06. 담당 팀

팀이 합쳐진 뒤 담당자 없는 서비스가 8개입니다. 완료 조건은?

<details>
<summary>풀이와 확인 기준</summary>
<p>담당 그룹과 연락 경로를 다시 연결하고 실제 인수자가 경보와 문서에 접근 가능한지 확인합니다.</p>
</details>

### 07. TechDocs

코드 v4에 문서는 v2입니다. 최신이라는 표시를 믿어도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>문서 생성에 쓴 커밋과 배포된 버전을 함께 표시하고 해당 버전의 시작 명령을 검증합니다.</p>
</details>

### 08. 템플릿 갱신

새 템플릿에 보안 기본값을 넣었습니다. 기존 40개 앱도 바뀔까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>이미 생성된 앱의 버전을 조사합니다. 차이를 검토할 변경 요청과 점진적 이전 순서를 만듭니다.</p>
</details>

## 셀프서비스 API

함께 읽기 · [Crossplane Composition](https://docs.crossplane.io/latest/composition/compositions/) · [Terraform 모듈](../../provisioning/terraform/lessons/04-modules-lifecycle.md) · [조정 루프](https://kubernetes.io/docs/concepts/architecture/controller/)

### 09. 신청 식별자

같은 키로 데이터베이스 크기가 다른 요청이 들어왔습니다. 성공 응답을 재사용할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>이전 입력과 다르면 충돌로 돌려줍니다. 변경은 별도 개정으로 처리합니다.</p>
</details>

### 10. 비동기 생성

DB 생성은 10분, HTTP 제한은 30초입니다. 응답에 무엇을 줄까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>작업 ID와 조회 주소를 돌려주고 접수·처리·실패·완료를 구분합니다. 접수 완료를 DB 준비 완료로 표시하지 않습니다.</p>
</details>

### 11. Crossplane

DB와 연결 설정 중 설정만 준비됐습니다. 상위 자원을 Ready로 볼까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>의존하는 구성 자원과 실제 연결을 확인한 뒤 준비를 표시합니다. 어떤 자원이 지연됐는지도 남깁니다.</p>
</details>

### 12. 관리 책임

Terraform과 컨트롤러가 같은 복제본 수를 번갈아 수정합니다. 어느 수치를 바꿀까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>수치 조정 전에 필드 소유자를 하나로 정합니다. 다른 도구가 값을 덮지 않는지 재실행으로 확인합니다.</p>
</details>

### 13. 삭제 정책

미리보기 환경 삭제 요청이 공용 데이터베이스를 포함했습니다. 어떻게 판단할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>전용 자원과 참조한 공용 자원을 구분합니다. 공용 자원은 참조만 해제하고 독립된 사용자가 남았는지 확인합니다.</p>
</details>

### 14. 만료

24시간짜리 환경 12개 중 두 개만 연장했습니다. 정리 직전 확인은?

<details>
<summary>풀이와 확인 기준</summary>
<p>만료 후보는 10개입니다. 최신 연장 기록과 소유 팀을 다시 읽어 경합을 피합니다.</p>
</details>

## 팀별 격리와 성과

함께 읽기 · [워크로드 권한](../../identity/workload-identity/README.md) · [부하 분배](../../observability/distributed-performance/lessons/08-balancing.md)

### 15. 할당량

CPU 8개 한도 중 6개를 쓰고 있습니다. 500m씩 다섯 개를 승인할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>추가 2.5개로 0.5개 초과입니다. 네 개까지만 가능한 이유와 조정 경로를 보여 줍니다.</p>
</details>

### 16. 공용 비용

공용 비용 120점을 요청 수 3대 1로 배분하면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>90점과 30점입니다. 유휴 자원의 부담 기준이 다른 경우 비용표에서 따로 보입니다.</p>
</details>

### 17. CLI 호환성

예전 CLI는 새 필수 항목을 보내지 않습니다. 구버전을 어떻게 보호하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>기본값이 안전한지 검토하고 기존 계약 테스트를 유지합니다. 의미가 달라지면 버전을 분리합니다.</p>
</details>

### 18. 온보딩

신청에서 승인까지 3일, 배포는 6분입니다. 배포 시간을 반으로 줄이면 효과는?

<details>
<summary>풀이와 확인 기준</summary>
<p>전체 4,326분 중 3분만 줄어듭니다. 승인 대기와 실제 작업 시간을 분리해 개선 대상을 고릅니다.</p>
</details>

### 19. 채택률

활성 팀 30개 중 신청 24개, 두 번째 사용 12개입니다. 반복 사용률은?

<details>
<summary>풀이와 확인 기준</summary>
<p>신청 팀 기준 50%, 전체 기준 40%입니다. 분모와 관찰 기간을 같이 표시합니다.</p>
</details>

### 20. 지원 요청

지원 티켓이 20건에서 24건으로 늘고 배포는 100회에서 200회로 늘었습니다. 악화됐나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>배포 100회당 요청은 20건에서 12건으로 줄었습니다. 처리 시간과 심각도도 함께 확인합니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
