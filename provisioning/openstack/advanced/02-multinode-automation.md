# 심화 02. 여러 노드와 재실행 가능한 자동화

노드를 추가한 뒤 기존 작업은 어디에서 실행될까요? 작업을 옮기는 절차와 서버 장애 시 대처 방법을 구분하고 자동화를 다시 실행해도 같은 상태가 유지되는지 살펴봅니다.

[← 심화 01 Kolla 배포·관측](01-kolla-deployment-observability.md) · [학습 순서](../learning-path.md) · [다음: 심화 03 소스·캡스톤 →](03-source-capstone.md)

> 심화 트랙입니다. [기본 트랙 00–07](../learning-path.md)(컴포넌트별 딥다이브)을 마친 뒤 진행합니다.

[과정](../curriculum.md) · [다중 노드 LAB](../labs/multinode.md) · [자동화 LAB](../labs/automation.md)

<a id="os11"></a>
## OS11 — 확장·이동·가용성은 같은 기능이 아니다

### 핵심 원리

Compute를 늘리면 배치 가능한 자원을 확장할 수 있지만 Controller·DB·MQ·네트워크 제어·storage의 단일 실패 지점이 자동 제거되지는 않습니다. HA 설계는 각 계층의 quorum·failover·fencing·데이터 수명을 포함합니다. availability zone 이름과 실제 장애 도메인도 자동으로 일치하지 않습니다.

계획된 cold/live migration은 정상 source와 destination 간 이동이며 evacuation은 장애 host와 복구 조건을 다룹니다. shared/local/volume-backed disk, CPU 호환, network backend, destination 용량, block migration 지원 조건이 다르면 가능한 절차가 달라집니다. 게스트가 계속 실행됐다는 사실만으로 데이터 손실이나 짧은 서비스 중단이 없었다고 단정하지 않습니다.

### 단계별 실험

1. [다중 노드 LAB](../labs/multinode.md)의 1 Controller·2 Compute에서 두 VM의 실제 host를 확인합니다.
2. 한 Compute의 scheduling을 disable하고 신규 VM 배치와 기존 VM 응답을 비교합니다. enable 원복 후 상태를 검산합니다. 이 실험은 power failure를 대신하지 않습니다.
3. 조건을 갖춘 환경에서 VM 한 대의 계획된 이동을 수행합니다. 반복 HTTP 요청의 시간·실패 수와 전후 host·disk checksum을 기록합니다.
4. Controller HA는 별도 failure matrix로 작성합니다. 추가 환경이 있으면 하나의 장애만 선택하고, 없으면 DESIGN으로 남깁니다.

산출물은 topology, 실제 host 배치, 이동 전제, 사용자 영향, 원복/잔존 자원입니다. 구술: “DB/MQ quorum은 살아 있는데 외부 API가 실패할 수 있는 계층은 무엇인가?”

<a id="os12"></a>
## OS12 — idempotency와 상태 원장

### 핵심 원리

CLI 명령을 파일에 붙였다고 재실행 안전성이 생기지는 않습니다. API create 후 응답이 끊기면 객체가 생겼는지 불확실할 수 있고, 같은 이름으로 다시 create하면 중복될 수 있습니다. desired configuration, 자동화의 state, 실제 remote object를 구분합니다. 실제 UUID·project·소유 표식·후속 조회가 필요합니다.

SDK는 프로그래밍 가능한 API 접근을 제공하지만 재시도·부분 성공·업무 정답 정책을 자동 설계하지 않습니다. Terraform은 구성 주소와 remote object의 binding 및 계획을 관리하지만 여러 OpenStack API를 하나의 원자적 transaction으로 만들지 않습니다. state의 복원도 게스트 파일·DB 데이터를 과거로 복원하지 않습니다.

### 실험 계약

[자동화 LAB](../labs/automation.md)에서 먼저 제한된 조회를 작성한 뒤 별도 자원으로 생성 코드를 만듭니다. 기존 CLI 자원의 이름만 보고 자동 인수하지 않습니다. initial apply→same-input plan→one-change plan→partial failure/recovery를 각각 비교합니다.

필수 반례는 “API timeout 뒤 재생성”, “같은 이름 다른 UUID”, “state에 있으나 실제 삭제됨” 중 하나입니다. 실제 파괴적 drift는 폐기 자원에만 적용하고 정확히 한 객체를 선택합니다. mock으로 검증한 분기와 실제 OpenStack 실패를 구분해 제출합니다.

산출물은 주소/UUID 원장, 오류 처리, 예상 action과 실제 결과, 원복, secret 없는 실행 안내입니다. [Terraform 과정](../../terraform/curriculum.md)의 state·partial apply 모듈과 연결하고 Terragrunt는 여러 root 관리가 필요할 때 선택합니다.

---

[← 심화 01 Kolla 배포·관측](01-kolla-deployment-observability.md) · [학습 순서](../learning-path.md) · [다음: 심화 03 소스·캡스톤 →](03-source-capstone.md)
