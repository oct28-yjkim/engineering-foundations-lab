# 08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?

[← 07강](07-distributed.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://api.qdrant.tech/v-1-19-x/api-reference/distributed/update-collection-cluster)

대형 고객에게 1,000개, 소형 고객에게 100개의 포인트가 있습니다. 두 고객에게 사본을 두 벌씩 배정한 뒤 네 번째 피어를 추가합니다. 실제 사본 총수는 이동·복제·원복 순서로 4, 5, 4가 됩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 샤드 키 | 고객별 이름표 | 이 실험에서는 vip와 small이 각각 논리 샤드 하나를 선택합니다. |
| 사본 이동 | 보관 장소 변경 | 완료 후 원본 위치가 비고 도착지에 같은 샤드가 남습니다. |
| 최적화 작업 | 뒤에서 만드는 검색 구조 | 입력된 포인트가 검색 인덱스에 반영되는 과정입니다. 완료 응답과 구별합니다. |

## 2. 구조

**그림 8-1. 물리 구조: q1 · q2 · q3의 연결 관계**

```mermaid
flowchart LR
    A["실험 앱"]
    B["q1 · q2 · q3"]
    C["기존 vip 사본"]
    D["새 피어 q4"]
    A --> B
    B --> C
    B --> D
```

**그림 8-2. 논리 구조: 같은 2사본 설정**

```mermaid
flowchart LR
    A["같은 2사본 설정"]
    B["vip 1000포인트"]
    C["small 100포인트"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: vip 사본 이동 요청**

```mermaid
sequenceDiagram
    participant A as 실험 앱
    participant B as 기존 피어들
    participant C as q4
    A->>B: vip 사본 이동 요청
    B->>C: 전송 시작
    A->>B: q2를 통해 ID 7을 버전 2로 갱신
    C-->>A: 전송 종료와 Active 확인
```

먼저 세 피어의 local_shards만 수집합니다. 새 피어를 추가했을 때 기존 집합이 그대로인지 봅니다. vip를 보유한 피어 중 하나를 실제 응답에서 찾아 q4로 옮깁니다. 이동 요청 직후 갱신하고, 복제 요청으로 원래 위치에 한 벌을 추가한 뒤 q4의 추가 사본만 제거합니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 샤드 키 생성 | `PUT /collections/shops/shards` |
| 피어별 사본과 전송 | `GET /collections/shops/cluster` |
| 이동·복제 | `POST /collections/shops/cluster` |
| 정확한 개수 | `POST /collections/shops/points/count` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　새 피어가 참여한 시점 → 피어 수와 실제 이동한 샤드 수

1. **Skydive에 요청** “이 실습에서 ‘새 피어가 참여한 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **피어 수와 실제 이동한 샤드 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 사본이 같으면 디스크도 같나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../../databases/shared/db-practice/lesson_qd.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py qd
```

### LAB 8-1. 두 고객의 위치

각 고객의 샤드 한 개와 사본 두 개를 만듭니다. (키, 샤드 번호, 피어 번호)를 중복 없이 모읍니다. vip만 지정한 검색 결과에 small이 섞이면 실패입니다. 키 조건과 접근 권한은 따로 설정합니다.

새 HTTP 연결 12개와 연결 하나를 재사용한 요청 12개의 접수 피어를 비교합니다. gRPC 채널 하나로 상태 확인을 12번 호출하고 HAProxy의 서버별 TCP 세션 수를 확인합니다. 이어서 vip 읽기와 쓰기를 각각 150번 번갈아 보내며 피어별 qdrant 프로세스의 CPU 틱 증가량과 shops 디렉터리의 할당 KiB를 기록합니다.

### LAB 8-2. 작업 수와 적체

각각 4,000개의 32차원 벡터를 500개씩 넣습니다. 최적화와 그래프 구축 스레드 상한을 함께 1 또는 2로 맞춥니다. 상태·포인트·인덱스 반영 수·세그먼트 수를 비교합니다. 배치마다 15번씩 총 120회 검색한 지연의 p99를 비교합니다. 정확한 총수는 count로 검산합니다. 두 설정을 같이 바꿨으므로 개별 옵션의 효과는 분리할 수 없습니다.

### LAB 8-3. 이동과 복제 구별

move_shard 뒤에는 원래 위치가 빠져 4개, replicate_shard 뒤에는 5개입니다. 전송 목록이 비고 모든 사본이 Active가 된 뒤 네 피어에서 consistency=all로 ID 7의 버전과 벡터를 검산합니다. 마지막에는 최초 집합과 같아야 합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
tenant sizes=1000/100 copies=4->4->5->4 ID 7 version=2 all peers verified
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 빠른 전송 | 갱신이 실제 전송 구간과 겹쳤다고 보장할 수 없습니다. | 전송 시작·완료 시각을 함께 관찰한 실행만 동시 갱신 시험으로 분류합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 새 피어가 비어 있음 | 참여와 사본 이동은 별도 작업입니다. | `GET /cluster` |

## 확인 문제

1. 사본이 같으면 디스크도 같나요?

<details><summary>답</summary>

샤드의 포인트 수와 벡터·페이로드 크기 때문에 달라질 수 있습니다.

</details>

2. 샤드 수와 RF 중 무엇이 달라지나요?

<details><summary>답</summary>

복제는 해당 샤드의 실제 사본 수를 바꿉니다. 논리 샤드 수는 그대로입니다.

</details>

3. 7-6의 접수 분포만으로 편중을 알 수 있나요?

<details><summary>답</summary>

실제 사본 위치와 요청한 키별 작업량을 추가로 확인해야 합니다.

</details>

[← 07강](07-distributed.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)
