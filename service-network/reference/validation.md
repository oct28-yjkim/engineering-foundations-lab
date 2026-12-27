# 문서 점검과 실행 검증 기록

## 2026-12-27 · 네트워크 실습 재검증

GitHub Actions의 표준 Ubuntu에서 전용 kind 클러스터를 사용했습니다. 아래 결과는 표시한 강의 구간에 한정됩니다. Cilium과 Ambient는 WSL 커널의 네트워크 기능 제약 때문에 Ubuntu에서 확인했습니다.

| 실습 | 확인 범위와 관측 결과 | 근거 |
| --- | --- | --- |
| [C-02](../cilium-gateway/lessons/02-routing-tls.md) | C-01의 백엔드와 Gateway를 준비하고 C-02의 1~3번 블록을 실행했습니다. 요청 200건 중 v1은 179건, v2는 21건이었고 헤더와 경로 변경도 확인했습니다. | [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039176) |
| [I-03](../istio/lessons/03-security-mtls-authz.md) | I-03의 실습용 파드와 서비스 계정을 준비하고 1~9번 블록을 실행했습니다. DENY 우선순위와 principal 오타로 인한 403, 원복 후 200을 확인했습니다. | [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885815) |
| [I-04](../istio/lessons/04-ambient-ztunnel-waypoint.md) | I-04의 1~3번 블록에서 두 파드가 UID 변경 없이 HBONE으로 전환됐습니다. HTTP 200과 ztunnel의 송수신 신원을 한 요청에서 확인했습니다. | [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043369228/job/160917101707) |

## LAB 표준 러너 전환 (2026-12-06)

| 코스 | 실행 방식 | 결과 |
| --- | --- | --- |
| Envoy | `python3 scripts/lab_run.py service-network/envoy` (E-01~E-05 bash 블록 전부, `--fill`로 예상 출력 채움) | 클라우드 컨테이너와 GitHub Actions ubuntu-latest(Ubuntu 26.04) 모두 통과 |
| Cilium Gateway | `--mode smoke`: `lab_up`(kind v0.31.0 + Cilium 1.20.5 + Gateway API CRD) → `lab_check`(echo-v1 Gateway·HTTPRoute로 응답 확인) → `lab_down` | GitHub Actions 통과. 강의 블록 전체는 미실행 |
| Istio | `--mode smoke`: `lab_up`(kind + Istio 1.32.1 sidecar) → `lab_check`(helloworld v1에 istio-proxy 주입·응답 확인) → `lab_down` | GitHub Actions 통과. 강의 블록 전체는 미실행 |

러너로 처음 드러난 실행 환경 차이:

- curl 8.5(Ubuntu 24.04)와 8.18(Ubuntu 26.04)은 TLS 실패 문구가 다릅니다. E-05의 예상 출력은 두 버전에 공통인 앞부분(`curl: (60) SSL certificate`)만 비교하고, 본문에 두 문구를 함께 적었습니다.
- Envoy는 worker 스레드마다 round robin 순서를 따로 가지므로 CPU가 많은 러너에서는 v1·v2 비율이 5:5에서 어긋납니다. E-04의 circuit breaker도 동시 도착 타이밍에 따라 200이 1~2개, overflow 카운터 분배가 달라져 건수는 비교하지 않습니다.
- 클라우드 컨테이너는 cgroup v1이라 kind가 뜨지 않지만, GitHub 러너에서는 kind·Cilium·Istio가 모두 정상 기동했습니다.

## 딥다이브 강의 실측 (2026-12-06)

