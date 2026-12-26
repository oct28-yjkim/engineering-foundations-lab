# 00. 코스 한눈에 보기 — 논문 11편을 작은 실험 4개로 확인하기

[학습 순서](../learning-path.md) · [다음: 01 일반화와 실험 설계 →](01-generalization.md)

[용어 사전](../glossary.md) · [논문 지도](../papers.md) · [커리큘럼](../curriculum.md)

편지함에 들어온 메일 스무 통 중 딱 한 통이 스팸입니다. 메일을 읽지도 않고 전부 정상이라고 표시하면 스무 통 중 열아홉 통을 맞힙니다. 정확도는 95%입니다. 이 필터를 계속 쓰고 싶으신가요?

정작 걸러야 했던 스팸 한 통은 그대로 남았습니다. ‘전체에서 몇 개를 맞혔나’와 ‘찾으려던 것 중 몇 개를 찾았나’는 이렇게 다른 답을 줍니다. 두 번째 비율을 **재현율**이라고 부릅니다. 이 예에서는 0%입니다.

머신러닝 논문 열한 편을 읽는 동안 이런 작은 반례를 네 가지 파이썬 실험으로 확인합니다. 먼저 네 실험을 돌리고 `PASS`의 뜻을 살펴봅시다. [다음 강의](01-generalization.md)에서는 방금 손으로 계산한 95%와 0%가 분류 실험에서 어떻게 함께 나오는지 확인합니다.

이 강의를 마치면:

- 실험 4개가 어느 논문·강의와 연결되는지 표로 설명합니다.
- `lab.py` 실행 한 번이 어떤 순서로 학습·검증·JSON 출력을 하는지 그림으로 설명합니다.
- `ml`·`mlv`·`mlpy` 세 함수로 실험을 돌리고 필요한 값만 골라 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 머신러닝(ML) | 예제를 보고 규칙을 스스로 정하기 | 데이터로 모델의 파라미터를 정하고, 보지 않은 데이터에서 성능을 확인하는 과정 |
| 모델 | 입력을 넣으면 답을 내는 계산식 | `w·x + b` 같은 식과 그 안의 숫자(파라미터) |
| 파라미터 | 계산식 안의 조절 손잡이 | 모델이 데이터를 보며 조정하는 숫자. 이 식에서는 가중치 `w`와 절편 `b`입니다. |
| 하이퍼파라미터(hyperparameter) | 손잡이를 돌리는 방법 | 사람이 정하는 설정(정규화 세기 `α`, 에포크 수, 트리 수) |
| 특성(feature) | 문제를 설명하는 단서 | 모델 입력 열 하나(나이, 금액 등) |
| 레이블(label) | 정답지 | 예측해야 하는 값. 분류면 0/1, 회귀면 숫자 |
| 오라클(oracle) | 채점표 | 코드와 따로 손으로 계산해 둔 정답. 실험 결과를 이것과 비교 |
| 픽스처(fixture) | 시험용 소품 | 코드 안에 고정한 작은 합성 데이터(점 4~8개) |
| 시드(seed) | 주사위를 굴리는 순서표 | 난수 생성기 시작값. 같으면 같은 결과가 재현됨 |

## 2. 구조

**그림 0-1. 물리 구조: 실험이 실행되는 위치**

```mermaid
flowchart TB
    USER["학습자 셸<br/>source labs/env.sh"]
    subgraph HOST["호스트 1대 (Ubuntu 24.04 · Amazon Linux 2023, CPU만)"]
        subgraph PROC["python3 프로세스 1개 (표준 라이브러리만)"]
            LAB["lab.py<br/>실험 4개 + 오라클 검사"]
            MEM[("메모리 안 픽스처<br/>점 4~8개, 상한 128개")]
        end
        VIEW["view.py<br/>JSON에서 값 고르기"]
        TEST["unittest 프로세스<br/>test_lab.py 38개"]
    end
    USER -->|"ml --lab NAME"| LAB
    LAB -->|"읽기"| MEM
    LAB -->|"stdout JSON 한 줄"| VIEW
    VIEW -->|"stdout 텍스트"| USER
    TEST -.->|"import해 함수 검사"| LAB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class LAB,VIEW proc
    class MEM store
    class TEST ctrl
    class USER ext
```

- 네트워크·파일 쓰기·GPU·Docker·패키지 설치가 없습니다. 출력 JSON의 `network_calls=0`, `file_writes=0`이 그 약속이고, 테스트는 소켓을 막은 채 실행합니다.
- 01~04 강의는 모두 이 그림 안에서 끝나므로 각 강의에는 물리 구조 그림을 다시 그리지 않습니다.

**그림 0-2. 논리 구조: 논문 → 강의 → 실험 함수**

