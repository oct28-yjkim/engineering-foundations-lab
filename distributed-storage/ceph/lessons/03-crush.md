# 03. 디스크가 다섯 개인데 왜 두 번째 디스크는 건너뛸까요?

[← 02 RADOS와 객체 이름](02-rados.md) · [학습 순서](../learning-path.md) · [04 풀과 데이터 보호 →](04-pools.md)

[용어 사전](../glossary.md) · [실습 준비](../labs/README.md) · [CRUSH 지도와 규칙](https://docs.ceph.com/en/tentacle/rados/operations/crush-map/) · [PG와 OSD 상태](https://docs.ceph.com/en/tentacle/rados/operations/monitoring-osd-pg/)

가게에서 영수증을 저장할 서버를 네 대 마련했습니다. 서버 a에만 디스크가 두 개 있고 b, c, d에는 하나씩 있습니다. 다섯 개의 디스크에 0번부터 4번까지 번호를 매긴 뒤, 앞에서부터 세 개를 골라 사진을 저장하면 어떨까요?

0번, 1번, 2번에 저장하면 디스크 고장 하나에는 버틸 수 있습니다. 그런데 a 서버의 전원 하나를 내리면 0번과 1번을 동시에 잃습니다. 서로 다른 디스크 세 개를 골랐는데 **서버는 두 대만 고른 셈**입니다.

그래서 이번에는 이미 골랐던 서버가 다시 나오면 건너뛰는 조건을 붙여 봅니다. Ceph에서 저장 장치가 어느 서버와 랙에 속하는지 알려 주는 지도와, 그 안에서 어떤 조건으로 대상을 고를지 정하는 규칙이 왜 필요한지 살펴보겠습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| CRUSH | 같은 입력에 같은 답을 내는 배치 계산법 | 저장 장치의 위치와 배치 규칙을 바탕으로 각 배치 그룹(PG)을 맡을 장치를 계산하는 방법 |
| CRUSH 맵 | 장비 배치도 | 저장 장치의 계층 구조와 가중치, 배치 규칙 등이 담긴 정보 |
| 버킷(bucket) | 여러 항목을 묶은 칸 | 호스트나 랙처럼 하위 장치를 묶는 CRUSH 계층의 노드. S3 버킷과는 다릅니다. |
| 가중치(weight) | 배정 비율 | 장치별로 얼마나 많은 데이터를 맡길지 결정하는 데 쓰는 상대적인 값 |
| 장애 도메인 | 한꺼번에 멈출 수 있는 범위 | 사본이 같은 곳에 집중되지 않도록 구분할 단위 |
| 배치 규칙(rule) | 배정 조건 | 어느 계층에서 시작해 어떤 장치를 어떤 단위로 나눠 고를지 정한 절차 |

## 2. 구조

**그림 3-1. 물리 구조: 호스트 네 대와 저장 장치 다섯 개**

```mermaid
flowchart TB
    subgraph A["호스트 a"]
        O0["osd.0"] -->|"기록"| D0[("디스크 0")]
        O1["osd.1"] -->|"기록"| D1[("디스크 1")]
    end
    subgraph B["호스트 b"]
        O2["osd.2"] -->|"기록"| D2[("디스크 2")]
    end
    subgraph C["호스트 c"]
        O3["osd.3"] -->|"기록"| D3[("디스크 3")]
    end
    subgraph D["호스트 d"]
        O4["osd.4"] -->|"기록"| D4[("디스크 4")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class O0,O1,O2,O3,O4 proc
    class D0,D1,D2,D3,D4 store
```

디스크를 하나 추가하는 것과 서버를 한 대 더 들여오는 일은 효과가 다릅니다. a에 디스크 열 개를 더 달면 용량은 늘지만 a가 멈출 때 함께 멈추는 디스크도 늘어납니다.

**그림 3-2. 논리 구조: 어느 호스트에 속하는지 지도에 기록한다**

```mermaid
flowchart LR
    ROOT["루트 · default"] -->|"포함"| A["host a"]
    ROOT -->|"포함"| B["host b"]
    ROOT -->|"포함"| C["host c"]
    ROOT -->|"포함"| D["host d"]
    A -->|"관리"| O0["osd.0"]
    A -->|"관리"| O1["osd.1"]
    B -->|"관리"| O2["osd.2"]
    C -->|"관리"| O3["osd.3"]
    D -->|"관리"| O4["osd.4"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ROOT,A,B,C,D ctrl
    class O0,O1,O2,O3,O4 proc
```

`osd.0`과 `osd.1`의 상위 항목은 둘 다 `host a`입니다. 규칙에서 서로 다른 `host`를 고르도록 정했다면 같은 PG의 세 사본을 놓는 후보 중 이 둘을 한꺼번에 택할 수 없습니다. 그렇다고 `osd.1`이 늘 비어 있는 건 아닙니다. 다른 PG에서는 a의 대표로 `osd.1`이 선택될 수 있습니다.

## 3. 동작 흐름

**그림 3-3. 동작 흐름: 지도를 받은 뒤 한 PG의 위치를 계산하는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant M as 모니터 (MON)
    participant C as 클라이언트
    participant F as 클라이언트 내부 배치 계산
    participant O as 현재 쓰기 담당 OSD
    M-->>C: 현재 지도 전달
    C->>F: PG와 풀의 규칙 및 사본 수
    Note over F: 계층과 가중치로 후보 계산
    F-->>C: 배치 결과 반환
    Note over C: 지도에 반영된 변경과 현재 담당 집합 확인
    C->>O: 객체 쓰기 요청
```

1. 클라이언트는 [02강](02-rados.md)에서 구한 PG와 해당 풀의 배치 규칙을 확인합니다.
2. CRUSH 계산은 클라이언트 안에서 이뤄집니다. 별도의 배치 서버에 사진을 보내서 위치를 물어보는 왕복이 필요 없습니다.
3. 장치가 빠지거나 새로 들어와 목표 위치가 바뀌어도 자료가 즉시 이동하는 것은 아닙니다. 현재 요청을 처리할 대상은 그 시점의 지도를 기준으로 확인합니다.

## 4. 기능 한눈에

| 질문 | 필요한 정보 | 조회 명령 |
| --- | --- | --- |
| 두 OSD가 같은 서버에 있나? | 장치와 호스트 관계 | `ceph osd tree` |
| 이 풀은 어느 규칙을 쓰나? | 풀에 연결된 규칙 이름 | `ceph osd pool get orders crush_rule` |
| 사본을 호스트별로 나누나, 랙별로 나누나? | 규칙의 선택 단계와 유형 | `ceph osd crush rule dump` |
| 이 객체의 담당 장치는 어디인가? | 목표 배치와 현재 담당 집합 | `ceph osd map orders receipt.jpg` |

## 5. LAB

### LAB 3-1. 후보 하나를 건너뛰어 보기

아래 실습은 **호스트가 겹치는지 확인하는 연습용 모형**입니다. 후보 순서를 미리 정해 두었습니다. 실제 CRUSH는 PG와 지도, 가중치 등을 사용하므로 이 순서로 번호를 훑지 않습니다.

| 후보 순서 | 소속 | 처음 세 사본을 고를 때 |
| --- | --- | --- |
| 0 | a | 처음 보는 서버라 선택 |
| 1 | a | 0번과 같은 서버라 통과 |
| 2 | b | 두 번째 서버로 선택 |
| 3 | c | 세 번째 서버로 선택 |
| 4 | d | 이미 세 곳을 골라 종료 |

이번에는 b를 처음부터 후보에서 뺀다고 가정합니다. 남는 한 자리를 a의 1번이 채울까요, d의 4번이 채울까요? 저장소 최상위 폴더에서 확인합니다.

```bash
python3 distributed-storage/ceph/labs/demo.py 03
```

**예상 출력**

<!-- lab: expect -->
```text
기본 배치 | osd.0@a osd.2@b osd.3@c
b 제외 | osd.0@a osd.3@c osd.4@d
```

`osd.0@a`는 a에 속한 0번 OSD라는 실습용 표기입니다. 둘째 줄에서도 a는 이미 선택됐으니 1번을 건너뜁니다. b가 빠져도 a, c, d 세 대가 남습니다. 여기서 d까지 빠지면 서로 다른 호스트가 두 대뿐이어서 세 번째 자리는 채울 수 없습니다.

실습의 ‘b 제외’는 후보 목록만 바꾼 것입니다. 실제 서버를 정지시키거나 영수증을 이동한 결과로 해석하지 마세요.

### LAB 3-2. 실제 지도에서 상위 호스트 찾기 (선택)

[연습용 클러스터](08-cluster.md)에 조회 권한이 있다면 `orders`를 실제 실습용 풀 이름으로 바꿉니다. 설정을 바꾸지 않고도 한 객체의 위치와 배치 규칙을 대조할 수 있습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph osd tree
ceph osd pool get orders crush_rule
ceph osd crush rule dump
ceph osd map orders receipt.jpg
```

두 번째 명령에서 읽은 이름을 세 번째 결과에서 찾습니다. 예를 들어 일반적인 복제 규칙에 `chooseleaf_firstn`과 `type: host`가 있다면 서로 다른 호스트 아래에서 OSD를 고르는 단계입니다. 마지막 결과의 OSD 번호를 첫 번째 출력에서 찾아 각각의 상위 호스트 이름을 적어 보세요.

`up`은 현재 지도가 가리키는 배치 대상, `acting`은 지금 그 PG를 담당하는 집합입니다. 재배치 중에는 두 목록이 다를 수 있습니다. PG가 어떤 상태인지 함께 읽어야 원인을 좁힐 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 사본 3개에 적격 호스트 2대 | 비어 있는 디스크가 많아도 서버가 부족함 | 규칙에서 선택 가능한 호스트 수를 먼저 셈 |
| 호스트 분리만으로 랙 전체 장애에 대비하기 어려움 | 호스트 여러 대가 같은 전원이나 스위치를 쓸 수 있음 | 실제 랙 배치와 지도의 계층을 대조 |
| 가중치가 같아도 바이트 수가 다름 | PG별 크기가 다르고 배치 단위가 나뉨 | 여러 PG의 분포와 장치별 사용량을 함께 확인 |

## 7. 문제 해결

| 증상 | 먼저 의심할 점 | 확인 방법 |
| --- | --- | --- |
| 실습 모형과 실제 OSD 번호가 다름 | 모형에서만 후보 순서를 고정함 | 번호 대신 `ceph osd tree`에서 상위 호스트를 비교 |
| `undersized`가 보임 | 요청한 사본 수를 채우지 못한 PG가 있음 | `ceph health detail`, `ceph osd tree`, 해당 풀의 `size` |
| `up`과 `acting`이 다름 | 재배치 또는 복구 중일 수 있음 | `ceph -s`와 `ceph pg stat`에서 상태 변화를 확인 |

## 8. 확인 문제

1. 호스트 a에 디스크 한 개를 더 연결하면 호스트 장애 도메인은 몇 개가 될까요?
2. 실습의 두 번째 배치에서 1번 대신 4번을 고른 이유는 무엇인가요?
3. `ceph osd map`에서 두 집합이 다르면 사진이 손실된 걸까요?

<details markdown="1">
<summary>답과 이유 보기</summary>

1. 여전히 네 개입니다. 디스크는 추가됐지만 호스트는 그대로입니다.
2. 1번은 이미 선택한 a에 있고 4번은 아직 선택하지 않은 d에 있습니다.
3. 이 결과만으로 판단할 수 없습니다. 자료가 새 위치로 이동하는 동안에도 두 집합은 달라질 수 있습니다.

</details>

이제 세 사본의 위치를 고를 수 있습니다. 그런데 모든 사진과 임시 파일에 똑같이 세 사본이 필요할까요? 다음 글에서는 풀마다 정책을 따로 정하는 이유를 살펴봅니다.

---

[← 02 RADOS와 객체 이름](02-rados.md) · [학습 순서](../learning-path.md) · [04 풀과 데이터 보호 →](04-pools.md)
