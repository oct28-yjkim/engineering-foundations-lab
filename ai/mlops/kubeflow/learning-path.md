# Kubeflow — 순서대로 읽고 실습하기

[전체 학습 지도](../../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Kubeflow는 모델 자체를 대신 구현하는 도구가 아니라 Kubernetes 위에서 개발 환경·학습·실험 비교·파이프라인·서빙을 연결하는 플랫폼입니다. Workspace에서 작업한 코드가 Pipeline task로 실행되고 모델 artifact가 KServe에 전달되는 흐름을 작은 CPU 모델로 익힙니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment-choice.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. WSL2/kind 또는 Vagrant/kind 중 하나만 준비하고 LAB 01부터 08까지 같은 run 기록으로 진행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 환경·Profile: 사용자 작업 공간과 cluster 자원을 구분한다 | [설명 1](wsl2.md) |환경 선택 뒤 설치 문서, LAB 01 순서로 실행 — [실습으로 이동](wsl2.md) | context·nodes·pods·PVC·Profile 증거 | 제공 코드 + 수동 절차 |
| 02 | Workspace·PVC: 실행 환경과 보존 데이터를 나눈다 | [설명 2](labs/README.md) |LAB 02에서 파일 작성→pause/resume→권한 확인 — [실습으로 이동](labs/README.md) | 파일 hash 보존과 service account 권한 | 제공 코드 + 수동 절차 |
| 03 | Pipeline·artifact: task 의존성과 데이터 전달을 연결한다 | [설명 3](labs/README.md) |LAB 03에서 compile/upload/run, 04에서 cache/gate 변경 — [실습으로 이동](labs/README.md) | accuracy·모델 artifact·cache 재사용/실패 복구 | 제공 코드 + 수동 절차 |
| 04 | Katib: 같은 평가 기준으로 parameter를 비교한다 | [설명 4](labs/README.md) |LAB 05의 제한된 3 trials 실행 — [실습으로 이동](labs/README.md) | learning rate와 objective, 성공 trial 비교 | 제공 코드 + 수동 절차 |
| 05 | KServe: 학습 artifact를 요청 처리로 연결한다 | [설명 5](labs/README.md) |LAB 06에서 model.json export·배포·예측 — [실습으로 이동](labs/README.md) | 알려진 입력의 정답과 잘못된 입력 400 | 제공 코드 + 수동 절차 |
| 06 | 운영·재현성: Pod 정상과 모델 정답을 함께 확인한다 | [설명 6](operations.md) |LAB 07 사건 진단/복구→08 provenance/정리 — [실습으로 이동](labs/README.md) | 같은 입력 정답·image/config/artifact 지문 | 제공 코드 + 수동 절차 |
| 07 | GPT 연결: CPU 모델에서 학습 작업 관리로 확장한다 | [설명 7](llm/learning-path.md) |기본 8개 완료 후 L00부터 진행 — [실습으로 이동](llm/learning-path.md) | 직접 학습 결과와 Kubeflow 실행 증거 분리 | 제공 코드 + 직접 구현/별도 환경 |

## 4. 어디까지 제공되는가

기본은 CPU synthetic 모델·Workspaces·KFP·Katib·KServe입니다. minikube 전용 자동화는 없으며 kind가 기준입니다. GPU/DDP·Trainer 확장과 GPT-2 124M 전체 사전학습은 별도 단계입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: GPT-2 × Kubeflow](llm/learning-path.md)