```mermaid
flowchart LR
    P1["ML10·ML11<br/>일반화·확률 평가"] -->|"설명"| L1["01 일반화"]
    P2["ML01~ML04<br/>퍼셉트론·Ridge·Lasso·SVM"] -->|"설명"| L2["02 지도학습"]
    P3["ML05~ML07<br/>트리·랜덤 포레스트·부스팅"] -->|"설명"| L3["03 앙상블"]
    P4["ML08·ML09<br/>k-means·PCA"] -->|"설명"| L4["04 표현"]
    L1 -->|"실행"| R["ridge_lab"]
    L1 -->|"실행"| C["classification_lab"]
    L2 -->|"실행"| R
    L2 -->|"실행"| C
    L3 -->|"실행"| E["ensembles_lab"]
    L4 -->|"실행"| V["representation_lab"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class R,C,E,V proc
    class P1,P2,P3,P4 ext
```

| 구성 요소 | 하는 일 | 위치 |
| --- | --- | --- |
| `lab.py` | 실험 4개 실행, 오라클과 비교, 결과 JSON 출력. 실패하면 `FAIL` JSON과 종료 코드 1 | [labs/lab.py](../labs/lab.py) |
| `view.py` | JSON에서 점 경로(`observed.ridge_test_mse`)로 값만 골라 유효숫자 6자리로 출력 | [labs/view.py](../labs/view.py) |
| `env.sh` | `ml`(실행)·`mlv`(값 보기)·`mlpy`(함수 import 실험)와 `lab_up`·`lab_check`·`lab_down` | [labs/env.sh](../labs/env.sh) |
| `test_lab.py` | 손으로 푼 정답, 유한차분 기울기, 부호·번호 불변, 잘못된 입력 거부 38개 | [labs/test_lab.py](../labs/test_lab.py) |
| [papers.md](../papers.md) | 논문 11편의 원문 링크·읽을 부분·제공 범위 | 코스 루트 |

## 3. 동작 흐름

**그림 0-3a. 동작 흐름: ridge 실습의 입력 검사와 예측**

```mermaid
sequenceDiagram
    autonumber
    participant U as 학습자 셸
    participant M as lab.py main()
    participant X as ridge_lab()
    U->>M: --lab ridge --seed 17
    M->>M: 인자 범위 검사(seed 0~2^32-1, epochs 1~500 ...)
    M->>X: 실행
    X->>X: 픽스처로 표준화·학습·예측
```

예측이 끝나면 결과를 손으로 계산한 값과 대조합니다.

**그림 0-3b. 동작 흐름: 손계산 정답과 비교하고 결과 출력**

```mermaid
sequenceDiagram
    autonumber
    participant U as 학습자 셸
    participant M as lab.py main()
    participant X as ridge_lab()
    participant O as 오라클 check()
    participant V as view.py
    X->>O: 결과와 손계산 정답 비교
    alt 모두 일치
        O-->>M: 통과
        M-->>U: {"results":[{"lab":"ridge","result":"PASS",...}]}
    else 하나라도 다름
        O-->>M: LabError("oracle_failed_...")
        M-->>U: {"result":"FAIL","code":"..."} + 종료 코드 1
    end
    U->>V: JSON을 파이프로
    V-->>U: observed.ridge_test_mse = 4.08163
```

1. `main()`이 인자를 검사합니다. 범위를 벗어나면 학습을 시작하지 않고 `FAIL`을 냅니다.
2. 실험 함수가 코드 안 픽스처로 실제 학습을 합니다(닫힌 해, SGD, 부트스트랩, 고유분해, Lloyd 반복).
3. `check()`가 손계산 정답과 비교합니다. 파이썬 `assert`를 쓰지 않으므로 `python3 -O`에서도 검사가 꺼지지 않습니다.
4. 결과는 `expected`(정답)·`observed`(측정)·`scope`(이 실험이 증명하지 않는 것) 세 칸으로 나옵니다.

## 4. 기능 한눈에

| 실험 | 확인하는 질문 | 대표 명령 | 강의 |
| --- | --- | --- | --- |
| ridge | 정규화는 언제나 이득인가, 테스트 값이 전처리에 새면 무엇이 바뀌나 | `ml --lab ridge` | [01](01-generalization.md), [02](02-supervised.md) |
| classification | 정확도가 같으면 확률도 같은가, 기울기 식이 맞나 | `ml --lab classification --epochs 120` | [01](01-generalization.md), [02](02-supervised.md) |
| ensembles | 분할 기준은 어떻게 고르나, 배깅은 항상 좋아지나 | `ml --lab ensembles --trees 31` | [03](03-ensembles.md) |
| representation | PCA 축과 군집 번호가 바뀌어도 같은 답인가 | `ml --lab representation --iterations 50` | [04](04-representation.md) |
| 값 고르기 | 긴 JSON에서 필요한 숫자만 | `ml` 출력을 파이프로 `mlv observed.ridge_test_mse`에 넘김 | 전 강의 |
| 직접 실험 | `lab.py` 함수로 픽스처를 바꿔 보기 | `mlpy - <<'PY' ... PY` | 02~04 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　논문의 주장과 실험 조건 → 작은 실험으로 확인할 수 있는 범위

1. **Skydive에 요청** “이 실습에서 ‘논문의 주장과 실험 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 0-1. 준비 확인’입니다.
3. **결과 확인** **작은 실험으로 확인할 수 있는 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 이 코스의 실험이 네트워크·파일을 쓰지 않는다는 것을 출력에서 어떻게 확인하나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 환경 함수를 불러옵니다. 설치할 것은 없습니다.

