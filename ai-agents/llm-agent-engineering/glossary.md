# 코딩 에이전트 용어 사전

[과정 안내](README.md) · [실습 예제](labs/basics.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 기준선 | baseline | 수정 전 같은 입력으로 측정해 둔 결과 | [01강](lessons/01-first-fix.md) |
| 패치 | patch | 코드에서 빠진 줄과 추가된 줄로 나타낸 변경분 | [01강](lessons/01-first-fix.md) |
| 도구 호출 | function calling | 모델이 함수 이름과 인자를 제안하고 실행기가 결과를 돌려주는 절차 | [02강](lessons/02-function-calling.md) |
| 호출 ID | tool call ID | 도구 요청에 해당하는 응답을 찾는 번호 | [02강](lessons/02-function-calling.md) |
| 스키마 | schema | 도구가 받는 값의 모양과 종류를 정한 규칙 | [02강](lessons/02-function-calling.md) |
| 컨텍스트 | context | 모델이 이번 차례에 받는 지시와 자료 | [03강](lessons/03-context.md) |
| 작업 기억 | working memory | 다음 결정을 위해 남겨 둔 현재 작업의 근거 | [03강](lessons/03-context.md) |
| 관찰 | observation | 도구가 실제로 돌려준 값 | [04강](lessons/04-loop.md) |
| 단계 한도 | step limit | 실행기가 제공하는 최대 행동 기회 | [04강](lessons/04-loop.md) |
| 샌드박스 | sandbox | 코드가 접근할 수 있는 자원을 제한한 실행 환경 | [05강](lessons/05-permissions.md) |
| 허용 목록 | allowlist | 열거나 바꿀 수 있는 대상의 명시적인 목록 | [05강](lessons/05-permissions.md) |
| 회귀 | regression | 전에 되던 동작이 변경 뒤 깨지는 현상 | [06강](lessons/06-repair.md) |
| 반례 | counterexample | 후보 수정안이 틀렸음을 보여 주는 입력 | [06강](lessons/06-repair.md) |
| 추론 서버 | inference server | 모델을 실행하고 요청마다 생성한 결과를 돌려주는 프로그램 | [07강](lessons/07-local-llm.md) |
| 도구 호출 파서 | tool call parser | 생성한 문장을 도구 호출 형식으로 해석하는 코드 | [07강](lessons/07-local-llm.md) |
| 인계 | handoff | 다른 역할이 판단할 수 있게 필요한 자료를 넘기는 일 | [08강](lessons/08-review.md) |
| 승인 조건 | gate | 여러 검사를 통과해야 다음 단계로 진행하는 규칙 | [08강](lessons/08-review.md) |
| 해결률 | resolution rate | 모든 과제 중 정해진 검증을 통과한 과제의 비율 | [09강](lessons/09-evaluation.md) |
| 평가 실행기 | evaluation harness | 과제마다 같은 환경을 준비하고 채점하는 프로그램 | [09강](lessons/09-evaluation.md) |
| 행동 정책 | policy | 현재까지의 기록을 다음 행동으로 바꾸는 규칙 | [10강](lessons/10-capstone.md) |
| 음성 인식 | speech-to-text, STT | 녹음에서 말한 내용을 추정해 글로 옮기는 일 | [11강](lessons/11-stt.md) |
| 전사문 | transcript | 음성에서 옮겨 적은 문장 | [11강](lessons/11-stt.md) |
| 문자 오류율 | character error rate, CER | 삽입·삭제·치환의 최소 횟수를 기준 문장의 문자 수로 나눈 값 | [11강](lessons/11-stt.md) |
| 음성 합성 | text-to-speech, TTS | 주어진 문장을 읽는 음성을 만드는 일 | [12강](lessons/12-tts.md) |
| 샘플링 주파수 | sample rate | 채널 하나에서 1초 동안 기록한 소리 표본 수 | [12강](lessons/12-tts.md) |
