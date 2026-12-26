# 07. 최소 재현과 캡스톤 딥다이브 — "읽었다" 대신 실패하는 테스트를 남기기

[← 06 평가 설계](06-evaluation.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md#07-최소-재현과-캡스톤) · [논문 검토 템플릿](../templates/paper-review.md) · [실험 보고서 템플릿](../templates/experiment-report.md) · [재현 계약](../reproducibility.md)

구현을 일부러 틀리게 바꿔도 테스트가 통과한다면 무엇을 확인한 걸까요? 논문에서 검증할 주장 하나를 고르고 코드와 별개로 정답을 구합니다. 올바른 구현은 통과하고 잘못된 구현은 실패하는지 확인한 뒤 실험 조건과 한계를 기록합니다.

모듈: M13 소스 추적·최소 재현(25–26주) · M14 mini-capstone(27–28주)

이 강의를 마치면:

- 주장의 크기를 READ · TOY · SCALED-DOWN · PAPER-REPRODUCTION 네 수준으로 구분해 말할 수 있는 것과 없는 것을 적습니다.
- 학습 경로나 검색 경로를 따라 소스 코드의 다섯 지점(파일·심볼·커밋·입출력 shape)을 기록합니다.
- 제공 실험에 변이(마스크 무시, DPO 부호 뒤집기)를 넣어 기대한 검사가 실패하고, 복구하면 다시 통과하는 것을 확인합니다.
- 재현 기록에 소스 해시·런타임·seed를 남기고 동료가 같은 명령으로 확인하게 합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 주장 축소 | 큰 질문을 한 문장으로 | "RAG를 이해했다" → "인덱스 버전이 어긋나면 어떤 질문이 틀리는가" |
| 증거 수준 | 운전면허 등급 | READ(읽음) · TOY(작은 입력 검증) · SCALED-DOWN(축소 실험) · PAPER-REPRODUCTION(원 조건 대조) |
| 소스 추적 | 배관 따라가기 | 입력 → 처리 → 출력 경로의 코드 위치를 커밋과 함께 기록 |
| 오라클(oracle) | 정답지 | 구현과 독립으로 만든 기대값(손 계산, 별도 solver, 사람 라벨) |
| 변이(mutation) | 일부러 고장 내기 | 마스크 제거·부호 반전 같은 버그를 넣어 테스트가 잡는지 확인 |
| 반증 조건 | 틀렸다고 인정할 기준 | 결과를 보기 전에 "이렇게 나오면 가설 기각"을 적어 둠 |
| 사전 등록 | 시험 전에 채점 기준 공개 | 주 지표·비교·중단 조건을 실행 전에 고정 |
| 매니페스트(manifest) | 재료 목록 | 소스 해시·라이브러리 버전·데이터 해시·seed 목록 |
| 영(null) 결과 | 효과 없음도 결과 | 방법과 증거가 명확하면 효과가 없다는 결과도 유효 |

## 2. 구조

**그림 7-1. 물리 구조: 재현 작업 환경 배치**

```mermaid
flowchart TB
    subgraph PC["학습자 PC"]
        REPO[("이 리포지토리 checkout<br/>labs/·templates/")]
        SRC[("외부 소스 checkout<br/>별도 디렉터리, 태그·커밋 고정")]
        RUN["실험 프로세스<br/>python3 -B ..."]
        OUT[("실험 원장·보고서<br/>run/query/attempt ID")]
    end
    subgraph PEER["동료 PC (새 환경)"]
        RERUN["같은 명령 재실행"]
    end
    REPO -->|"스크립트 읽기"| RUN
    SRC -->|"표적 테스트만 실행"| RUN
    RUN -->|"stdout 요약·해시 기록"| OUT
    OUT -->|"보고서·manifest 전달"| RERUN
    RERUN -.->|"결과 대조"| OUT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class RUN,RERUN proc
    class REPO,SRC,OUT store
```

**그림 7-2. 논리 구조: 주장에서 결론 수준까지**

```mermaid
flowchart LR
    CLAIM["논문 주장<br/>원문 section·revision"] -->|"한 문장으로 축소"| HYP["관측 가능한 가설"]
    HYP -->|"담당 코드 찾기"| PATH["소스 경로 5지점<br/>파일·심볼·커밋·shape"]
    HYP -->|"구현 전에 고정"| ORACLE["독립 오라클<br/>손 계산·solver·라벨"]
    PATH -->|"실행"| RESULT["실제 결과"]
    ORACLE -->|"비교"| RESULT
    MUT["변이 주입"] -.->|"기대한 테스트가 실패해야 함"| RESULT
    RESULT -->|"조건 차이를 반영"| LEVEL["결론 수준<br/>READ·TOY·SCALED·PAPER"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HYP,PATH,RESULT proc
    class ORACLE,MUT,LEVEL ctrl
```

| 수준 | 말할 수 있는 것 | 아직 말할 수 없는 것 |
| --- | --- | --- |
| READ | 원문과 가정을 설명함 | 코드를 실행했고 결과가 재현됨 |
| TOY | 작은 입력에서 식·불변식·평가기 계약을 검증함 | 논문의 모델 성능·GPU 속도 재현 |
| SCALED-DOWN | 축소 데이터·모델에서 정한 가설을 시험함 | 원 실험의 수치·순위와 같음 |
| PAPER-REPRODUCTION | 고정한 원 실험 조건과 결과를 허용 오차로 대조함 | 다른 모델·데이터·제품으로의 일반화 |

이 코스의 `lab.py`·`paper_checks.py` 결과는 모두 TOY 수준입니다. "논문 재현 실패"와 "원 데이터·모델·예산이 없어 실행 불가"도 서로 다른 상태로 기록합니다.

## 3. 동작 흐름

<a id="m13"></a>

### 3-1. M13: 주장에서 변이 검출까지

**그림 7-3a. 동작 흐름: 원래 구현의 통과 여부 확인**

```mermaid
sequenceDiagram
    autonumber
    participant R as 연구자
    participant O as 오라클 (독립)
    participant I as 구현
    participant T as 테스트
    R->>O: 기대값과 허용 오차를 먼저 고정
    R->>I: 원래 구현 실행
    I->>T: 결과
    T-->>R: 통과 (기준 상태)
```

원래 구현이 통과해야 이후의 실패를 변경한 코드와 연결할 수 있습니다.

**그림 7-3b. 동작 흐름: 한 곳을 바꿔 테스트가 잡아내는지 확인**

```mermaid
sequenceDiagram
    autonumber
    participant R as 연구자
    participant I as 구현
    participant T as 테스트
    R->>I: 변이 하나 주입 (예 - 마스크 무시)
    R->>R: 어떤 테스트가 실패해야 하는지 미리 적음
    I->>T: 변이 결과
    T-->>R: 기대한 테스트가 실패해야 함 (시간 초과 등 무관한 실패는 제외)
```

변경을 되돌렸을 때 같은 테스트가 다시 통과하는지 확인합니다.

**그림 7-3c. 동작 흐름: 원상 복구 후 결과 기록**

```mermaid
sequenceDiagram
    autonumber
    participant R as 연구자
    participant I as 구현
    participant T as 테스트
    R->>I: 복구
    I->>T: 결과
    T-->>R: 다시 통과
    R->>R: 소스 해시·입력 해시·기대/실제·상태 기록
```

소스 추적 순서:

1. 원문이나 저자 공식 프로젝트가 연결한 구현에서 출발합니다. 공식 구현이 없거나 지금 패키지가 다른 알고리즘이면 그 사실을 적습니다.
2. 별도 디렉터리에 checkout하고 태그·커밋, 수정 여부(dirty), 의존성 잠금, 라이선스, 데이터·모델 사용 조건을 적습니다.
3. 필요한 경로만 읽습니다. 검색이면 전처리 → 인코딩 → 점수 → top-k·필터 → 지표, 학습이면 배치 → 마스크·타깃 → 손실 → 그래디언트 → 업데이트 → 평가.
4. 다섯 지점 이상에 파일·심볼·커밋·입출력 shape/dtype·오류 조건을 붙입니다.
5. 업스트림 전체 테스트 대신 가장 작은 표적 테스트를 고릅니다. 실행 전 입력 파일·외부 엔드포인트·필요 자원·중단 조건을 확인합니다.

<a id="m14"></a>

### 3-2. M14: 2주 mini-capstone

**그림 7-4. 상태 변화: 연구 패키지의 진행 상태**

```mermaid
stateDiagram-v2
    state "가설·비교 고정" as REGISTERED
    state "하네스 정리" as HARNESS
    state "기준선·변인 실행" as RUNNING
    state "실패 주입·검증" as VERIFYING
    state "보고·동료 재현" as REPORTED
    state "범위 축소" as SCOPED
    [*] --> REGISTERED: 실험 하나 선택
    REGISTERED --> HARNESS: 주 지표·반증 조건 기록
    HARNESS --> RUNNING: 명령 하나·고정 입력·manifest
    RUNNING --> VERIFYING: 모든 시도 보존
    RUNNING --> SCOPED: 예산 소진 (부분 결과 보존)
    VERIFYING --> REPORTED: 기대한 실패와 복구 확인
    SCOPED --> REPORTED: 미실행 칸 표시
    REPORTED --> [*]
```

| 작업 | 시간 | 끝나는 조건 |
| --- | ---: | --- |
| 가설·비교·중단 조건 고정 | 3 | 결과를 보기 전 주 지표와 반증 조건 기록 |
| 기존 하네스 정리 | 5 | 명령 하나·고정 입력·버전 manifest |
| 기준선·변인 실행 | 6 | 모든 시도와 질문별 결과 보존 |
| 실패 주입·독립 검증 | 4 | 기대한 실패와 복구 확인 |
| 보고서·동료 재현 | 6 | 제한된 결론과 재실행 증거 |

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 명령·파일 |
| --- | --- | --- |
| 변이 검출 | 고장 낸 구현에서 기대한 검사가 실패하는지 | `paper_checks.py mutation` |
| 재현 매니페스트 | 소스 해시·런타임·seed | `paper_checks.py manifest` |
| 단위 테스트 묶음 | 양성·음성 입력 전체 | `python3 -B -m unittest discover -s ai-models/llm-paper-lab/labs -p "test_*.py"` |
| 논문 검토 양식 | 주장·증거·반증 조건·원문 위치 | [templates/paper-review.md](../templates/paper-review.md) |
| 실험 보고서 양식 | 환경·원장·독립 증거·한계·재현 안내 | [templates/experiment-report.md](../templates/experiment-report.md) |

연구 후보(하나만 고름):

| 주제 | 사전 등록할 가설 | 허용되는 작은 결론 |
| --- | --- | --- |
| 수치 | 특정 마스크 변이가 어텐션 오라클과 불일치한다 | 작은 입력·dtype·허용 오차에서의 정확성 |
| 학습 | 어댑터·선호 손실의 부호·스케일 변화가 손 계산·수치 미분과 일치한다 | 스칼라·작은 행렬 수준 |
| 검색 | 말뭉치 revision 불일치가 고정 질문 집합의 특정 문서 누락을 만든다 | 이 말뭉치·순위기·revision에서의 실패 |
| 문맥 | 근거 위치만 바꾼 묶음 차이가 특정 프롬프트·버전에서 남는다 | 실제 실행한 모델·질문 분포의 관측 |
| 에이전트 | 반복 관측이 있어도 최대 단계에서 명시적으로 끝난다 | 로컬 상태 기계의 유한 종료 |
| 평가 | 실패 샘플 제외가 묶음 비교의 분모를 바꾸고 점수를 왜곡한다 | 작은 합성 평가기의 집계 계약 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　재현 실험에 넣은 변이 → 틀린 구현을 잡아낸 검사

1. **Skydive에 요청** “이 실습에서 ‘재현 실험에 넣은 변이’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 7-1. 제공 실험에 변이를 넣어 검출하기’입니다.
3. **결과 확인** **틀린 구현을 잡아낸 검사**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** "제공 LAB이 전부 PASS다"라는 결과로 말할 수 있는 수준과 없는 수준은?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비: 저장소 루트, Python 3.10 이상, 설치 없음, 비용 $0.

### LAB 7-1. 제공 실험에 변이를 넣어 검출하기

`lab.py`를 모듈로 불러 `masked_softmax`를 마스크를 무시하는 함수로, `dpo_loss`를 chosen·rejected를 뒤바꾼 함수로 잠시 바꾼 뒤 각 실험을 실행하고 원래대로 되돌립니다. 파일은 수정하지 않습니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py mutation
```

예상 출력:

<!-- lab: expect -->
```text
마스크 무시        attention PASS    FAIL(causal positive/negative controls failed)  PASS
DPO 부호 뒤집기    dpo       PASS    FAIL(DPO reference baseline failed)             PASS
PASS: 두 변이 모두 기대한 검사에서 실패하고, 복구하면 다시 통과
```

- "마스크 무시"는 [01강 LAB 1-1](01-transformers-scaling.md)의 음성 대조(`causal positive/negative controls`)가, "DPO 부호 뒤집기"는 [02강 LAB 2-4](02-adaptation-alignment.md)의 `log(2)` 기준·방향 검사가 잡았습니다. 실패 메시지가 **기대한 검사**에서 나와야 변이 검출 성공입니다.
- 직접 해 보기: `cmd_mutation()`에 세 번째 변이(예: `kv_cache_bytes`에서 K·V 2배를 빼기)를 추가하고, `run_kv_cache`의 어느 검사가 실패해야 하는지 먼저 적은 뒤 실행해 보세요.

### LAB 7-2. 재현 매니페스트와 전체 테스트

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py manifest
python3 -B -m unittest discover -s ai-models/llm-paper-lab/labs -p "test_*.py" 2>&1 | tail -3
```

예상 출력:

<!-- lab: expect -->
```text
sha256 lab.py           <HEX>
sha256 paper_checks.py  <HEX>
seed 20261004 (lab.py evaluation 부트스트랩, paper_checks.py speculative 몬테카를로)
PASS: 재현 기록에 붙일 소스 해시와 런타임
OK
```

- 해시는 파일이 한 글자만 바뀌어도 달라집니다. 보고서에 이 두 줄과 Python 버전을 붙이면 동료가 같은 소스로 돌렸는지 확인할 수 있습니다.
- `OK` 앞 줄의 테스트 개수(`Ran N tests`)도 기록합니다. 테스트를 지워서 통과시키는 일을 막기 위해서입니다.

### 연구 패키지(제출물)

[실험 보고서](../templates/experiment-report.md)에 다음을 씁니다.

1. **원문 연결:** P번호, 실제 읽은 revision, 원 주장과 이번 축소 가설의 차이.
2. **환경:** 리포지토리·소스 SHA, Python·라이브러리·모델·토크나이저 revision, 하드웨어·dtype, seed 정책, 데이터 해시, 사용 권한. 알 수 없는 공급자 내부 구성은 unknown.
3. **실험 원장:** run/query/attempt ID, 기준·변형, 바꾼 변수, 전체 실패, 비용·지연 또는 미측정, 취소·시간 초과 처리.
4. **독립 증거:** 손 계산·정답기·수동 라벨, 검사, 변이에서 의도한 실패, 복구 결과.
5. **결과와 한계:** 절댓값·차이·불확실성, 가장 강한 반례, 일반화할 수 없는 조건, 추가 실험 우선순위.
6. **재현 안내:** 새 환경에서 준비할 것, 정확한 작업 디렉터리·명령, 생성 파일, 예상 실행 규모.

통과 기준: 고정된 소스 경로 5개, 독립 오라클, 의도한 실패 → 복구, 재현 명령, 미검증 범위가 있어야 합니다. "PASS가 나왔다"가 아니라 **어떤 잘못된 구현에서 실패하는 테스트인지** 설명해야 합니다. 채점은 [공통 평가](../assessment.md)의 정확성·메커니즘/소스·실험/반증·운영/재현성 각 25점을 따릅니다.

### 선택 확장: 제품 통합(별도 일정)

캡스톤 뒤 제품형 실습을 원하면 범위·예산을 따로 정합니다. 다섯 제품은 필수가 아닙니다.

| 제품 | 연결할 계약 |
| --- | --- |
| [PostgreSQL](../../../databases/postgresql/README.md) | 말뭉치·라벨·버전 원장과 트랜잭션 |
| [Kafka](../../../streaming/kafka/README.md) | 인덱스 갱신 이벤트, 중복·재처리·삭제 반영 |
| [ClickHouse](../../../databases/clickhouse/README.md) | 질문·시도별 품질·지연·비용 집계와 집계 편향 |
| [Supabase](../../../platforms/supabase/README.md) | 사용자별 문서 접근, 실제 Auth·RLS 음성 검사 |
| [Sentry](../../../observability/sentry/README.md) | 프롬프트·문서·자격 증명을 유출하지 않는 실패 관측 |

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 구현 출력을 복사해 기대값으로 쓰면 안 됨 | 같은 버그를 공유 | 손 계산·별도 solver·사람 라벨로 먼저 고정 |
| 다른 코드라도 같은 식을 공유하면 독립성이 약함 | 같은 잘못된 식·데이터 | 서로 다른 방법(닫힌 식 vs 격자 탐색 등)으로 대조 |
| 무관한 실패는 변이 검출이 아님 | 시간 초과·import 오류도 실패로 보임 | 실패 메시지가 기대한 검사에서 나왔는지 확인 |
| 소스 HEAD ≠ 논문 당시 구현 | 이후 변경·다른 알고리즘 | 논문 시점 태그·커밋을 찾아 기록 |
| 업스트림 전체 테스트는 비쌀 수 있음 | 모델 다운로드·GPU·네트워크·유료 서비스 | 표적 테스트만, 실행 전 자원 확인 |
| 최소 재현이 원 현상을 잃을 수 있음 | 동시성·권한·정밀도를 지우면 현상이 사라짐 | 축소 과정에서 빠진 조건을 기록 |
| 논문 표 수치를 내 측정 열에 복사 | 측정과 인용이 섞임 | 예시·예상값·실제값을 분리 |
| 2주 일정 압박 | 비밀·개인정보·독립 오라클 생략 유혹 | 범위를 줄이고 검증 단계는 유지 |
| 벤치마크 데이터·가중치·토큰을 git에 넣으면 안 됨 | 라이선스·비밀 유출 | 경로·해시만 기록 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 변이를 넣어도 테스트가 통과 | 그 버그를 잡는 검사가 없음 | 음성 대조 추가(`paper_checks.py mutation`의 표처럼 기대 검사 명시) |
| 동료 환경에서 숫자가 조금 다름 | Python·플랫폼별 부동소수점 | 허용 오차 비교, `manifest`의 버전 대조 |
| 동료가 다른 결과를 얻음 | 소스가 다름 | sha256 두 줄 비교 |
| 결과가 가설과 달라 기준선을 바꾸고 싶음 | 사후 변경 유혹 | 사전 등록 문서대로 보고, 바꾸면 이유와 함께 별도 실험으로 |
| 예산이 떨어져 일부 칸이 비어 있음 | 실행 중단 | 0점이나 성공으로 채우지 않고 "미실행" 표시 |
| 테스트 수가 줄었는데 통과 | 테스트 삭제·필터 | `Ran N tests` 개수를 이전 기록과 비교 |

## 확인 문제

1. "제공 LAB이 전부 PASS다"라는 결과로 말할 수 있는 수준과 없는 수준은?
2. 변이 검출에서 "기대한 검사에서 실패"를 따로 확인해야 하는 이유는?
3. 구현을 실행해 나온 출력을 테스트의 기대값으로 저장하면 무엇이 문제인가요?
4. 예산이 떨어져 실험 행렬의 일부를 못 돌렸습니다. 보고서에 어떻게 적어야 하나요?

<details><summary>답 보기</summary>

1. TOY 수준(작은 입력의 식·불변식·평가기 계약 검증)까지입니다. 모델 성능·GPU 속도·원 논문 수치 재현은 말할 수 없습니다.
2. 시간 초과·import 오류처럼 무관한 이유로도 실패할 수 있습니다. 그 경우 테스트가 버그를 잡은 것이 아니므로 검출 성공으로 셀 수 없습니다.
3. 구현에 버그가 있으면 그 버그가 기대값에 그대로 들어가 테스트가 항상 통과합니다. 기대값은 구현과 독립인 오라클로 먼저 정해야 합니다.
4. 실행한 부분의 결과는 그대로 남기고, 못 돌린 칸은 "미실행"으로 표시하며 결론 범위를 줄입니다. 0점이나 성공으로 채우지 않습니다.

</details>

---

[← 06 평가 설계](06-evaluation.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
