# 비밀 관리 — Vault·OpenBao 통합 딥다이브

[전체 지도](../STUDY_GUIDE.md) › 비밀 관리

주문을 읽는 앱에 데이터베이스 비밀번호가 필요합니다. 이 값을 앱 설정에 직접 적어 둔다면 비밀번호를 바꿀 때마다 몇 군데를 고쳐야 할까요? 같은 설정을 백업해 둔 곳까지 생각하면 지난 비밀번호가 어디에 남았는지 알기도 어렵습니다.

[첫 실습](shared/lessons/00-overview-first-secret.md)에서는 연습용 값을 한곳에 넣고, 허락받은 쪽에서 꺼내 봅니다. 이렇게 민감한 값을 맡아 주는 서버로 OpenBao와 Vault를 씁니다. 두 제품은 기본 사용법이 비슷해 하나만 골라 진행할 수 있습니다.

## 1. 코스 구조

**그림 0-1. 논리 구조: 공통 강의 순서와 제품별 문서**

```mermaid
flowchart LR
    S["00 개요·첫 비밀"] --> A["01 Seal·Unseal"] --> B["02 인증·정책·토큰"]
    B --> C["03 KV v2"] --> D["04 Lease·동적 DB 계정"]
    D --> E["05 Transit"] --> F["06 PKI"]
    F --> G["07 감사 로그·Agent"] --> H["08 Raft·HA·스냅샷"]
    H --> X["제품 비교·전환"]
    S -. "PRODUCT=openbao" .- OB["OpenBao 안내"]
    S -. "PRODUCT=vault" .- VL["Vault 안내"]
```

| 강의 | 배우는 것 | 대표 LAB |
| --- | --- | --- |
| [00 개요·첫 비밀](shared/lessons/00-overview-first-secret.md) | 서버 부품, 요청 처리 순서, 응답 코드 | dev 서버 띄우고 CLI·curl로 첫 비밀 |
| [01 Seal·Unseal](shared/lessons/01-seal-unseal.md) | barrier, Shamir 조각, auto-unseal, 키 교체 | Raft 실서버 init 5/3, unseal, 재시작 후 sealed |
| [02 인증·정책·토큰](shared/lessons/02-auth-policy-token.md) | userpass·AppRole, 정책 HCL, 토큰 트리·TTL | 허용 200 / 거부 403 표 채우기, 연쇄 폐기 |
| [03 KV v2](shared/lessons/03-kv-v2.md) | 버전, CAS, delete·undelete·destroy | 동시 수정 충돌을 CAS로 막기 |
| [04 Lease·동적 DB 계정](shared/lessons/04-leases-dynamic-db.md) | lease, Database 엔진, static role | PostgreSQL 계정이 생기고 사라지는 것 확인 |
| [05 Transit](shared/lessons/05-transit.md) | 암호화 서비스, 키 회전, rewrap, 서명 | 키 회전 후 옛 암호문 rewrap |
| [06 PKI](shared/lessons/06-pki.md) | root·중간 CA, role, 발급·폐기, CRL | openssl로 체인 검증, 폐기 후 CRL 확인 |
| [07 감사 로그·Agent](shared/lessons/07-audit-agent.md) | audit HMAC, 감사 실패 시 차단, Agent 템플릿 | 비밀 변경 → Agent가 파일 다시 렌더링 |
| [08 Raft·HA·스냅샷](shared/lessons/08-raft-ha-snapshot.md) | 3노드 Raft, 리더 선출, 과반, 백업·복원 | 리더 kill → 선출 시간 측정, 스냅샷 복원 |

| 제품별 자료 | 내용 |
| --- | --- |
| [OpenBao 안내](openbao/README.md) | MPL 라이선스, namespace·self-init·static seal 등 OpenBao 전용 기능 LAB |
| [Vault 안내](vault/README.md) | Community / Enterprise 기능 구분, 2.x 변경점, 설치 저장소 |
| [제품 비교·전환](shared/comparison.md) | 실측 차이표, 선택 기준, Vault → OpenBao 전환 점검표, `compare.sh` |
| [용어 사전](shared/lessons/glossary.md) | 강의에 나오는 용어 한곳에 |
| [LAB 도구](shared/labs/README.md) | `env.sh`, `compare.sh`, 자동 검증 runner, 원리 모형 |
| 소스 읽기 (선택) | [OpenBao](openbao/source-reading.md) · [Vault](vault/source-reading.md) |

## 2. 시작하기

준비물은 Docker가 되는 Linux(Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu), `curl`, `jq`입니다.

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git
cd engineering-foundations-lab
export PRODUCT=openbao     # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
```

```text
openbao 준비 완료: http://127.0.0.1:8200 (2.7.3)
```

그다음 [00강](shared/lessons/00-overview-first-secret.md)부터 순서대로 진행합니다. 한 제품으로 끝까지 가고, 마지막에 `PRODUCT`만 바꿔 다른 제품에서 같은 LAB을 돌려 보면 차이가 바로 보입니다.

| 기준 버전 | 이미지 |
| --- | --- |
| OpenBao 2.7.3 | `openbao/openbao:2.7.3` |
| Vault Community 2.2.2 | `hashicorp/vault:2.2.2` |

권장 시간은 강의당 3~5시간, 전체 약 40시간입니다. 실습 실행 결과는 [검증 기록](shared/labs/validation.md)에 있습니다.

## 3. 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [AI 에이전트](../ai-agents/README.md) | MCP 도구 실행의 자격 증명 경계 |
| [프로비저닝](../provisioning/README.md) | Terraform state의 비밀, IaC에서 비밀 주입 |
| [실전 프로젝트](../capstones/README.md) | [비밀·신원·복구 캡스톤](../capstones/secrets-identity-recovery.md) |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
