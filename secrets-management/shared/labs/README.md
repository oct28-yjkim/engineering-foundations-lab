# LAB 도구 모음 — Vault·OpenBao 공통

[코스 홈](../../README.md) · [00 개요](../lessons/00-overview-first-secret.md) · [제품 비교](../comparison.md) · [검증 기록](validation.md)

모든 강의 LAB은 이 폴더의 [env.sh](env.sh)를 씁니다. 저장소 루트에서 실행합니다.

## 1. env.sh

```bash
export PRODUCT=openbao     # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up                      # dev 서버 시작 (127.0.0.1:8200, root 토큰 lab-root)
lab_check                   # health·KV 쓰기·읽기 확인
api GET sys/health | jq .   # HTTP API 호출
cli kv get secret/hello     # 컨테이너 안 CLI (bao 또는 vault)
lab_down                    # 컨테이너 삭제
```

| 함수·변수 | 하는 일 |
| --- | --- |
| `PRODUCT` | `openbao`(기본) 또는 `vault`. 이미지·CLI 이름·환경 변수 접두사가 정해짐 |
| `LAB_PORT`, `LAB_NAME`, `LAB_NET` | 호스트 포트(8200), 컨테이너 이름, docker 네트워크(seclab). 두 제품을 같이 띄울 때 바꿈 |
| `lab_up` / `lab_check` / `lab_down` | dev 서버 시작(준비될 때까지 대기) / health·KV 쓰기·읽기 확인 / 강의에서 만든 컨테이너·볼륨·네트워크까지 삭제 |
| `api METHOD path [json]` | `curl`로 `/v1/<path>` 호출. 토큰은 `API_TOKEN`이 있으면 그 값 |
| `code METHOD path [json]` | 위와 같지만 HTTP 상태 코드만 출력 |
| `cli 명령...` | 컨테이너 안에서 `bao`/`vault` 실행. 토큰은 `CLI_TOKEN`이 있으면 그 값 |

| 제품 | 이미지 | CLI |
| --- | --- | --- |
| OpenBao | `openbao/openbao:2.7.3` | `bao` |
| Vault | `hashicorp/vault:2.2.2` | `vault` |

dev 서버는 메모리 저장·자동 unseal·TLS 없음입니다. 실제 비밀이나 운영 토큰을 넣지 않습니다. 01강(seal)과 08강(Raft)은 강의 안에서 설정 파일로 실제 서버를 띄웁니다.

강의 00~08의 LAB을 한 번에 실행해 예상 출력과 비교하려면 저장소 루트에서 `python3 scripts/lab_run.py secrets-management/shared`를 실행합니다(기본 `PRODUCT=openbao`, 약 6분). 토큰·암호문·일련번호처럼 실행마다 바뀌는 값은 [lab.yaml](lab.yaml)의 `runner.masks`가 가리고 비교합니다. 형식은 [LAB 표준](../../../foundations/lab-standard.md)을 따릅니다.

## 2. compare.sh

같은 요청을 두 제품에 보내 결과를 나란히 보여 줍니다. 설명은 [제품 비교 LAB](../comparison.md)에 있습니다.

```bash
bash secrets-management/shared/labs/compare.sh
```

## 3. 자동 검증 runner (선택)

`engine_lab.py`는 격리된 Compose dev 서버([OpenBao](../../openbao/compose.yaml), [Vault](../../vault/compose.yaml))에 KV CAS·최소 권한 토큰·자기 폐기 검사 8개를 돌립니다. 컨테이너는 `network_mode: none`이고 호스트 포트를 열지 않습니다.

```bash
docker compose -f secrets-management/openbao/compose.yaml up -d
python3 -B secrets-management/shared/labs/engine_lab.py --product openbao --run-local | jq -c '{status, version}'
docker compose -f secrets-management/openbao/compose.yaml down
```

```text
{"status":"PASS","version":"2.7.3"}
```

Vault는 `openbao`를 `vault`로 바꿉니다. Windows Docker Desktop에서 Docker 주소를 직접 지정하려면 `docker --host npipe:////./pipe/dockerDesktopLinuxEngine compose ...`처럼 씁니다.

## 4. 원리 모형 (선택, Docker 없이)

권한·버전·만료·과반 규칙을 작은 Python 모형으로 확인합니다. 제품 서버가 아니며, 정답과 반례는 [offline.md](offline.md)에 있습니다.

```bash
python3 -B secrets-management/shared/labs/offline_lab.py --lab all
python3 -B -m unittest discover -s secrets-management/shared/labs -p "test_*.py"
```

| 모형 | 확인하는 것 | 관련 강의 |
| --- | --- | --- |
| `exact-acl` | 같은 경로의 capability 합집합, deny 우선, data/metadata 분리 | [02](../lessons/02-auth-policy-token.md) |
| `kv-cas` | CAS 경쟁, 버전, delete/undelete/destroy | [03](../lessons/03-kv-v2.md) |
| `lease-clock` | 갱신 상한, 만료, 회수 실패와 재시도 | [04](../lessons/04-leases-dynamic-db.md) |
| `raft-quorum` | 과반, 네트워크 분리, nonvoter | [08](../lessons/08-raft-ha-snapshot.md) |