| 항목 | 값 |
| --- | --- |
| 실행 환경 | Ubuntu 24.04.5, 커널 6.18, Docker Engine 29.9.3, curl 8.5.0, Python 3.13, OpenSSL 3 |
| Envoy | `envoyproxy/envoy:v1.40.2` (digest `sha256:8de97e654644827d62afdbf7e1d3dc9fee01a8690d410dd1c63a30dc6b6cecbb`), Docker Hub에서 받음, 429 없음 |
| 방법 | 강의 6편(basics 00, E-01~E-05)의 ```` ```bash ```` 블록을 순서대로 뽑아 빈 `~/netlab`에서 한 번에 실행하고, 출력과 강의의 예상 출력을 대조. 두 번 반복 |
| 결과 | 모든 블록 실행 성공. 요청 ID·시간·가중치 건수처럼 매번 바뀌는 값 말고는 출력이 일치. circuit breaker의 overflow 건수(5 → 3)처럼 타이밍에 따라 바뀌는 값은 강의에 표시 |
| 실행 중 고친 것 | 첫 실행에서 access log가 늦게 보여(기본 flush 10초) `env.sh`의 `envoy_up`에 `--file-flush-interval-msec 200` 추가. 직접 응답 본문의 줄바꿈 수정. HTTPS 서버 기동 대기 `sleep 1` 추가 |
| Istio | `istioctl` 1.32.1을 소스로 빌드해 강의 YAML 22개 `analyze --use-kube=false -A` 통과. IST0133·IST0101 경고는 실제 출력으로 강의에 반영 |
| 클러스터 | kind v0.31.0 + `kindest/node:v1.35.0`: 이 실행 환경이 cgroup v1이라 kubelet 기동 실패. Cilium 이미지(quay.io)는 프록시가 차단 |

### 분류 정리

- `lessons/`·`foundations.md` → [`basics/`](../basics/README.md) (00~04로 재정렬), 루트의 운영·평가·프로젝트 문서 → [`project/`](../project/README.md), 규약·출처·검증 → [`reference/`](README.md). Istio·Cilium에 실행 파일 폴더(env.sh·kind 설정) 추가. 이후 `lab/`+`labs.md`를 `labs/`(README=심화 과제)로 통합.
- `istio/extensions/` → [`extensions/`](../extensions/README.md): X00·X01·X05는 Envoy만으로 실행하고 X02~X04는 Istio에 적용하는, 두 제품에 걸친 과정이라 한 제품 아래 두지 않음.
- 리포 전체에서 Istio·Envoy·Gateway API·CNI가 나오는 문서를 검색했고, Kubeflow·llm-d·Supabase·OpenStack Neutron·eBPF는 그 코스 주제의 부품으로만 쓰므로 제자리에 두고 [코스 README의 경계 표](../README.md#다른-코스와의-경계)로 연결.
- 이동 후 저장소 전체 상대 링크 검사에서 깨진 링크 0개.

## 제공 상태

| 항목 | 상태 |
| --- | --- |
| 28주·336시간 계획 | 공통 2 + Envoy 6 + Cilium 8 + Istio 10 + 프로젝트 2 |
| 개념·학습 순서·책 연결·LAB 과제 | 작성 |
| 버전·호환성·관측·진단·평가 | 문서화 |
| 공식 출처 | 열람한 공식 문서·출판사·저자 저장소 링크 제공 |
| 전체 환경 Compose·manifest·dashboard | 미제공; 공식 예제 수정/직접 구현 과제 |
| HCM·Lua 확장 예시 | 독립 Envoy 설정·Lua·Python fixture, scoped Istio YAML 및 설치 values 조각 제공 |
| Envoy 실제 실행·TLS·파일 xDS | basics 00·E-01~E-05 LAB 실측 (아래 기록). gRPC 관리 서버·부하 시험은 미수행 |
| Cilium 설치·Gateway·TLS·정책 | C-01~C-03 강의 작성(공식 문서 기준). GitHub 러너 smoke로 설치와 C-01 정상 경로 확인, 나머지 강의 블록은 미실행 |
| Istio sidecar·보안·ambient·업그레이드 | I-01~I-04 강의 YAML 22개 `istioctl analyze` 1.32.1 통과. GitHub 러너 smoke로 sidecar 설치와 I-01 정상 경로 확인, 나머지 강의 블록은 미실행 |
| Cilium+Istio 결합·성능·HA | 미수행 |

## 문서 검증 방법

작성 파일의 상대 링크를 저장소 파일 목록과 대조하고, 주차·시간 합계, 모듈/LAB 연결, 필수 제출물, Markdown 구조를 확인합니다. 공식 문서의 latest를 검증된 설치 조합으로 표시하지 않는지, 책 주제와 현재 보완 내용을 구분하는지도 검토합니다.

본인의 실행이 끝나면 날짜·버전·환경·명령·입력·예상·실제·로그 위치·원복 결과를 별도 기록으로 추가합니다. 문서 점검 성공을 제품 실행 결과로 바꾸지 않습니다.

## 이번 작성본의 정적 점검 결과

- 새 문서 21개와 기존 안내 문서 4개, 총 25개 파일을 점검했습니다.
- 수정본의 상대 파일 링크 371개를 기존 저장소 트리와 새 파일 목록에 대조했고 누락 대상은 없었습니다. 외부 링크 전체의 자동 상태 검사는 수행하지 않았습니다.
- 새 문서의 표 열 수와 코드 블록 닫힘을 점검했습니다.
- 전체 학습 지도는 32개 코스, 운영 제품 목록은 24개이며 추가된 세 코스를 연결했습니다.
- 2 + 6 + 8 + 10 + 2 = 28주, 주 12시간으로 336시간을 확인했습니다.
- 제품 설치·네트워크 요청·장애·부하 실험은 실행하지 않았습니다.

## 신원·요청·응답 설명 보강

2026-12-06에 개념 강의 3편과 14단계 읽기 목록, 페이지별 이전·다음 링크를 추가했습니다. 강의는 기존 공통 기초·Envoy·Cilium·Istio 모듈 안에 포함되며 총 기간은 바뀌지 않습니다. 정책과 HTTPRoute 예시는 설명용으로 추가했으며 실제 클러스터에 적용하지 않았습니다. 상대 경로·강의 연결·Markdown 구조를 정적으로 점검합니다.

보강본 17개 파일의 상대 링크 134개에 대해 대상 누락이 없음을 확인했고, 14단계 이전·다음 연결과 표·코드 블록을 점검했습니다. YAML 예시는 문서로 검토했으며 Kubernetes schema 검증과 제품 실행 검증은 수행하지 않았습니다.

## HCM·Lua·xDS 확장 보강

2026-12-06에 X00–X06 설명 7편과 예제 안내, 독립 Envoy HCM 설정·Lua handler·Python echo, sidecar/waypoint Lua, 외부 인증 provider·CUSTOM 정책 예시를 추가했습니다. Wasm·외부 서버·직접 xDS 서버는 구현 방법과 코드 조각/선택 과제이며 완성된 서버·artifact는 제공하지 않습니다.

문서와 코드의 실제 점검 결과는 아래에 기록합니다. Docker Linux 엔진이 실행 중이 아니고 로컬 Envoy/Lua 바이너리가 없어 Envoy 설정 validation·Lua 실행·프록시 요청 검증은 수행하지 못했습니다. Kubernetes API schema, Istio 설치/적용, Wasm·외부 서버·xDS 실행도 수행하지 않았습니다.

- 보강본 25개 파일 중 Markdown 18개의 상대 링크 155개를 저장소 트리와 대조했고 누락이 없었습니다. 표 열 수와 코드 블록 닫힘도 통과했습니다.
- Python fixture를 loopback의 임시 포트에서 실행해 정상 GET, 지정 header 반영, /blocked 직접 호출 200, 없는 경로 404의 HTTP 확인 4건을 통과했습니다. Content-Length와 불필요한 Authorization 값 비노출도 확인했습니다.
- YAML은 공식 API와 대조해 수동 검토했으며 자동 YAML parser·Kubernetes schema 검사 결과는 없습니다. Lua/Go 조각의 컴파일·실행 결과도 없습니다.
- 전체 28주·336시간과 기본 14단계 읽기 순서는 유지하고 확장 선택 경로를 연결했습니다.
