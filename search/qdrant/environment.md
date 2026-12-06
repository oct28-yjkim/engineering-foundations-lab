# Qdrant 실습 환경

[시작](README.md) · [LAB 안내](labs/README.md) · [07 분산](lessons/07-distributed.md)

Docker Compose v2와 Python 3.10+를 준비합니다. 추가 SDK나 모델은 설치하지 않습니다. 수동 LAB은 bash + `curl` + `jq`를 씁니다(Ubuntu `sudo apt-get install -y jq`, Amazon Linux `sudo dnf install -y jq`). 이미지 다운로드·서버 기동은 학습자가 명시적으로 수행하며 회사 endpoint/credential·기존 DB를 연결하지 않습니다.

## 단일 노드

저장소 루트에서 실행합니다. `env.sh`는 환경 함수(`lab_up`·`lab_check`·`lab_down`)와 REST 호출 함수 `qd`를 불러옵니다.

```bash
source search/qdrant/labs/env.sh
lab_up                       # docker compose up + /readyz 대기(최대 60초)
$QDC ps --format '{{.Service}} {{.State}}'
lab_check                    # 임시 collection 생성·쓰기·exact 검색·삭제
```

기본 파일은 `qdrant` 한 서비스, host `127.0.0.1:16333` → container REST `6333`입니다. gRPC `6334`와 P2P `6335`는 host에 공개하지 않습니다. telemetry·CORS는 비활성화하고 REST 포트는 loopback에만 엽니다. (2026-12-06 전에는 Compose 네트워크를 `internal: true`로 두어 host 포트가 열리지 않았습니다. 지금은 기본 네트워크를 씁니다.)

```bash
curl -sS --noproxy '*' -m 10 http://127.0.0.1:16333/;       echo
curl -sS --noproxy '*' -m 10 http://127.0.0.1:16333/readyz; echo
```

`/`의 version이 1.19.1인지 확인합니다. `/readyz` 성공과 collection의 데이터·인덱스 완료는 다릅니다. 엔진에 curl이 있다고 가정한 healthcheck는 넣지 않았습니다. 시작에 시간이 필요하면 최대 60초 범위에서 직접 다시 확인하고 실패 원인을 logs에서 조사합니다. 무제한 재시도하지 않습니다.

단일 컨테이너 제한은 1GiB·2CPU이며 작은 fixture용 **학습 예산**입니다. 실제 제품의 최소 사양이나 성능 권장치가 아닙니다. 이미지·volume 여유 공간도 필요합니다. Windows 경로 bind mount 대신 Docker named volume을 사용합니다. [공식 local quickstart](https://qdrant.tech/documentation/quickstart/), [설치·스토리지 제약](https://qdrant.tech/documentation/installation/)

## 분산 환경은 별도 선택

`compose.cluster.yaml`은 다른 프로젝트·volume·포트를 쓰는 **독립 3노드**입니다. 단일 노드 파일과 여러 `-f`로 합치지 않습니다. container 제한 합계 3GiB·3CPU 외에 Docker/OS 여유 자원이 필요합니다. peer traffic은 프로젝트 내부 `6335`, REST 관찰은 host `16343/16344/16345`를 사용합니다. 시작·중단·실험 순서는 [07강 LAB 7-1~7-5](lessons/07-distributed.md)를 따릅니다.

노드 3개를 켠 것만으로 모든 데이터가 3중 복제되는 것은 아닙니다. collection의 shard 수·replication factor·write consistency와 실제 shard 상태를 별도로 확인합니다. 인증·TLS·다른 failure domain은 제공하지 않습니다.

## 데이터와 정지

강의 LAB은 `qd_new [접미사]`로 매번 새 `efl_qdrant_<32hex>[_접미사]` 컬렉션을 만들고 지우지 않습니다. `qdrant_lab.py`도 같은 형식의 새 이름을 씁니다. 기존 collection을 비우거나 삭제해서 재사용하지 않습니다. snapshot은 원본 volume과 다른 named volume에 있지만 **같은 Docker 호스트**에 있으므로 host 장애 대비 백업이 아닙니다.

```bash
$QDC stop      # 데이터·snapshot 보존, 다시 시작은 $QDC start
lab_down       # 단일·3노드 컨테이너와 볼륨(모든 collection·snapshot)까지 삭제
```

`stop`은 데이터·snapshot을 삭제하지 않습니다. `lab_down`은 이 LAB의 Compose 프로젝트 두 개(단일·3노드)와 06강 인증 컨테이너(`efl-qdrant-secure`)만 지우고, 라벨 `efl.lab=qdrant`가 붙은 남은 컨테이너 수를 출력합니다. 결과를 보존해야 하면 `lab_down` 전에 collection 이름·요청·응답을 기록합니다.

서비스는 무인증입니다. loopback은 다른 로컬 사용자를 막는 보안 경계가 아니며 Docker socket 접근자는 volume을 볼 수 있습니다. 실제 개인정보·키·운영 문서를 넣지 마세요. cloud API·Inference·embedding 다운로드·MCP 연결은 기본 과정 밖의 별도 선택입니다.
