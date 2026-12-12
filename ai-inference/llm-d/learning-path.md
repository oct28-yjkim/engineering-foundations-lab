# llm-d — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

모델 서버를 두 개 띄워 놓고 같은 주소로 질문을 스무 번 보냅니다. 둘 다 정상이라고 뜨면 열 번씩 나눠서 답할까요? 실제로 어느 서버가 요청을 받았는지를 보기 전까지는 알 수 없습니다.

쿠버네티스는 모델을 실행할 위치를 정합니다. 질문이 들어올 때마다 **llm-d의 라우터**는 어느 서버로 보낼지 선택하는 구성 요소인 EPP에 묻습니다. 두 서버가 모두 실행 중이어도 요청을 똑같이 나눠 받는다는 보장은 없습니다.

처음에는 실제 모델을 대신해 응답을 돌려주는 시뮬레이터 두 개로 실험합니다. GPU 없이도 서버에 직접 보낸 요청과 라우터를 거쳐 보낸 요청의 경로를 비교할 수 있습니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 전용 kind→CRD/Helm→router·simulator Ready→API 요청 순서로 D01부터 진행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 설치: CRD·chart·context의 역할을 구분한다 | [설명 1](environment.md) |D01의 전용 kubeconfig와 설치 스크립트 순서 실행 — [실습으로 이동](labs/README.md) | router와 simulator 2개 Ready·API 성공 | 제공 코드 |
| 02 | 요청 경로: backend 직접 호출과 router 경유를 비교한다 | [설명 2](labs/README.md) |D02 정상/SSE 비교→D03 pool selector·port·endpoint 조사 — [실습으로 이동](labs/README.md) | hop별 응답과 실제 backend 선택 | 제공 코드 + 수동 절차 |
| 03 | scheduling: replica 수와 선택 정책은 다른 설정이다 | [설명 3](internals.md) |D04 2→1→2 replica→D05 random/prefix-load 설정 비교 — [실습으로 이동](labs/README.md) | 분포·rendered values·rollout·새 요청 회복 | 제공 코드 + 수동 절차 |
| 04 | 운영: router·backend·model 오류 층을 나눈다 | [설명 4](operations.md) |D06 관측→D07 selector/0 backend 사건→D08 rollback — [실습으로 이동](labs/README.md) | 사건 2건과 동일 workload 정답 회복 | 제공 코드 + 수동 절차 |
| 05 | 실제 모델: simulator를 GPU vLLM backend로 교체한다 | [설명 5](gpt2.md) |GPU 사전 검사 후 public GPT-2, 다음 custom export 배포 — [실습으로 이동](gpt2.md) | 실제 생성·model ID·image digest·원복 | 제공 코드 + GPU cluster |
| 06 | 분산 확장: P/D 분리와 KV 이동에는 추가 조건이 있다 | [설명 6](advanced.md) |기본/GPU 관문 뒤 topology별 한 실험 선택 — [실습으로 이동](advanced.md) | 통신·cache·SLO·회복의 실측 | 별도 환경 + 직접 구현 |

## 4. 어디까지 제공되는가

기본 simulator는 추론 품질이나 GPU KV 절감의 증거가 아닙니다. GPT-2 GPU manifest와 custom model 연결은 제공하지만 GPU node/device plugin/registry는 준비해야 합니다. P/D·정확한 KV events·외부 Gateway·autoscaling은 별도 확장입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [기존 실행 검증 범위](../common/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음: 실제 GPT-2 GPU backend](gpt2.md)
