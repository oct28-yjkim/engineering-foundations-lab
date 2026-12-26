# 11. STT로 “배송비 테스트 결과를 알려 주세요”를 받아쓸 수 있을까요?

[← 10강](10-capstone.md) · [과정 안내](../README.md) · [12강 →](12-tts.md)

코딩 에이전트에 “배송비 테스트 결과를 알려 주세요”라고 말했습니다. 화면에는 “배송비 테스트 결과를 알려주세요.”라고 표시됩니다. 띄어쓰기가 하나 달라졌는데도 같은 요청으로 받아들여도 될까요?

음성을 글로 바꾸는 **STT**를 사용해 요청을 받아쓰고, 인식한 문장과 원문을 비교합니다. 글자가 얼마나 달라졌는지와 에이전트가 어떤 동작을 허용할지는 따로 판단합니다.

[용어 사전](../glossary.md) · [Whisper 모델 설명](https://github.com/openai/whisper) · [faster-whisper 사용법](https://github.com/SYSTRAN/faster-whisper#usage) · [실행 결과 바로 듣기](#실습-설명과-실행-결과)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| STT | 음성 질문을 자막으로 표시 | Speech-to-Text. 음성 신호에서 발화 내용을 글로 추정합니다. ASR이라고도 합니다. |
| 전사문 | 배송비 테스트 결과를 알려주세요. | 음성에서 읽어 낸 문자열입니다. |
| 정규화 | 띄어쓰기 차이를 허용 | 비교하기 전에 두 문자열에 같은 변환 규칙을 적용합니다. |
| 문자 오류율 | 한 글자 차이를 전체 글자 수로 나눔 | CER. 삽입·삭제·치환의 최소 횟수를 기준 문자의 개수로 나눈 값입니다. |

## 2. 구조

**그림 11-1. 물리 구조: 로컬에서 처리하는 한국어 음성**

```mermaid
flowchart TB
    A["request.wav"] --> B["오디오 디코더"]
    B --> C["CPU에서 실행한 Whisper base"]
    D["로컬 모델 파일"] --> C
    C --> E["전사문"]
```

예제는 Supertonic 3의 기본 음색 F1로 만든 3.065초짜리 합성 음성입니다. [입력 WAV](../labs/audio/request.wav)는 44,100 Hz 모노입니다. 디코더가 모델에 맞게 오디오를 읽어 들인 뒤 Whisper가 발화 내용을 추정합니다. 모델을 내려받은 후에는 오디오를 외부 서비스에 보내지 않고 로컬에서 처리합니다.

**그림 11-2. 논리 구조: 인식 점수와 실행 허용 분리**

```mermaid
flowchart LR
    A["전사문"] --> B["기준 문장과 비교"]
    A --> C["허용한 요청인지 확인"]
    B --> D["문자 오류율"]
    C --> E["배송비 예제 또는 재질문"]
```

## 3. 동작 흐름

**그림 11-3. 동작 흐름: 녹음 하나에서 텍스트 얻기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 실행기
    participant B as 인식 모델
    participant C as 비교 함수
    A->>B: 한국어 음성 파일 전달
    B-->>A: 구간별 전사 결과
    A->>A: 순서대로 이어 붙이기
    A->>C: 원문과 전사문 입력
    C-->>A: 원문 일치 여부와 정규화 결과
```

[faster-whisper](https://github.com/SYSTRAN/faster-whisper#usage)는 전사 구간을 순서대로 꺼내는 방식입니다. `transcribe`가 반환한 `segments`를 끝까지 읽어야 전체 문장이 완성됩니다. 아래는 [실제 코드](../labs/speech.py)에서 모델 호출 부분만 꺼낸 예입니다.

```python
segments, _ = model.transcribe(str(path), language="ko", beam_size=5,
                               condition_on_previous_text=False)
text = "".join(s.text for s in segments).strip()
```

## 4. 기능 한눈에

| 명령 | 입력과 결과 |
| --- | --- |
| `check-stt` | 저장한 WAV의 길이를 재고, [실제 전사 기록](../labs/audio/record.json)으로 문자 오류율을 다시 계산합니다. |
| `stt` | Whisper 모델로 WAV를 새로 인식합니다. |
| `report` | 저장한 전사문으로 [10강 정책](10-capstone.md)을 호출하고 테스트 결과를 문장으로 만듭니다. |
| `stt --input 파일 --reference 문장` | 직접 준비한 짧은 음성과 정답 문장을 비교합니다. |

이 실습에서는 한글을 NFC 형식으로 통일하고 공백, 마침표, 물음표, 느낌표, 쉼표를 지웁니다. “알려 주세요”와 “알려주세요”는 같아지지만 “배송비”와 “배송지”는 다릅니다. 숫자, 부정어, 파일명에 필요한 기호까지 지우는 규칙으로 확대하면 위험합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　저장한 음성 인식 결과 → 핵심 단어가 바뀌어 실패한 사례

1. **Skydive에 요청** “이 실습에서 ‘저장한 음성 인식 결과’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 11-1. 저장된 인식 결과 채점하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `request.wav seconds=3.065`인지 확인하세요. “**핵심 단어가 바뀌어 실패한 사례**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 받아쓴 문장의 글자 수를 분모로 쓰나요?

실행기 계획 · 출력 대조 2 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 음성과 실행 결과 비교하기](#실습-설명과-실행-결과) · [실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-11) · [speech.py](../labs/speech.py)

### LAB 11-1. 저장된 인식 결과 채점하기

블로그에서는 하단 재생 버튼만 누르면 됩니다. 직접 계산하려면 저장소 최상위에서 다음 명령을 실행하세요. Python 표준 라이브러리만 사용합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-stt
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
request.wav seconds=3.065
reference=배송비 테스트 결과를 알려 주세요.
transcript=배송비 테스트 결과를 알려주세요.
exact=False normalized=True
edits=0 chars=14 CER=0.0%
```

정규화 후 14글자에서 필요한 편집은 0회입니다. 띄어쓰기까지 채점하려면 정규화 전의 `exact=False`도 함께 봅니다.

### LAB 11-2. 비슷한 말이 들어와도 임의의 명령을 실행하지 않기

저장한 요청과 “주문을 취소해 주세요.”를 차례로 넣습니다. 첫 요청은 임시 폴더의 배송비 실습을 실행하고, 두 번째는 재질문합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/speech.py report
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
reply=배송비 테스트 세 건을 모두 통과했습니다.
other=다시 말씀해 주세요.
```

`answer`는 허용 문장과 정규화한 결과가 정확히 일치할 때만 고정된 실습을 호출합니다. 전사문을 셸 명령, 파일 경로, 승인 값으로 넘기지 않습니다.

### 선택 실습 · 내 컴퓨터에서 다시 받아쓰기

별도의 Python 3.12 가상환경을 권장합니다. 가상환경을 활성화한 뒤 아래 두 명령을 실행합니다. 첫 명령은 12강에 필요한 TTS 라이브러리도 함께 설치합니다. 첫 모델 실행에는 네트워크와 모델 저장 공간이 필요합니다.

<!-- lab: skip reason="선택 실습, 음성 패키지와 모델 다운로드 필요" -->
```bash
python3 -m pip install -r ai-agents/llm-agent-engineering/labs/requirements-speech.txt
python3 -B ai-agents/llm-agent-engineering/labs/speech.py stt
```

[다국어 Whisper base](https://huggingface.co/Systran/faster-whisper-base)를 CPU에서 `int8`로 실행합니다. 직접 준비한 WAV는 `stt --input my.wav`로 바꿔 넣으세요. `--reference`를 생략하면 본인 파일은 받아쓴 문장만 출력합니다. 전사문이 바뀌면 글자 단위로 먼저 차이를 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 합성 질문 한 문장 | 방언·잡음·마이크 거리의 영향을 평가하기 어렵습니다. | 본인이 녹음한 같은 요청도 따로 비교합니다. |
| 정규화한 글자만 채점 | 띄어쓰기 오류가 점수에서 빠집니다. | 원문 일치 여부를 함께 남깁니다. |
| 한 가지 요청만 허용 | 오인식된 변경 명령이 실행되는 일을 막습니다. | 낯선 요청은 되묻고 편집 권한은 별도로 관리합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `check-stt`가 늘 같은 문장을 출력 | 저장한 결과를 다시 채점했습니다. | 새 인식에는 `stt`를 사용합니다. |
| `metadata_errors` 인자 오류 | 실습에서 PyAV 19와 faster-whisper 1.2.1 조합으로 재현됐습니다. | 새 가상환경에서 [검증한 버전](../labs/requirements-speech.txt)을 설치합니다. |
| `exact=False`인데 오류율은 0% | 공백이나 문장부호가 달라졌습니다. | 정규화 전 두 줄을 나란히 읽습니다. |

## 확인 문제

<details>
<summary>받아쓴 문장의 글자 수를 분모로 쓰나요?</summary>
<p>이 실습은 정규화한 기준 문장의 글자 수를 씁니다. 기준 문장이 비면 점수를 계산할 수 없습니다.</p>
</details>

<details>
<summary>문자 하나만 틀리면 요청을 실행해도 될까요?</summary>
<p>배송비와 배송지는 한 글자 차이로 다른 작업입니다. 이 예제는 허용된 문장만 실행합니다.</p>
</details>

<details>
<summary>실제 사용자의 녹음이 공개됐나요?</summary>
<p>기본 음색으로 합성한 예제입니다. 개인 녹음이나 복제한 목소리는 쓰지 않았습니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>질문 음성과 인식 결과</summary>

**먼저 질문을 듣고 ‘알려 주세요’ 부분을 비교해 보세요.** 아래 음성은 모델이 실제로 받아쓴 입력입니다.

<audio controls preload="none" style="width:100%;max-width:32rem" aria-label="배송비 테스트 결과를 묻는 합성 음성" src="../../labs/audio/request.wav"></audio>

[질문 WAV 열기](../labs/audio/request.wav) · [직접 실행할 명령](#5-lab)

```text
원문    배송비 테스트 결과를 알려 주세요.
인식    배송비 테스트 결과를 알려주세요.
```

**원문과 다른 부분은 공백 하나입니다.** 실제 실행에서는 공백을 제외한 14글자가 모두 일치했습니다. 같은 음성으로 다시 실험할 때는 `stt`를, 저장된 기록을 검산할 때는 `check-stt`를 사용합니다.

```text
exact=False normalized=True
edits=0 chars=14 CER=0.0%
reply=배송비 테스트 세 건을 모두 통과했습니다.
```

**모델 설치 없이 결과 확인하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/speech.py check-stt
python3 -B ai-agents/llm-agent-engineering/labs/speech.py report
```

</details>

[12강](12-tts.md)에서는 마지막 줄을 두 가지 속도로 읽고, 그 소리를 다시 글로 옮겨 봅니다.

---

[← 10강](10-capstone.md) · [과정 안내](../README.md) · [12강 →](12-tts.md)
