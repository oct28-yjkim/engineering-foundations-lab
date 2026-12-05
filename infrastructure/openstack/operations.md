# OpenStack 운영·관측·진단·복구

[← 이 코스의 학습 순서·다음 단계](learning-path.md)

[시작](README.md) · [환경](environment.md) · [실습](labs/README.md) · [공통 규격](../../foundations/lab-contract.md)

<a id="basic-lab"></a>
## 기본 LAB 카드

| 순서 | 할 일 | 증거·정답 |
| --- | --- | --- |
| 정상 기능 | 전용 project에서 network/router/SG/VM/FIP/volume 구성 | 정확 UUID·SSH·HTTP marker·실제 mount의 checksum |
| 원리 | 인증→생성/배치→port/이미지/volume→게스트 초기화 경로 | 서비스 책임·비동기 상태·control/data plane 구분 |
| 관측 | CLI, 제한된 collector, guest service/log, 필요한 host log | 정상 상태·시간·오류 종류·측정 창·권한 |
| 제약 | 단일 노드·quota·backend·권한·external route | 제품 보장과 LAB 단순화의 구분 |
| 사건 | HTTP SG 규칙 제거, 전용 프로젝트 instance quota 거부 | 한 변인·경쟁 가설·원인을 가르는 관측 |
| 회복 | 동일 규칙/원 quota 원복, 후속 생성·HTTP·데이터 재검산 | 전후 값·새 UUID·잔존 자원·원복 완료 |

정상 절차는 [첫 LAB](labs/first-cloud.md), 사건은 [진단 카드](labs/incidents.md), 영속성은 [Cinder LAB](labs/storage-recovery.md)을 따릅니다. 제공된 collector는 읽기 전용 관측 도구이며 실제 서버·모니터링 stack·장애 주입기를 배포하지 않습니다.

## 먼저 볼 신호

| 신호 | 수집 예시·권한 | 의미·단위 | 구별할 원인·한계 |
| --- | --- | --- | --- |
| token project scope | `openstack token issue -c project_id -f value`, 일반 사용자 | 인증된 project UUID | alias/env 오염; token 원문을 출력하지 않음 |
| instance 상태 | `server show`, 일반 사용자 | 상태 enum·UUID·생성 시각 | API 접수/배치/부팅; ACTIVE는 앱 readiness 아님 |
| port·SG·FIP | `port show`, `security group rule list`, `floating ip show` | 주소·정책·연결 상태 | 경로·정책·source NAT; 같은 project라도 통신 별도 |
| volume/attachment | `volume show` + guest `lsblk/findmnt` | 상태·GiB·연결 정보·mount | backend/Compute/guest 구분; in-use는 mount 아님 |
| guest 초기화·앱 | cloud-init status, systemd journal, local/remote curl | 초기화 상태·HTTP 내용·시간 | metadata/DNS/package/service/경로 비교 |
| compute heartbeat | `compute service list`, 운영자 policy | up/down·updated time | heartbeat와 신규 배치·기존 VM 응답 구분 |
| 배치 자원 | Placement API/CLI plugin·Nova 로그, 운영자 | inventory·allocation·candidate | quota와 다른 제약; CLI plugin 별도 준비 가능 |
| API/worker | 배포에 맞는 서비스 로그 | request/instance ID·오류·duration | timeout·검증·worker 실패; request ID 전파 범위 확인 |
| DB/MQ | 운영자가 준비한 native metrics/log | 지연·connection·queue depth/rate | 의존성 병목; gauge/counter·reset·시간 창 구분 |
| OVN/OVS | OVN DB/OVS read-only 명령·capture, 운영자 | 논리 객체·chassis·flow·패킷 | agent 기반 namespace 진단과 혼동하지 않음 |

수집 방법·필드·단위는 실제 버전/권한/backend에서 확인합니다. 지표가 없거나 권한 거부면 `unavailable`이며 0이 아닙니다. 수집기의 `read_ok`는 조회 성공만 뜻합니다. 응답 상태가 ERROR여도 읽기는 성공할 수 있습니다.

## 증상별 진단 순서

### VM 생성 거부 또는 ERROR

1. cloud/region/project와 image/flavor/network UUID를 확인합니다.
2. 동기 API 거부인지, 생성된 server가 비동기로 ERROR인지 구분하고 ID를 보존합니다.
3. quota·입력 오류와 scheduler candidate/Placement 조건을 구분합니다.
4. worker에 도달했다면 image fetch·port binding·volume·hypervisor 로그를 UUID/시간으로 연결합니다.
5. 원인 하나를 수정한 뒤 원장으로 부분 생성 객체를 확인하고 제한된 재요청을 합니다. 전체 환경 삭제·DB 직접 수정으로 시작하지 않습니다.

### ACTIVE인데 SSH/HTTP 실패

1. image 사용자·키·console·cloud-init 완료를 확인합니다.
2. guest listen address/port·local curl로 서비스 자체를 검사합니다.
3. port의 SG, 실제 source CIDR, FIP association, route/NAT를 확인합니다.
4. backend에 맞는 packet path와 MTU를 조사합니다. ping 실패 하나로 TCP 전체를 판단하지 않습니다.
5. 원래 HTTP marker·SSH·데이터를 재검증합니다.

### volume attach/detach가 멈춤

1. 실제 Cinder status·attachments·Nova 연결과 guest mount/사용 프로세스를 대조합니다.
2. guest의 flush/unmount와 compute/backend 연결 해제를 구별합니다.
3. backend capacity·서비스 상태·연결 오류를 좁혀 봅니다.
4. `reset-state`, force detach, DB row 수정은 기본 LAB 복구가 아닙니다. 실제 I/O·연결이 남아 있으면 데이터 손상이나 이중 연결을 만들 수 있습니다.
5. 복구 후 mount된 실제 source·checksum을 확인하고 미해결 attachment를 원장에 남깁니다.

## 완료와 기록

[장애 보고서](../../foundations/templates/incident-report.md)에 정상→실패→조치→회복의 같은 workload 결과를 나란히 기록합니다. [증거 양식](labs/evidence-template.json)은 빈 틀이며 실제 증거가 아닙니다. 조사/설계·LOCAL-CHECK·실제 cloud·다중 노드·소스 테스트의 상태를 분리합니다.

기본 운영 실습은 정상 기능 묶음·원리·직접 관측·제약·서로 다른 두 사건의 진단/회복이 모두 있어야 완료입니다. 데이터 수명·권한·잔존 객체가 맞지 않으면 service 재시작이나 health green만으로 통과하지 않습니다. [검증 기록](labs/validation.md)은 교재 작성 시 확인한 범위를 별도로 남깁니다.
