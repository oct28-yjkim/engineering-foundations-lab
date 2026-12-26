# 온톨로지 LAB 환경 준비 (Ubuntu · Amazon Linux)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 주문을 여러 문장이나 행으로 표현했을 때 무엇을 한 개체로 셀지 정합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 행 수, 서로 다른 주문 ID 수, 관계 수를 각각 세고 잘못 연결된 사례를 찾습니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 **bash**에서, **저장소 루트**에서 실행합니다. 00~07강의 대부분은 파이썬 라이브러리(rdflib·owlrl·pySHACL)만으로 돌아가고, 03·07강의 서버 실습만 Docker로 Apache Jena Fuseki를 띄웁니다.

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 1코어 | 2코어 |
| 메모리 | 2GB (Fuseki 쓰면 4GB) | 4GB |
| 디스크 | 1GB 여유 | 2GB (Fuseki 이미지 포함) |
| OS | Ubuntu 24.04/26.04, Amazon Linux 2023 | |
| 파이썬 | 3.9 이상 (pySHACL 요구) | 3.12 이상 |
| Docker | 03·07강 Fuseki 실습만 | |

## 실습 비용

| 항목 | 비용 |
| --- | --- |
| 라이브러리·Fuseki·Java 이미지 | 무료(오픈소스: BSD·Apache 2.0) |
| 내 PC(WSL2 Ubuntu 포함) | 0원 |
| EC2로 할 경우 | `t3.medium`(2 vCPU, 4GB) 서울 리전 온디맨드 시간당 약 0.05달러 수준, 20시간 코스면 약 1달러 + EBS. 정확한 금액은 [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/) |
| 06강 LAB 6-5 (실제 Claude) | 한 번 실행에 기본 모델(`claude-opus-5-5`) 약 0.12달러, `claude-haiku-5-5` 약 0.003달러. [06강 비용 가이드](../lessons/06-ontology-agent.md#lab-6-5-실제-claude로-실행-선택-유료) |

## 1. 파이썬 라이브러리 설치

```bash
# Ubuntu
sudo apt update && sudo apt install -y python3 python3-venv git
# Amazon Linux 2023
sudo dnf install -y python3 git

source ai-agents/ontology/labs/env.sh
ont_setup                         # ~/.venvs/ontology-lab 에 설치 (약 1분)
source ai-agents/ontology/labs/env.sh   # 가상환경을 PATH에 올리려고 한 번 더
ont stats "$SCHEMA" "$DATA"
```

`트리플 171개`가 나오면 준비 완료입니다. `env.sh`가 만드는 것:

| 이름 | 뜻 |
| --- | --- |
| `ont` | `labs/ont.py`: stats·query·infer·validate·update·convert |
| `act` | `labs/actions.py`: 행동 목록·실행·감사 (05강) |
| `agent` | `labs/agent.py`: 온톨로지 기반 에이전트 (06강) |
| `$SCHEMA` `$DATA` `$SHAPES` `$D` | 온톨로지·데이터·셰이프 파일, 데이터 폴더 |
| `$ONT_STATE` | 작업 파일 위치 (기본 `/tmp/ont-lab`) |
| `$ONT_TODAY` | 기준일 (기본 `2026-12-05`). 지연 판정 결과가 언제 실행해도 같게 고정 |
| `fz_up` `fz_down` `fz_reset` `fz_load` `fzq` `fzu` | Fuseki 시작·중지·초기화·업로드·쿼리·변경 |

## 2. 실습 파일

| 파일 | 내용 | 쓰는 강의 |
| --- | --- | --- |
| `data/shop-ontology.ttl` | 클래스 10·관계 9·속성 8 (TBox) | 전체 |
| `data/shop-data.ttl` | 고객 3·상품 4·주문 4·배송 3·창고 2 (ABox). 일부러 타입을 빠뜨린 개체 2개 | 전체 |
| `data/shop-shapes.ttl` | SHACL 셰이프 5개 | 04~07 |
| `data/shop-actions.ttl` | 행동 3개 (쿠폰 발급·주문 취소·배송 완료) | 05~07 |
| `data/csv/*.csv` | 원본 시스템 표 (일부러 오류 포함) | 05 |
| `map_csv.py` | CSV → 온톨로지 매핑 | 05 |
| `gen_big.py` | 장애 훈련용 데이터 생성 | 07 |

## 3. Fuseki (03·07강)

Apache Jena는 공식 Docker 이미지를 배포하지 않습니다. 그래서 `fz_up`은 Maven Central의 공식 `jena-fuseki-server-6.3.0.jar`를 `~/.cache/fuseki/`에 한 번 내려받고, `eclipse-temurin:21.0.13.1_2-jre` 이미지에 읽기 전용으로 붙여 실행합니다(Jena 6은 Java 21 이상).

```bash
# Docker 설치 (처음 한 번)
# Ubuntu
sudo apt install -y docker.io
# Amazon Linux 2023
sudo dnf install -y docker

sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
newgrp docker
```

```bash
source ai-agents/ontology/labs/env.sh
fz_up mem          # 메모리 모드 (03강). 07강은 fz_up tdb2
fzq 'SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }'
fz_down
```

브라우저 UI는 `http://127.0.0.1:3030/`입니다. EC2라면 `ssh -L 3030:localhost:3030 ec2-user@<EC2 주소>` 후 내 PC 브라우저에서 엽니다.

## 4. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)). `lab_up`이 가상환경을 준비하고, 03·07강 Fuseki 블록은 Docker로 서버를 띄웠다 지우며, 끝나면 `lab_down`이 컨테이너·볼륨·`$ONT_STATE`를 지웁니다. 06강 LAB 6-5(실제 Claude)는 `paid` 마커라 `--include-paid`일 때만 실행합니다.

```bash
python3 scripts/lab_run.py ai-agents/ontology            # 전체 강의(약 2분)
python3 scripts/lab_run.py ai-agents/ontology 03         # 03 강의만
python3 scripts/lab_run.py ai-agents/ontology --fill 03  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

| 범위 | 결과 (2026-12-06) |
| --- | --- |
| 00~07강 bash 블록(Fuseki 포함) | 공통 러너로 Ubuntu 24.04 + Python 3.13, rdflib 7.6.0·owlrl 7.6.2·pySHACL 0.40.2, Fuseki 6.3.0(`eclipse-temurin:21.0.13.1_2-jre`)에서 전체 통과 |
| `agent.py --demo` | 루프·도구·승인·감사 경로 실행 확인 |
| `agent.py` + Claude API | SDK 2.17.0의 `beta.messages.create(fallbacks=...)` 서명까지 확인. 실제 호출 여부는 [lab.yaml](lab.yaml)의 `status` |

