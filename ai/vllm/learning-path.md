# vLLM — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

vLLM은 이미 학습한 모델의 token 생성 요청을 처리하는 추론 엔진입니다. tokenize→prefill→decode 과정에서 scheduler가 요청을 묶고 KV cache를 관리합니다. GPT-2 completion을 기준으로 정상 응답부터 batching·cache·운영 한계까지 측정합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. GPU 확인→고정 모델 다운로드→서버→completion/SSE 순서로 V01부터 진행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 설치·artifact: driver/runtime/model/tokenizer를 맞춘다 | [설명 1](environment.md) |V01 환경 점검과 snapshot SHA 고정 — [실습으로 이동](labs/README.md) | CUDA tensor와 실제 completion 성공 | 제공 코드 + GPU |
| 02 | API·streaming: 부분 응답과 완료 응답을 구분한다 | [설명 2](labs/README.md) |V02 greedy 반복과 SSE 완료 비교 — [실습으로 이동](labs/README.md) | finish reason·usage·오류 없는 스트림 종료 | 제공 코드 |
| 03 | prefill·decode: 입력 처리와 새 token 생성의 비용이 다르다 | [설명 3](internals.md) |V03에서 입력/출력 길이를 각각 변경 — [실습으로 이동](labs/README.md) | client 지연과 서버 지표의 측정 범위 | 제공 코드 + 수동 절차 |
| 04 | batching·KV: 동시성·메모리·재사용의 상충 관계를 본다 | [설명 4](internals.md) |V04 concurrency 1/2/4→V05 cache off/on cold/warm — [실습으로 이동](labs/README.md) | throughput·p95·queue·cache hit/query | 제공 코드 + 수동 절차 |
| 05 | 제약·운영: 잘못된 요청과 자원 문제를 구별한다 | [설명 5](operations.md) |V06 오류 3종→V07 종료/재시작→정상 요청 복구 — [실습으로 이동](labs/README.md) | 오류 층·지표 reset·새 baseline | 제공 코드 + 수동 절차 |
| 06 | 교체·회귀: 직접 학습한 artifact도 동일 계약으로 검증한다 | [설명 6](gpt2/learning-path.md) |V08 보고서 후 GPT G01–G06으로 확장 — [실습으로 이동](gpt2/learning-path.md) | export parity·모델별 정답/품질·rollback | 제공 코드 + GPU |

## 4. 어디까지 제공되는가

기본은 단일 NVIDIA GPU와 GPT-2 completion입니다. GPT-2에는 chat template가 없습니다. TP/PP·LoRA·양자화·대형 모델·production auth는 별도 모델/장비/구성 과제입니다. client 첫 text 지연을 token TTFT로 부르지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [기존 실행 검증 범위](../serving-common/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[직접 학습: GPT-2](gpt2/learning-path.md) · [요청 분산: llm-d](../llm-d/learning-path.md)
