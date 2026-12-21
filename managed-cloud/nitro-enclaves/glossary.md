# Nitro Enclaves 용어 사전

[학습 순서](README.md) · [KMS 실습](lessons/05-key.md) · [EKS 실습](lessons/07-eks-node.md)

먼저 네 가지를 연결해 보세요. **부모 EC2**가 암호문을 전달하면 **엔클레이브**가 **실행 증명**을 붙여 **KMS**에 데이터 키 복호화를 요청합니다. 승인된 앱은 안에서 주문을 읽고 기한만 계산해 필요한 항목을 돌려줍니다.

## 처음 등장하는 순서

| 용어 | 영문 | 쉬운 말과 예시 | 강의 |
| --- | --- | --- | --- |
| 평문 | Plaintext | 복호화 없이 읽을 수 있는 데이터. 메모를 그대로 읽을 수 있음 | [01강](lessons/01-boundary.md) |
| 암호문 | Ciphertext | 키로 복호화해야 읽을 수 있는 데이터. 잠긴 주문 | [01강](lessons/01-boundary.md) |
| 부모 인스턴스 | Parent instance | 자원을 나눠 주는 EC2 가상 서버. 중계 서버 | [01강](lessons/01-boundary.md) |
| 엔클레이브 | Nitro Enclave | 부모 관리자와 커널이 메모리에 직접 접근할 수 없는 별도 가상 머신. 주문 판정 전용 공간 | [01강](lessons/01-boundary.md) |
| 기밀 컴퓨팅 | Confidential computing | 데이터를 사용하는 동안에도 접근을 제한하는 기술. 계산 중인 주문을 보호 | [01강](lessons/01-boundary.md) |
| 가상 CPU | vCPU | 가상 머신에 배정하는 프로세서 단위. 작업 하나당 2개 | [02강](lessons/02-resources.md) |
| 할당 서비스 | Allocator | 엔클레이브가 쓸 자원을 부모에서 미리 예약하는 서비스. CPU 4개와 3,072MiB 확보 | [02강](lessons/02-resources.md) |
| 하이퍼바이저 | Hypervisor | 가상 머신의 실행과 격리를 관리하는 계층. 서로의 메모리 접근을 막음 | [02강](lessons/02-resources.md) |
| 메비바이트 | MiB | 메모리 용량 단위로 1MiB는 1,048,576바이트. 1,024MiB는 1GiB | [02강](lessons/02-resources.md) |
| 이미지 | Image | 새 실행 환경을 만드는 데 사용하는 파일 모음. 서점 앱과 실행 환경의 묶음 | [03강](lessons/03-image.md) |
| 엔클레이브 이미지 파일 | Enclave Image File (EIF) | Linux 커널과 앱을 담은 엔클레이브 시작 파일. bookshop.eif | [03강](lessons/03-image.md) |
| Nitro CLI | Nitro Enclaves CLI | 이미지 생성과 실행 상태 관리를 위한 명령줄 도구. 부모의 관리 도구 | [03강](lessons/03-image.md) |
| 가상 머신 소켓 | vsock | 로컬 가상 머신 사이의 통신 수단. 부모에서 판정 앱으로 연결 | [04강](lessons/04-vsock.md) |
| 컨텍스트 ID | CID | 통신 상대를 나타내는 번호. 부모는 3, 예시 엔클레이브는 16 | [04강](lessons/04-vsock.md) |
| 포트 | Port | 한 상대 안에서 통신할 서비스를 고르는 번호. 판정 앱은 5000에서 대기 | [04강](lessons/04-vsock.md) |
| 스트림 | Byte stream | 순서대로 이어지는 바이트의 흐름. 두 조각으로 온 주문 | [04강](lessons/04-vsock.md) |
| 키 관리 서비스 | AWS Key Management Service (KMS) | 키의 사용 권한을 확인하고 암호화 연산을 수행하는 서비스. 데이터 키 보호 | [05강](lessons/05-key.md) |
| 데이터 키 | Data key | 데이터 자체를 암호화하고 복호화하는 키. 주문에 직접 쓰는 키 | [05강](lessons/05-key.md) |
| 봉투 암호화 | Envelope encryption | 데이터 키로 본문을 암호화하고 다른 키로 데이터 키를 보호하는 방식. 주문과 키를 따로 보호 | [05강](lessons/05-key.md) |
| 수신자 | Recipient | 요청에 실행 증명 문서와 키 암호화 방식을 전달하는 항목. 결과를 열 엔클레이브 | [05강](lessons/05-key.md) |
| 실행 증명 | Attestation | 외부 검증자가 환경의 측정값과 출처를 확인하는 절차. 실행 환경이 보내는 서명된 증거 | [06강](lessons/06-attestation.md) |
| 측정 레지스터 | Platform Configuration Register (PCR) | 코드나 실행 환경을 측정한 값이 들어가는 항목. PCR0로 이미지 확인 | [06강](lessons/06-attestation.md) |
| IAM 역할 | IAM role | AWS에서 요청에 권한을 부여하는 신원. shop 역할 | [06강](lessons/06-attestation.md) |
| 키 정책 | Key policy | KMS 키를 어떤 조건에서 쓸지 지정하는 정책. 승인 이미지 조건 | [06강](lessons/06-attestation.md) |
| Amazon EKS | Elastic Kubernetes Service | AWS가 쿠버네티스 제어 영역을 관리하는 서비스. 서점의 쿠버네티스 클러스터 | [07강](lessons/07-eks-node.md) |
| 워커 노드 | Worker node | 파드가 실행되는 서버. 부모가 될 EC2 | [07강](lessons/07-eks-node.md) |
| 파드 | `Pod` | 함께 배치되는 컨테이너 묶음. 엔클레이브 관리 앱의 실행 단위 | [07강](lessons/07-eks-node.md) |
| 디바이스 플러그인 | Device plugin | 노드의 특수 장치를 쿠버네티스 자원으로 등록하는 프로그램. 장치 보유 수를 알림 | [07강](lessons/07-eks-node.md) |
| 데몬셋 | DaemonSet | 조건에 맞는 노드마다 파드를 배치하는 컨트롤러. 대상 노드마다 플러그인 실행 | [07강](lessons/07-eks-node.md) |
| 인증 | Authentication | 신원을 검증하는 절차. 요청이 누구에게서 왔나 | [08강](lessons/08-eks-caller.md) |
| 인가 | Authorization | 특정 대상에 어떤 동작을 허용할지 정하는 절차. 상담원이 이 주문을 읽어도 되나 | [08강](lessons/08-eks-caller.md) |
| 담당 주문 | Assignment | 권한 발급자가 해당 사용자에게 허용한 주문. 검증한 B-102 | [08강](lessons/08-eks-caller.md) |
| 샌드박스 | Nitro Sandbox | Nitro가 경계를 제공하는 경량 가상 머신. 파드마다 별도 실행 공간 | [09강](lessons/09-sandboxes.md) |
| 런타임 클래스 | RuntimeClass | 파드 명세에서 런타임 구성을 선택하는 수단. 파드에 적용할 실행 방식 | [09강](lessons/09-sandboxes.md) |
| Cedar 정책 | Cedar policy | 실행 명세와 부모가 수행할 수 있는 작업을 제한하는 규칙. 허용된 컨테이너와 동작 | [09강](lessons/09-sandboxes.md) |
| 판본 | Policy version | 주문 당시 적용한 규정의 버전. P2-v2는 행사 규정 2판 | [10강](lessons/10-order.md) |
| 허용 목록 | Allowlist | 응답에 넣을 수 있는 필드를 정한 목록. 주문 번호·규정 ID·기한 | [10강](lessons/10-order.md) |
| 응답 형식 | Response schema | 값의 이름과 자료형에 대한 약속. 기한은 정수 3 | [10강](lessons/10-order.md) |
| 도구 호출 | Tool use | 앱이 실행할 기능과 입력을 제안하는 과정. 모델이 주문 조회를 요청 | [11강](lessons/11-bedrock.md) |
| 도구 요청 ID | toolUseId | 요청과 그 결과를 짝짓는 값. turn7 | [11강](lessons/11-bedrock.md) |
| 도구 결과 | toolResult | 애플리케이션이 모델에 돌려주는 결과 블록. 반품 규정과 기한 응답 | [11강](lessons/11-bedrock.md) |
| 점진 배포 | Gradual rollout | 대상 일부에서 먼저 확인한 뒤 범위를 확대하는 배포. 새 노드부터 B로 전환 | [12강](lessons/12-release.md) |
| 철회 | Revocation | 이전 주체나 버전의 새 접근을 막는 조치. A 허용을 제거 | [12강](lessons/12-release.md) |
| 감사 기록 | CloudTrail event | 어떤 주체가 언제 어떤 API를 호출했는지 남는 기록. KMS 호출 이력 | [12강](lessons/12-release.md) |

