# 다이어그램 표준

[전체 지도](../STUDY_GUIDE.md) › [기술 글쓰기](README.md) › 다이어그램 표준

강의 그림의 원본은 Mermaid 코드로 작성합니다. 실행 결과는 `text` 블록에 둡니다.

## 강의 화면에서 읽는 법

본문에는 핵심 경로를 먼저 보여 줍니다. 화살표로 다른 경로를 넘겨 보고, 전체 연결은 **Mermaid 원본 보기**에서 확인할 수 있습니다.

- **점선 테두리**는 같은 곳에서 실행되는 요소나 서로 관련된 개념을 묶습니다.
- **연녹색 상자**에는 이름을 굵게 쓰고 역할이나 주소를 아래에 둡니다. 외부 요소는 흰색으로 구분합니다.
- **연결선**은 원문의 방향과 설명을 유지합니다. 긴 경로는 좁은 화면에서 위에서 아래로 읽습니다.

사이트는 강의의 구조도, 동작 흐름, 상태 변화에서 요약 그림을 자동으로 만듭니다. 지원하지 않는 문법은 원본만 표시합니다. Kafka의 주문 예시처럼 별도로 제작한 그림은 화면 폭에 맞는 SVG를 같은 서식으로 보여 줍니다.

## 그림을 나누는 기준

한 그림에서 한 가지 질문에 답합니다. 두 단계로 나눈 그림은 원래 번호에 a, b를 붙이고 각 단계에서 확인할 결과를 제목에 씁니다. 예를 들어 ‘그림 0-3a’는 UPDATE가 값을 바꾸는 과정, ‘그림 0-3b’는 커밋이 끝나는 과정을 보여 줍니다.

- **위치와 역할**을 구분합니다. 어디서 실행되는지 보여 준 뒤 어떤 요청을 주고받는지 설명합니다.
- **절차**는 먼저 끝나는 작업의 결과가 다음 작업의 입력이 되는 곳에서 나눕니다. 요청과 응답, 조건과 분기는 함께 둡니다.
- **비교**는 같은 기준으로 읽는 값끼리 나란히 둡니다. 질문이 바뀌면 표를 나누고 비교 대상 이름을 다시 적습니다.
- **결과**는 그림이나 표 바로 아래에서 설명합니다. 장애 사례라면 영향을 받는 대상과 계속 동작하는 대상을 구분합니다.

## 1. 쓰는 문법

| 그림 유형 | mermaid 문법 | 방향 | 강의 위치 |
| --- | --- | --- | --- |
| 물리 구조 | `flowchart TB` | 위→아래(바깥 경계 안에 중첩) | `## 2. 구조` |
| 논리 구조 | `flowchart LR` | 왼쪽→오른쪽(데이터·참조 방향) | `## 2. 구조` |
| 동작 흐름 | `sequenceDiagram` + `autonumber` | — | `## 3. 동작 흐름` |
| 상태 변화 | `stateDiagram-v2` | — | `## 3. 동작 흐름` |

