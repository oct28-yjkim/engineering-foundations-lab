# Nitro Enclaves 03. 이미지 파일을 만들면 프로그램도 실행될까요?

[← 2강](02-resources.md) · [12강 학습 순서](../README.md) · [4강 →](04-vsock.md)

저장소에 `bookshop.eif`가 생겼는데 주문을 받을 프로그램이 없습니다. 파일을 만든 곳과 프로그램을 실행할 곳을 구분해 봅시다.

이미지는 실행에 필요한 파일의 묶음입니다. **빌드하면 이미지가 생기고, 실행하면 메모리에서 동작하는 가상 머신이 생깁니다.** 종료해도 부모 디스크에 저장한 이미지 파일은 남습니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/getting-started.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 이미지 | 서점 앱과 실행 환경의 묶음 | 새 실행 환경을 만드는 데 사용하는 파일 모음 |
| 엔클레이브 이미지 파일 | bookshop.eif | Linux 커널과 앱을 담은 엔클레이브 시작 파일 |
| Nitro CLI | 부모의 관리 도구 | 이미지 생성과 실행 상태 관리를 위한 명령줄 도구 |

## 2. 구조

**그림 03-1. 물리 구조: 파일과 실행 메모리의 위치**

```mermaid
flowchart TB
    D["빌드 환경 · Docker 이미지"] --> F["부모 디스크 · EIF"]
    F -->|시작| E["분리된 메모리 · 실행 중인 앱"]
```

**그림 03-2. 논리 구조: 종료 후 다시 쓸 수 있는 것**

```mermaid
flowchart TB
    A["빌드 전"] -->|빌드| B["이미지 준비"]
    B -->|시작| C["실행 중"]
    C -->|종료| B
```

## 3. 동작 흐름

**그림 03-3. 동작 흐름: 동일한 이미지로 다시 시작**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant C as Nitro CLI
    participant E as 실행 환경
    O->>C: 이미지 빌드
    C-->>O: EIF와 측정값
    O->>C: 시작 요청
    C->>E: 자원 배정과 부팅
    E-->>O: 상태 조회로 실행 확인
```

부모에서 파일을 확인한 뒤 시작을 요청합니다. 실행 ID는 이 실행 건을 식별합니다. 같은 파일로 다시 시작해도 이전 요청의 메모리나 연결을 이어받지 않습니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 이미지 빌드 | `nitro-cli build-enclave` | Docker 이미지에서 EIF 생성 |
| 파일 조사 | `nitro-cli describe-eif` | 실행 전 측정값 확인 |
| 시작과 목록 | `run-enclave`, `describe-enclaves` | 실행 ID와 상태 확인 |
| 종료 | `terminate-enclave` | 자신의 실행 ID만 지정 |

실제 명령을 따라갈 때는 [Hello Enclaves 선택 실습](../environment.md#hello)에서 빌드와 시작을 분리합니다. 이미지에는 비밀을 넣지 않습니다. [EIF 내용과 비밀 전달](https://docs.aws.amazon.com/enclaves/latest/user/connect-enclave-kms.html)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　빌드·시작·종료 시점 → 파일과 실행 인스턴스의 수명

1. **Skydive에 요청** “이 실습에서 ‘빌드·시작·종료 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 03-1. 빌드, 시작, 종료 후 남는 것을 구별합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `run => invalid`인지 확인하세요. “**파일과 실행 인스턴스의 수명**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 파일은 어떤 명령으로 조사할까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03-1. 빌드, 시작, 종료 후 남는 것을 구별합니다

첫 줄은 파일도 없는 상태에서 시작합니다. 마지막 줄은 정상 종료한 시점입니다. 두 줄의 차이를 읽어 보세요.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 03
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
run => invalid
build => ready
build run => running
build run terminate => ready
```

`invalid`는 실습 순서가 맞지 않는다는 뜻입니다. `ready`는 부모에 파일만 있다는 뜻이고 `running`은 앱을 시작한 상태입니다. 이 세 단어는 로컬 모형에서 정한 상태입니다.

</details>

### LAB 03-2. 실행을 한 번 더 붙이기

마지막 줄 끝에 `run`을 덧붙이면 어느 상태일까요? `running`입니다. 이 전환은 [단위 테스트](../labs/test_shop.py)의 `test_lifecycle`에서도 검사합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| EIF가 부모에 있음 | 파일에 들어간 데이터는 읽힐 수 있음 | 비밀은 빌드 후 승인된 실행에 전달 |
| 디버그 모드 | 콘솔 출력이 부모에 보임 | 가상 데이터만 사용 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 이미지는 있지만 실행 목록이 비어 있음 | 빌드만 끝났거나 앱 종료 | 실행 명령과 앱 종료 상태 대조 |
| 파일을 바꿨는데 예전 규정 사용 | 실행 중인 이전 버전 | 실행 ID와 배포 측정값 비교 |

## 확인 문제

<details markdown="1">
<summary>파일은 어떤 명령으로 조사할까요?</summary>

describe-eif를 사용합니다.

</details>

<details markdown="1">
<summary>엔클레이브 안에 SSH로 들어가나요?</summary>

SSH를 지원하지 않습니다. 상태와 제한된 출력으로 확인합니다.

</details>

<details markdown="1">
<summary>데이터베이스 비밀번호를 이미지에 넣어도 될까요?</summary>

부모가 파일을 볼 수 있으므로 이미지 밖에서 관리합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [인터넷이 없는 곳에 주문을 어떻게 보낼까요? →](04-vsock.md)
