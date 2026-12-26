# 12. TTS로 읽은 ‘세 건’을 왜 ‘색깔’로 받아썼을까요?

[← 11강](11-stt.md) · [과정 안내](../README.md) · [검증 기록 →](../labs/validation.md)

“배송비 테스트 세 건을 모두 통과했습니다.” 이 문장을 보통 속도와 빠른 속도로 합성했습니다. 두 음성을 같은 인식기에 넣었더니 ‘세 건’이 각각 ‘색건’과 ‘색깔’로 바뀌었습니다. 사람에게도 그렇게 들릴까요?

**TTS**는 글을 소리로 바꾸는 기술입니다. 이번에는 테스트가 만든 답변을 직접 듣고, 소리의 길이와 기계가 다시 받아쓴 문장을 함께 비교합니다. [두 음성부터 들어 보세요.](#실습-설명과-실행-결과)

[용어 사전](../glossary.md) · [Supertonic 사용법](https://pypi.org/project/supertonic/) · [모델 설명과 기본 음색](https://huggingface.co/Supertone/supertonic-3) · [모델 이용 조건](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| TTS | 테스트 결과 읽어 주기 | Text-to-Speech. 문장을 입력받아 음성 신호를 만듭니다. |
| 음색 | 두 답변 모두 M1 | 합성에 사용할 목소리의 특성입니다. |
| 샘플링 주파수 | 44,100 Hz | 1초 동안 채널 하나에 기록하는 소리의 표본 수입니다. |
| 재인식 | 합성한 말을 다시 받아쓰기 | 합성한 WAV를 STT에 넣고 출력 문장을 살펴보는 검사입니다. |

## 2. 구조

**그림 12-1. 물리 구조: CPU로 음성을 만들어 파일에 쓰기**

```mermaid
flowchart TB
    A["임시 예제의 테스트 결과"] --> B["응답 문장"]
    B --> C["CPU의 Supertonic 3"]
    D["기본 음색 M1"] --> C
    C --> E["모노 WAV 파일"]
```

질문은 F1, 답변은 M1으로 합성해 말하는 쪽을 구분했습니다. 답변 두 파일은 같은 음색·문장·합성 단계 수를 사용했습니다. 모델에 준 속도 값만 1.00과 1.20으로 바꿨습니다.

**그림 12-2. 논리 구조: 테스트 판정과 듣기 평가 분리**

```mermaid
flowchart LR
    A["세 건의 실제 판정"] --> B["답변 문장"]
    B --> C["보통 속도"]
    B --> D["빠른 속도"]
    C --> E["듣기와 재인식"]
    D --> E
```

`verified` 상태와 검사 수를 먼저 확인합니다. 합성 음성이 얼마나 또렷한지와 실제 프로그램이 테스트를 통과했는지는 서로 다른 질문입니다.

## 3. 동작 흐름

**그림 12-3. 동작 흐름: 음성으로 묻고 답변 듣기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 사용자
    participant B as 음성 인식기
    participant C as 실행기
    participant D as 음성 합성기
    A->>B: 배송비 테스트 결과 질문
    B-->>C: 받아쓴 문장
    C->>C: 허용 요청 확인과 테스트 실행
    C->>D: 검증된 답변 문장
    D-->>A: WAV 파일
```

[11강](11-stt.md)에서 받아쓴 문장이 허용된 요청과 일치하면 [10강의 행동 정책](10-capstone.md)이 임시 프로젝트에서 배송 조건을 고칩니다. 테스트 세 건을 모두 통과할 때만 성공 문장을 읽습니다. 다른 요청이 들어오면 “다시 말씀해 주세요.”라고 답합니다.

## 4. 기능 한눈에

| 명령 | 하는 일 |
| --- | --- |
| `check-tts` | 함께 제공한 WAV 두 개의 길이를 실제 프레임 수로 계산합니다. |
| `check-echo` | 저장한 재인식 문장과 원래 답변의 차이를 글자 단위로 계산합니다. |
| `tts` | 답변을 새 WAV로 저장합니다. `--text`를 주면 지정한 문장을 읽습니다. |
| `talk` | 입력 WAV를 새로 받아쓰고, 정해진 테스트 결과를 새 음성으로 저장합니다. |

[합성 함수](../labs/speech.py)의 핵심은 아래와 같습니다. `speed`는 음성을 만들 때 주는 값입니다. 재생기의 배속을 바꾸는 실험과 구분하세요.

```python
style = tts.get_voice_style(voice_name="M1")
samples, _ = tts.synthesize(text, voice_style=style, lang="ko",
                            total_steps=8, speed=speed)
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　읽어 줄 답변의 길이와 발음 → 시간 절감과 의미 전달 오류

1. **Skydive에 요청** “이 실습에서 ‘읽어 줄 답변의 길이와 발음’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 12-1. 답변이 몇 초 짧아졌는지 계산하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `answer.wav speed=1.00 seconds=3.622`인지 확인하세요. “**시간 절감과 의미 전달 오류**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 기계가 ‘색깔’이라고 적으면 음성도 반드시 그렇게 들릴까요?

실행기 계획 · 출력 대조 2 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 두 음성 비교하기](#실습-설명과-실행-결과) · [실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-12) · [실행한 코드](../labs/speech.py) · [음성 생성 기록](../labs/audio/record.json)

### LAB 12-1. 답변이 몇 초 짧아졌는지 계산하기

파일에 저장된 프레임 수를 초당 프레임 수로 나누면 재생 시간이 나옵니다. 보통 속도 파일에는 159,744프레임, 빠른 속도 파일에는 132,096프레임이 저장됐습니다. 두 파일 모두 44,100 Hz 모노입니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-tts
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
answer.wav speed=1.00 seconds=3.622
fast.wav speed=1.20 seconds=2.995
shorter=0.627s (17.3%)
```

속도 입력을 20% 높였을 때, 이 문장의 실제 파일 길이는 약 17.3% 줄었습니다. 두 길이의 차이 0.627초를 원래 길이 3.622초로 나눈 값입니다.

### LAB 12-2. 모델이 숫자를 어떻게 받아썼는지 확인하기

먼저 두 음성을 듣고 테스트가 몇 건으로 들렸는지 적어 두세요. 아래 명령은 같은 Whisper base로 받아 둔 결과를 채점합니다. 새 모델을 불러오지 않습니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-echo
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
answer.wav
reference=배송비 테스트 세 건을 모두 통과했습니다.
transcript=배송비 테스트 색건을 모두 통과했습니다.
exact=False normalized=False
edits=1 chars=17 CER=5.9%
fast.wav
reference=배송비 테스트 세 건을 모두 통과했습니다.
transcript=배송비 테스트 색깔을 모두 통과했습니다.
exact=False normalized=False
edits=2 chars=17 CER=11.8%
```

공백과 문장부호를 빼면 답변은 17글자입니다. 첫 파일은 한 글자, 두 번째 파일은 두 글자가 달랐습니다. 음성 합성기와 인식기를 연달아 거쳤기 때문에 이 결과만으로 어느 쪽에서 오류가 생겼다고 단정할 수 없습니다.

### 선택 실습 · 내 PC에서 새 음성 만들기

[11강의 설치 단계](11-stt.md#5-lab)에서 안내한 [음성 패키지](../labs/requirements-speech.txt)를 설치한 후 실행합니다. 처음에는 Supertonic 3 모델을 내려받습니다. 출력 파일은 현재 폴더에 생깁니다. 파일이 이미 있으면 새 이름을 지정하세요.

<!-- lab: skip reason="선택 실습, 로컬 TTS 모델과 빈 출력 경로 필요" -->
```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py tts --speed 1.00 --output normal.wav
python3 -B ai-agents/llm-agent-engineering/labs/speech.py tts --speed 1.20 --output speedy.wav
```

이제 입력 음성부터 답변 음성까지 한 번에 실행합니다. 첫 명령은 입력을 받아써서 답변을 합성하고, 두 번째 명령은 새로 만든 답변을 다시 받아씁니다.

<!-- lab: skip reason="선택 실습, STT와 TTS 모델 및 빈 출력 경로 필요" -->
```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py talk --output talk-test.wav
python3 -B ai-agents/llm-agent-engineering/labs/speech.py stt --input talk-test.wav --reference "배송비 테스트 세 건을 모두 통과했습니다."
```

‘세 건’을 ‘세 가지 항목’으로 바꾸려면 `tts --text "배송비 테스트 세 가지 항목을 모두 통과했습니다." --output alternate.wav`를 사용합니다. 직접 들은 문장, 받아쓴 문장, 실제 검사 건수를 나란히 적어 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 문장, 두 속도 | 발음, 문장 길이, 음색에 따라 결과가 달라집니다. | 다른 문장과 청취자도 포함해 비교합니다. |
| 다시 받아쓴 결과 | 인식기의 오류도 반영됩니다. | 사람이 들은 결과를 별도로 기록합니다. |
| 중요한 숫자 | 비슷한 소리로 바뀌면 의미가 달라집니다. | 화면에도 `3/3`과 원래 문장을 남깁니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 새 음성 파일이 안 생김 | 이미 같은 이름이 있거나 `check-tts`만 실행했습니다. | `tts --output new-reply.wav`처럼 빈 경로를 씁니다. |
| 재질문 음성이 나옴 | 입력이 허용 문장과 다릅니다. | `talk`가 출력한 `heard`를 11강의 원문과 대조합니다. |
| 길이가 예제와 다름 | 모델 버전, 속도, 음색 등이 다릅니다. | 먼저 동봉한 WAV로 길이 계산부터 대조합니다. |

## 확인 문제

<details>
<summary>기계가 ‘색깔’이라고 적으면 음성도 반드시 그렇게 들릴까요?</summary>
<p>인식 모델이 잘못 추정했을 수도 있습니다. 음성을 직접 듣고 원래 문장과 함께 평가해야 합니다.</p>
</details>

<details>
<summary>답변이 짧아진 만큼 추론 시간도 줄었을까요?</summary>
<p>측정한 값은 파일 재생 시간입니다. 추론 시간은 합성 전후 시각을 따로 재야 합니다.</p>
</details>

<details>
<summary>실제 검사 세 건의 성공은 무엇으로 확인하나요?</summary>
<p>실행기가 보관한 전체 테스트 결과와 verified 상태로 확인합니다. 다시 받아쓴 문장은 청취 품질 검사에 씁니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>두 속도의 음성과 인식 결과</summary>

**같은 답변을 보통 속도와 빠른 속도로 들어 보세요.** 두 파일의 원문은 “배송비 테스트 세 건을 모두 통과했습니다.”입니다. ‘세 건’이 또렷하게 들리는지 먼저 확인합니다.

**① 보통 속도 · 1.00 · 3.622초**

<audio controls preload="none" style="width:100%;max-width:32rem" aria-label="배송비 테스트 결과 보통 속도" src="../../labs/audio/answer.wav"></audio>

[보통 속도 WAV](../labs/audio/answer.wav) · 기계가 다시 받아쓴 표현은 **‘색건’**입니다.

**② 빠른 속도 · 1.20 · 2.995초**

<audio controls preload="none" style="width:100%;max-width:32rem" aria-label="배송비 테스트 결과 빠른 속도" src="../../labs/audio/fast.wav"></audio>

[빠른 속도 WAV](../labs/audio/fast.wav) · 기계가 다시 받아쓴 표현은 **‘색깔’**입니다.

**질문부터 답변까지 직접 실행한 결과**에서 `heard`는 STT가 받아쓴 말이고 `reply`는 테스트 결과로 만든 문장입니다.

```text
heard=배송비 테스트 결과를 알려주세요.
reply=배송비 테스트 세 건을 모두 통과했습니다.
talk-test.wav speed=1.00 seconds=3.622
```

빠른 파일은 0.627초 짧아졌고, 다시 받아쓸 때 달라진 글자는 1개에서 2개로 늘었습니다. 실제 검사 결과는 **3건 중 3건 통과**입니다. 이 사례에서는 숫자가 중요하므로 화면에도 원문과 검사 건수를 함께 표시하는 편이 좋습니다.

**모델 설치 없이 결과 확인하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-tts
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-echo
```

</details>

[실행 명령으로 돌아가기](#5-lab) · [입력 음성 듣기](11-stt.md#실습-설명과-실행-결과) · [검증 기록](../labs/validation.md)

---

[← 11강](11-stt.md) · [과정 안내](../README.md) · [검증 기록 →](../labs/validation.md)
