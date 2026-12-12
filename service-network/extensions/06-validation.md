# X06 — 확장 설정의 검증·진단·원복

설정 저장에 성공해도 실제 요청이 새 코드를 거치지 않을 수 있습니다. 설정이 전달된 지점부터 응답이 바뀐 지점까지 확인하고 문제가 생겼을 때 되돌릴 범위를 정합니다.

[이전: 직접 xDS 서버](05-custom-xds-server.md) · [다음: 운영 진단](../project/operations.md) · [확장 목차](README.md)

## 한 번의 성공으로 합치지 않는 여섯 단계

| 단계 | 확인할 증거 | 성공해도 남는 질문 |
| --- | --- | --- |
| 선언 저장 | API dry-run/apply와 schema | selector/targetRefs가 실제 대상을 잡았나? |
| control plane 구성 | analyze, istiod의 생성 결과·진단 | 원하는 HCM에 patch가 반영됐나? |
| xDS 수락 | type/version/nonce·ACK/NACK·동기화 상태 | warming/활성화·의존 리소스는 준비됐나? |
| 활성 설정 | proxy-config 또는 좁게 조회한 admin 정보 | 이 client의 요청이 이 proxy를 통과하나? |
| handler 실행 | Lua/Wasm 오류 통계, 외부 서버 호출 | header/body와 상태가 의도대로 바뀌었나? |
| 업무 결과 | 앱 수신 값·client 결과·지연·허용 행렬 | 원복 뒤에도 정상/거부 결과가 유지되나? |

API에 저장됐다는 사실과 HTTP 요청이 성공했다는 사실을 각각 기록합니다. ACK는 앱의 업무 성공을 확인하는 응답이 아닙니다.

## 자주 만나는 사건

| 관찰 | 후보 원인 | 다음 확인 |
| --- | --- | --- |
| EnvoyFilter 존재, 표식 없음 | selector/port/context 불일치, 다른 경로 | 대상 파드와 active HCM·filter 순서 |
| Lua가 active인데 요청만 실패 | runtime 오류, body/buffer 조건 | 해당 요청의 오류 통계·response details·앱 도착 |
| xDS NACK | typed_config/extension/리소스 검증 오류 | 거부한 type·version·nonce·실제 오류 이유 |
| xDS ACK 후 503 | endpoint·연결·TLS 실패 | cluster/endpoint와 upstream 연결 |
| waypoint 표식 없음 | waypoint 미경유, target 오류, 미지원 API | 실제 경유·targetRefs·CRD/control plane/proxy 버전 |
| Wasm 미실행 | artifact fetch/검증/ABI/초기화 실패 | digest·runtime·plugin 로드 상태 |
| CUSTOM 503 | provider 연결·timeout·프로토콜 오류 | ext-authz 서비스와 failOpen/statusOnError |
| backend가 예상보다 많이 호출됨 | retry 또는 잘못된 차단 위치 | request ID별 client/app 횟수와 filter 위치 |

여러 설정을 한꺼번에 제거해 요청이 성공하게 만들지 않습니다. 원인이 된 한 설정 또는 이 과제의 리소스만 복원하고, 기존에 거부해야 하던 호출도 계속 거부되는지 확인합니다.

## 제출할 최소 기록

- 일시, Istio control plane/proxy/istioctl·Envoy 버전, CRD/API, 모드와 target.
- 읽은 공식 문서 버전, Wasm/서버 소스와 artifact digest.
- 변경 전후 HCM의 관련 filter 순서·route·cluster. Secret/private key 원문 제외.
- 정상·거부·오류·원복 각각의 입력/예상/실제 status, 두 방향 표식, 앱 도착 여부.
- xDS 문제라면 type/version/nonce와 ACK/NACK, 활성 여부, 실제 요청을 분리.
- 수행하지 않은 단계와 추가로 필요한 환경.

## 이 저장소 작성 시의 검증 범위

문서 링크·Markdown 구조·설정/코드의 정적 검토와 로컬 Python fixture 확인을 수행합니다. Envoy binary validation, 실제 Lua 실행, istiod schema/생성 결과, sidecar·waypoint 요청, 외부 서버·Wasm·xDS 실행 결과는 별도입니다. 정확한 수행 결과는 [저장소 검증 기록](../reference/validation.md)에 남깁니다. 예제의 예상값 표를 실행 로그로 간주하지 않습니다.