- 데이터 모델이 핵심이면 `erDiagram`·`classDiagram`도 씁니다.
- [Material for MkDocs가 공식 지원](https://squidfunk.github.io/mkdocs-material/reference/diagrams/)하는 유형만 씁니다. `architecture-beta`(mermaid 베타), C4 문법, `pie`·`gantt`는 쓰지 않습니다.
- `graph`는 쓰지 않고 `flowchart`로, `TD`는 쓰지 않고 `TB`로 씁니다.

## 2. 물리 구조와 논리 구조

| 구분 | 노드가 답하는 질문 | 노드로 쓰는 것 | subgraph 뜻 |
| --- | --- | --- | --- |
| 물리 구조 | 어디서 실행되고 어디에 저장되나 | 호스트, VM, 컨테이너, 파드, 프로세스, 디스크 경로, 포트, 리전, 가용 영역, 서브넷 | 실행 위치 경계(중첩 가능) |
| 논리 구조 | 무엇이 무엇과 어떤 관계인가 | 객체, 자료구조, 계층, API 리소스, 데이터 모델 | 개념 묶음 |

- 물리 구조의 노드는 [C4 Deployment diagram](https://c4model.com/diagrams/deployment)의 deployment node(물리 서버·VM·컨테이너·실행 환경, 중첩 가능)와 같은 뜻입니다.
- 클라우드 그림은 클라우드 > 리전 > VPC > 가용 영역 > 서브넷 순서로 subgraph를 중첩합니다. 공식 아이콘 대신 라벨에 리소스 종류를 씁니다(`"EC2 인스턴스<br/>web-1"`).
- 한 그림에 둘을 섞어야 하면 물리 그림의 subgraph 안에 논리 요소를 넣고 캡션은 물리 구조로 씁니다.

## 3. 공통 규칙

1. **캡션**: 그림 바로 위에 한 줄 `**그림 3-1. 물리 구조: Kafka 3노드 배치**`. 번호는 `강의번호-순번`, 유형은 물리 구조·논리 구조·동작 흐름·상태 변화 넷 중 하나입니다.
2. **노드 ID**: 영문 대문자·숫자·밑줄(`B1`, `PG_PRIMARY`). 소문자 `end`와 `o`·`x`로 시작하는 ID는 [mermaid가 다르게 해석](https://mermaid.js.org/syntax/flowchart.html)하므로 쓰지 않습니다.
3. **라벨**: 항상 큰따옴표(`B1["브로커 1<br/>:9092"]`). 용어는 [용어 표준](terminology.md) 통일안, 주소·포트·경로는 `<br/>` 다음 줄.
4. **선**: 실선 `-->`은 요청·데이터 경로, 점선 `-.->`은 비동기·복제·제어 경로입니다. 모든 선에 동사나 프로토콜 라벨을 답니다. 양방향 화살표는 쓰지 않고 선 두 개로 나눕니다([C4 표기 권장](https://c4model.com/diagrams/notation)).
5. **색**: 4절의 `classDef` 네 개만 씁니다. 저장소는 원통 `[( )]`, 외부는 점선 테두리를 함께 써서 색을 구분하기 어려워도 읽히게 합니다. 다른 의미를 쓰면 그림 아래에 한 줄 범례를 답니다.
6. **크기**: 노드 15개, 선 20개 이하. 넘으면 그림을 나눕니다.
7. **시퀀스**: `autonumber`를 켜고 참여자는 `participant 짧은ID as 역할 (구체 이름)`으로 씁니다. 분기는 `alt`/`else`, 설명은 `Note over`.
8. **상태**: 상태 ID는 영문 대문자로 두고 한글 이름은 `state "생성 중" as CREATING`으로 붙입니다.

## 4. 공통 범례

**그림 0-1. 논리 구조: 공통 범례**

```mermaid
flowchart LR
    P["실행 주체<br/>프로세스·서비스"]
    S[("저장<br/>디스크·DB·버킷")]
    C["제어·관리<br/>컨트롤러·컨트롤 플레인"]
    E["외부<br/>클라이언트·사용자"]
    E -->|"요청·데이터 (실선)"| P
    P -->|"쓰기"| S
    C -.->|"제어·복제·비동기 (점선)"| P
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P proc
    class S store
    class C ctrl
    class E ext
```

그림마다 아래 네 줄을 끝에 붙여 넣고 `class` 줄만 바꿉니다. 글자색(`color:`)을 같이 지정해 다크 모드에서도 읽힙니다.

```text
classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
```

## 5. 템플릿

**그림 0-2. 물리 구조: 브로커 2대 배치(예시)**

```mermaid
flowchart TB
    CLIENT["클라이언트"]
    subgraph HOST1["호스트 kafka-1 (컨테이너)"]
        B1["브로커 1<br/>:9092"]
        D1[("로그 디렉터리<br/>/var/lib/kafka")]
    end
    subgraph HOST2["호스트 kafka-2 (컨테이너)"]
        B2["브로커 2<br/>:9092"]
        D2[("로그 디렉터리<br/>/var/lib/kafka")]
    end
    CLIENT -->|"TCP 9092 쓰기"| B1
    B1 -->|"append"| D1
    B2 -.->|"복제 Fetch"| B1
    B2 -->|"append"| D2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class B1,B2 proc
    class D1,D2 store
    class CLIENT ext
```

**그림 0-3. 논리 구조: 토픽과 파티션(예시)**

```mermaid
flowchart LR
    TOPIC["토픽 orders"] -->|"1:N 나눔"| PART["파티션 0..2"]
    PART -->|"1:N 가짐"| REP["복제본<br/>리더 1 + 팔로워 2"]
    PART -->|"순서대로 쌓임"| SEG[("세그먼트 파일")]
    GROUP["소비자 그룹"] -.->|"오프셋 커밋"| PART
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SEG store
```

**그림 0-4. 동작 흐름: acks=all 쓰기(예시)**

```mermaid
sequenceDiagram
    autonumber
    participant P as 생산자
    participant L as 브로커 1 (리더)
    participant F as 브로커 2 (팔로워)
    P->>L: 쓰기 요청 (acks=all)
    F->>L: Fetch
    L-->>F: 새 레코드
    Note over L,F: ISR 전원이 받으면 HW 이동
    alt ISR 충족
        L-->>P: 성공
    else ISR 부족
        L-->>P: NOT_ENOUGH_REPLICAS
    end
```

**그림 0-5. 상태 변화: 볼륨 수명(예시)**

```mermaid
stateDiagram-v2
    state "생성 중" as CREATING
    state "사용 가능" as AVAILABLE
    state "오류" as ERROR
    state "삭제 중" as DELETING
    [*] --> CREATING: 요청 접수
    CREATING --> AVAILABLE: 할당 완료
    CREATING --> ERROR: 할당 실패
    AVAILABLE --> DELETING: 삭제 요청
    ERROR --> DELETING: 정리
    DELETING --> [*]
```

## 6. 검사

`python3 scripts/content_lint.py --diagrams`가 캡션 없는 그림, `graph`·`TD`, 따옴표 없는 라벨, 화살표가 있는 ASCII 그림 후보를 경고합니다.
