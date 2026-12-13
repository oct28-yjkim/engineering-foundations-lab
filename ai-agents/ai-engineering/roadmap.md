# AI Engineering from Scratch · 20단계 학습 지도

[AI 전체 지도](../../ai-models/ai-overview.md) · [한국어 실습 8강](README.md) · [원문 542편 찾기](catalog.md)

**지금 만들려는 것부터 고르세요.** [원본 과정](https://aiengineeringfromscratch.com/)의 단계 번호와 이 블로그의 강의 번호는 서로 다릅니다. 표 왼쪽의 단계는 원문 목록을, 오른쪽 링크는 같은 주제를 연습할 수 있는 자료를 엽니다. 원본 전용 분야는 외부 과정이라고 표시했습니다.

- **모델이 어떻게 배우는지 궁금하다면** 01~03단계 → 07단계 → 10단계 순으로 수학, 학습, 어텐션, 토크나이저를 연결합니다.
- **근거가 있는 답변을 만들려면** 11단계의 [문맥 선택](lessons/02-context.md)부터 [검색과 답변 채점](lessons/05-evaluation.md)까지 진행합니다. 검색을 더 연습하려면 19단계의 64~69번 과제를 살펴보세요.
- **재고 조회와 예약을 연결하려면** 13단계의 [MCP 첫 호출](../mcp/lessons/00-overview-first-call.md) → 14단계의 [실행과 중단](lessons/06-agent-loop.md) → 15단계의 [승인](lessons/07-approval.md)과 [재개](lessons/08-recovery.md)를 따라가세요.

## 기초와 학습

| 원본 단계 | 원문 수 | 이어서 실습하기 |
| --- | ---: | --- |
| [00 · 환경 준비](catalog.md#phase-00) | 13 | [실습 파일 받기](../../foundations/preparation.md) · 터미널에서 Python 버전과 실행 위치 확인 |
| [01 · 수학 기초](catalog.md#phase-01) | 22 | [수학 진단](../../ai-models/math/diagnostic.md) · 선형대수와 미분부터 점검 |
| [02 · 머신러닝](catalog.md#phase-02) | 21 | [ML 논문 실험](../../ai-models/ml-paper-lab/learning-path.md) · 분류 오류와 검증 데이터 확인 |
| [03 · 신경망 기초](catalog.md#phase-03) | 13 | [DL 논문 실험](../../ai-models/dl-paper-lab/learning-path.md) · 역전파와 기울기 검산 |

## 이미지·언어·음성과 모델 구조

| 원본 단계 | 원문 수 | 이어서 실습하기 |
| --- | ---: | --- |
| [04 · 컴퓨터 비전](catalog.md#phase-04) | 28 | [CS336 멀티모달](../../ai-models/cs336/lessons/14-multimodal.md) · 작은 이미지 조각이 모델 입력이 되는 과정 |
| [05 · 자연어 처리](catalog.md#phase-05) | 29 | [문서 분할](lessons/03-chunking.md) · 문장의 경계가 검색 결과에 주는 영향 |
| [06 · 음성과 오디오](catalog.md#phase-06) | 17 | [원본의 음성 입문](catalog.md#phase-06) · 파형과 주파수부터 시작하는 외부 과정 |
| [07 · 트랜스포머](catalog.md#phase-07) | 16 | [CME295](../../ai-models/cme295/learning-path.md) · 어텐션과 위치 표현 복습 |
| [08 · 생성 모델](catalog.md#phase-08) | 15 | [원본의 생성 모델](catalog.md#phase-08) · 오토인코더와 확산 모델을 비교하는 외부 과정 |
| [09 · 강화학습](catalog.md#phase-09) | 12 | [CME295 강화학습](../../ai-models/cme295/lessons/04-rl-with-llms.md) · 기초 보상 개념을 언어 모델에 연결 |

## 언어 모델과 애플리케이션

| 원본 단계 | 원문 수 | 이어서 실습하기 |
| --- | ---: | --- |
| [10 · 언어 모델 직접 구현](catalog.md#phase-10) | 24 | [CS336 구현](../../ai-models/cs336/learning-path.md) · 토크나이저와 작은 모델 직접 구현 |
| [11 · LLM 애플리케이션](catalog.md#phase-11) | 17 | [01~05강](lessons/01-structured-output.md) · 구조화된 출력부터 검색, 인용 검증까지 |
| [12 · 멀티모달 AI](catalog.md#phase-12) | 25 | [CS336 이미지 토큰](../../ai-models/cs336/lessons/14-multimodal.md) · 텍스트와 이미지가 함께 들어갈 때의 비용 |

## 도구와 에이전트

| 원본 단계 | 원문 수 | 이어서 실습하기 |
| --- | ---: | --- |
| [13 · 도구와 프로토콜](catalog.md#phase-13) | 45 | [MCP Gateway & Registry](../mcp-gateway-registry/README.md) · 같은 이름을 가진 도구와 지역 구분 |
| [14 · 에이전트 구현](catalog.md#phase-14) | 54 | [06강](lessons/06-agent-loop.md) · 재고 조회를 멈추는 조건 |
| [15 · 장시간 실행과 통제](catalog.md#phase-15) | 22 | [07~08강](lessons/07-approval.md) · 사람의 승인과 중단 뒤 예약 재개 |
| [16 · 다중 에이전트](catalog.md#phase-16) | 25 | [두 역할로 나눠 보기](#two-roles) · 조회와 검산을 나눈 뒤 같은 입력으로 비교 |

## 운영과 종합 프로젝트

| 원본 단계 | 원문 수 | 이어서 실습하기 |
| --- | ---: | --- |
| [17 · 인프라와 운영](catalog.md#phase-17) | 29 | [AI 추론](../../ai-inference/README.md) · 서빙 비용과 지연 시간 관측 |
| [18 · 책임 있는 AI와 평가](catalog.md#phase-18) | 30 | [ML 시스템 설계](../../ai-mlops/ml-systems/learning-path.md) · 작은 평가 세트로 배포와 보류 결정 |
| [19 · 종합 프로젝트](catalog.md#phase-19) | 85 | [도구 권한·복구](../../capstones/mcp-tool-boundary-recovery.md) · 요청 재시도 뒤 실제 장부 상태 검증 |

<a id="two-roles"></a>

## 두 역할로 나눠 보기

[06강의 재고 조회](lessons/06-agent-loop.md)를 마친 뒤 해 볼 설계 과제입니다. 서울에 다섯 개를 예약하려는 고객에게 부산 재고 2개가 전달됐다고 가정합니다.

1. 한 프로그램이 일을 끝낼 때 어떤 지역의 기록을 보고 ‘부족’이라고 결정했는지 적습니다.
2. 조회 담당과 검산 담당을 나눕니다. 조회 담당이 수량 2만 반환할 때 검산 담당이 잘못된 창고를 구별할 수 있는지 확인합니다.
3. 지점·상품·수량을 함께 반환하게 바꿉니다. 검산 담당은 요청 지점이 다르면 예약을 보류합니다.
4. 같은 입력에서 잘못된 예약 수와 도구 호출 수를 각각 셉니다. 역할을 하나 더 만들지 않고 같은 검사를 할 수 있는 위치도 찾아보세요.

이 과제는 역할과 전달 정보를 정하는 연습입니다. 여러 모델을 실행하거나 성능을 측정하지 않습니다.

[원본 출처와 라이선스](sources.md) · [실습 검증 기록](labs/validation.md)