```bash
source ai-models/ml-paper-lab/labs/env.sh
```

### LAB 0-1. 준비 확인

```bash
lab_up
```

예상 출력(파이썬 버전은 환경마다 다름):

<!-- lab: expect match=regex -->
```text
준비 완료: Python 3\.1[0-9]\.\d+
```

### LAB 0-2. 실험 4개 한 번에

```bash
ml --lab all | mlv --summary
```

예상 출력:

<!-- lab: expect -->
```text
ridge           PASS  seed=17
classification  PASS  seed=17
ensembles       PASS  seed=17
representation  PASS  seed=17
network_calls=0 file_writes=0 paper_scale_reproduction=false
```

`paper_scale_reproduction=false`는 원논문 규모·데이터·성능을 재현한 것이 아니라는 표시입니다.

예를 들어 분류 실험은 한쪽으로만 답하는 모델이 정말 95%를 맞혔는지도 검사합니다. 처음의 메일 예시에서 계산한 숫자와 일치하죠. 그러니 실험이 통과했다는 말만 듣고 스팸 필터의 성능까지 좋다고 결론 내릴 수는 없습니다.

### LAB 0-3. 단위 테스트

```bash
python3 -B -m unittest discover -s ai-models/ml-paper-lab/labs -p 'test_*.py' 2>&1 | tail -3
```

예상 출력:

<!-- lab: expect -->
```text
Ran 38 tests in <DUR>

OK
```

### LAB 0-4. 잘못된 입력은 학습 전에 거부

```bash
ml --lab nope; echo "exit=$?"
ml --lab representation --iterations 0; echo "exit=$?"
```

예상 출력:

<!-- lab: expect -->
```text
{"result": "FAIL", "code": "invalid_arguments"}
exit=1
{"result": "FAIL", "code": "invalid_iterations"}
exit=1
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 픽스처는 점 4~8개, 함수 입력 상한 128개 | 손으로 정답을 계산할 수 있어야 오라클이 됨 | 큰 데이터 실험은 `mlpy`로 따로 작성하고 결과를 이 코스의 `PASS`와 구분해 기록 |
| 1차원 Ridge·로지스틱, 2차원 PCA만 | 표준 라이브러리만으로 정확한 정답을 내기 위함 | 다변량 solver·SVM·Lasso·깊은 트리·GBM은 [커리큘럼](../curriculum.md)의 직접 구현(E) 과제 |
| `PASS`는 원논문 재현이 아님 | 데이터·규모·비교 대상이 다름 | 보고서에 "원논문 주장 / 이 실험의 측정 / 미실행"을 칸을 나눠 적음 |
| `elapsed_seconds`는 기기마다 다름 | 측정 시간이지 성능 기준이 아님 | 결과 비교는 `results`만. 강의 예상 출력은 시간 값을 쓰지 않음 |
| 실수 마지막 자리는 기기마다 다를 수 있음 | `exp`·`log` 구현 차이 | `mlv`가 유효숫자 6자리로 줄여 출력. 아주 작은 오차(`1e-11`)는 범위로 비교 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `ml: command not found` | `env.sh`를 불러오지 않음 | `source ai-models/ml-paper-lab/labs/env.sh` |
| `FAIL: python3 3.10 이상 필요` | 오래된 파이썬 | `python3 -V` (AL2023은 `sudo dnf install -y python3.11`) |
| `{"result": "FAIL", "code": "invalid_arguments"}` | 없는 실험 이름·형식이 틀린 인자 | `ml --help`로 실험 이름·인자 확인, 허용 범위는 [labs/README](../labs/README.md)의 인자 표 |
| `mlv`가 `(없음)` 출력 | JSON 경로 오타 | `ml` 출력을 `python3 -m json.tool`로 펼쳐 키 이름 확인 |
| `oracle_failed_...` | 코드를 고친 뒤 정답과 어긋남 | `python3 -B -m unittest discover -s ai-models/ml-paper-lab/labs -p 'test_*.py' -v` |

## 확인 문제

1. 이 코스의 실험이 네트워크·파일을 쓰지 않는다는 것을 출력에서 어떻게 확인하나요?
2. `check()`에 파이썬 `assert`를 쓰지 않는 이유는 무엇인가요?
3. `PASS`가 나왔을 때 "Random Forest 논문을 재현했다"고 쓰면 안 되는 이유를 한 줄로 쓰세요.

<details>
<summary>답</summary>

1. `mlv --summary` 마지막 줄의 `network_calls=0 file_writes=0`. 테스트는 소켓 생성을 막은 상태로 돌아갑니다.
2. `python3 -O`로 실행하면 `assert`가 통째로 사라져 검사 없이 `PASS`가 나올 수 있기 때문입니다.
3. 제공 코드는 깊이 1 트리(스텀프)를 부트스트랩으로 평균한 배깅이고, 특성 무작위 선택·깊은 트리·OOB 추정이 없으며 원논문 데이터도 쓰지 않기 때문입니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 일반화와 실험 설계 →](01-generalization.md)
