# GitOps와 지속적 배포 24단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 21문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [같은 v2 태그를 달았는데 왜 운영 배포가 멈췄을까요?](lessons/01-promotion.md)
2. [두 클러스터에 동기화했는데 한 곳만 바뀌는 이유는?](lessons/02-fleet.md)
3. [신규 버전 오류가 0건이어도 왜 배포를 보류할까요?](lessons/03-gate.md)

## 빌드와 승격

함께 읽기 · [기존 ECS 배포](../../managed-cloud/aws/lessons/18-codepipeline.md) · [Actions 캐시](https://docs.github.com/en/actions/concepts/workflows-and-actions/dependency-caching) · [이미지 참조](https://kubernetes.io/docs/concepts/containers/images/)

### 04. GitHub Actions

PR 생성과 같은 브랜치의 푸시가 동일한 검사를 두 번 시작합니다. 무엇을 합칠까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>이벤트별 목적을 구분합니다. 검증은 PR에서, 승인 산출물 기록은 병합 후에 두고 중복 실행 수를 측정합니다.</p>
</details>

### 05. Runner 대기열

러너 세 대에 6분짜리 작업 8개가 한꺼번에 들어옵니다. 마지막 작업의 대기 시간은?

<details>
<summary>풀이와 확인 기준</summary>
<p>동일한 작업이라면 0분, 6분, 12분에 세 묶음으로 시작합니다. 마지막 작업은 12분 대기합니다.</p>
</details>

### 06. Matrix

OS 세 종류와 Go 두 버전을 모두 검사합니다. 한 조합이 지원되지 않으면 몇 개가 남나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>3 × 2에서 한 조합을 제외하면 5개입니다. 제외 사유와 재검토 조건을 함께 적습니다.</p>
</details>

### 07. 의존성 캐시

잠금 파일이 바뀌었는데 캐시 키가 브랜치뿐입니다. 같은 결과를 기대할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>운영체제, 도구 버전, 잠금 파일 식별자로 구분합니다. 복원한 캐시에서도 의존성 검증을 유지합니다.</p>
</details>

### 08. BuildKit

README 한 줄 수정마다 의존성 설치가 다시 돕니다. 단계 순서를 어떻게 시험할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>의존성 선언을 먼저 복사해 설치하고 앱 파일은 뒤에 복사합니다. 문서 변경 전후 설치 단계 실행 여부를 비교합니다.</p>
</details>

### 09. ECR 보관

배포 이력은 10개인데 보존된 이미지는 최근 3개입니다. 열 번 전으로 돌아갈 수 있을까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>해당 식별값의 이미지가 남았는지 확인합니다. 복귀 후보와 보존 정책의 기간을 맞춥니다.</p>
</details>

### 10. SBOM·서명

서명 검증은 통과했지만 구성품 목록이 이전 버전에 속합니다. 무엇을 비교할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>이미지와 SBOM의 대상 다이제스트, 서명 주체, 빌드 출처를 모두 연결합니다. Cosign 검증과 SLSA 출처 기록의 목적을 구분합니다.</p>
</details>

## 선언과 실제 상태

함께 읽기 · [Argo CD 자동 동기화](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) · [동기화 순서](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/) · [변경 승인](../../provisioning/terraform/lessons/06-delivery-recovery.md)

### 11. Helm 값

기본 복제본 2, 운영 설정 4, 렌더링 결과 2입니다. 우선 어디서 확인하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>실제로 사용한 값 파일과 차트 버전, 최종 렌더링 결과를 보존합니다. 입력이 기대한 경로에 있는지 봅니다.</p>
</details>

### 12. Kustomize

운영 오버레이의 이미지 변경이 개발에도 보입니다. 첫 비교 대상은?

<details>
<summary>풀이와 확인 기준</summary>
<p>공통 설정과 환경별 패치 차이를 나눠 봅니다. 두 환경의 렌더링 결과를 같은 커밋 기준으로 비교합니다.</p>
</details>

### 13. Sync와 Health

선언이 일치하고 앱이 준비됐지만 결제 합계가 다릅니다. 배포를 계속할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>업무 검증을 별도로 둡니다. 합계가 다른 주문 ID와 처리 버전을 대조할 때까지 확대를 멈춥니다.</p>
</details>

### 14. Self-heal

장애 중 수동으로 늘린 복제본 수가 원래대로 돌아갑니다. 왜 그럴까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>저장소 목표와 자동 복구 설정, 추가 조정 주체를 확인합니다. 임시 변경에도 승인과 종료 시점을 둡니다.</p>
</details>

### 15. Prune

Git에서 계정 리소스가 사라졌습니다. 자동 삭제가 안전한지 무엇으로 판단하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>삭제 예정 목록과 소비자, 소유권, 재생성 가능성을 검토합니다. 파일 이동과 실제 폐기를 구분합니다.</p>
</details>

### 16. Sync Wave

설정이 먼저 준비돼야 앱이 시작됩니다. 어떤 순서와 증거가 필요한가요?

<details>
<summary>풀이와 확인 기준</summary>
<p>설정과 앱에 순서를 정한 뒤 선행 리소스 준비를 검증합니다. 순서 번호만으로 외부 의존 서비스의 완료를 판단하지 않습니다.</p>
</details>

### 17. ApplicationSet

생성 대상 두 개가 같은 이름으로 렌더링됩니다. 배포 전에 만들 검사는?

<details>
<summary>풀이와 확인 기준</summary>
<p>클러스터·환경 조합으로 생성된 이름의 유일성, 목적지와 프로젝트의 허용 범위를 확인합니다.</p>
</details>

## 출시 판단과 복구

함께 읽기 · [카나리 분석](https://argo-rollouts.readthedocs.io/en/stable/features/analysis/) · [스키마 변경](../../managed-cloud/gcp-reliability/lessons/13-schema.md) · [배포 재개](../../managed-cloud/gcp-reliability/lessons/21-incident.md)

### 18. 카나리 비교군

기존 버전은 1,000건 중 20건, 후보는 100건 중 3건 실패했습니다. 오류 건수만 볼까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>기존 2%, 후보 3%입니다. 차이는 1%p이며 표본 크기와 같은 요청 유형인지 확인합니다.</p>
</details>

### 19. Blue-Green

현재 6개, 신규 6개가 필요하고 클러스터 여유는 4자리입니다. 동시에 유지할 수 있나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>두 자리가 부족합니다. 증설하거나 작은 단위로 전환하고 원복할 여유를 확인합니다.</p>
</details>

### 20. 복구 대상

코드는 v1으로 돌아왔지만 저장소 선언은 v2입니다. 다음 동기화 위험은?

<details>
<summary>풀이와 확인 기준</summary>
<p>다시 v2를 적용할 수 있습니다. 안정 버전의 선언을 복구하고 실제 처리 버전을 대조합니다.</p>
</details>

### 21. 점진적 DB 변경

v1은 기존 열을 읽고 v2는 새 열을 씁니다. 기존 열을 언제 없앨까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>호환 쓰기와 기존 데이터 채우기를 확인한 뒤 구버전 읽기와 복귀 경로가 사라진 시점에 제거합니다.</p>
</details>

### 22. 다중 클러스터

다섯 곳 중 첫 두 곳에서 한 곳만 실패했습니다. 나머지 세 곳을 진행할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>사전에 정한 허용 실패가 0이면 멈춥니다. 공통 산출물 문제와 클러스터 설정 차이를 구분합니다.</p>
</details>

### 23. 배포 동시성

v3 검증이 먼저 끝나고 늦게 끝난 v2가 승인을 요청합니다. 어떤 보호가 필요한가요?

<details>
<summary>풀이와 확인 기준</summary>
<p>환경별 목표 세대와 승인한 개정을 대조합니다. 더 오래된 결과가 새로운 목표를 덮지 않도록 합니다.</p>
</details>

### 24. 복귀 훈련

롤백 명령은 1분, 실제 정상 주문은 6분 뒤입니다. 보고할 시간은?

<details>
<summary>풀이와 확인 기준</summary>
<p>두 시각과 장애 시작을 각각 남깁니다. 사용자 복구는 업무 검증을 통과한 시각으로 계산합니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