## 공식 문서를 읽다가 만나는 표현

| 용어 | 영문 | 쉬운 말과 예시 | 강의 |
| --- | --- | --- | --- |
| 신뢰 실행 환경 | Trusted Execution Environment (TEE) | 외부에서 내부 데이터에 접근하는 것을 제한하는 실행 공간 | [01강](lessons/01-boundary.md) |
| 프록시 | Proxy | 외부 통신을 중계하는 프로그램. 부모가 KMS 연결을 전달합니다. | [05강](lessons/05-key.md) |
| TLS | Transport Layer Security | 두 통신 상대 사이의 전송 내용을 보호하는 프로토콜 | [05강](lessons/05-key.md) |
| 공개 키와 개인 키 | Public key and private key | 이 사례에서는 KMS가 공개 키로 응답을 잠그고 내부 앱이 개인 키로 엽니다. | [05강](lessons/05-key.md) |
| 해시 | Hash | 입력에서 계산한 고정 길이의 요약값. 이미지가 바뀌었는지 비교합니다. | [06강](lessons/06-attestation.md) |
| 그랜트 | KMS grant | 특정 주체가 특정 키 작업을 할 수 있도록 부여한 권한 | [06강](lessons/06-attestation.md) |
| 시작 템플릿 | Launch template | 서버를 만들 때 적용할 설정. 여기서는 Enclaves 옵션을 켭니다. | [07강](lessons/07-eks-node.md) |
| 노드 그룹 | Node group | 비슷한 설정을 쓰는 워커 노드 묶음 | [07강](lessons/07-eks-node.md) |
| 머신 이미지 | Amazon Machine Image (AMI) | 부모 EC2를 부팅할 운영체제와 소프트웨어를 준비한 이미지 | [09강](lessons/09-sandboxes.md) |

## 자주 혼동하는 쌍

| 한쪽 | 다른 쪽 | 어디서 구별할까요? |
| --- | --- | --- |
| EIF 파일 | 실행 중인 엔클레이브 | [03강](lessons/03-image.md)에서 파일은 남아도 메모리는 사라집니다. |
| 빌드 측정값 | 실행 증명 문서 | [06강](lessons/06-attestation.md)에서 전자는 승인 후보, 후자는 검증할 실행 증거입니다. |
| 실행 ID | CID | [04강](lessons/04-vsock.md)에서 관리할 대상을 가리키는 값과 연결 주소를 구분합니다. |
| 장치 1개 | vCPU 1개 | [07강](lessons/07-eks-node.md)에서 장치 요청이 통과해도 예약 CPU가 부족할 수 있습니다. |
| 주문 번호 | 요청 ID | [11강](lessons/11-bedrock.md)에서 같은 주문을 두 번 조회하면 대화 요청은 두 건입니다. |
