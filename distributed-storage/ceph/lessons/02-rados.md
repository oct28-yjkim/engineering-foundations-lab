# 02. receipt.jpg라는 이름만으로는 사진을 찾을 수 없는 이유

[← 01 MON·MGR·OSD](01-components.md) · [학습 순서](../learning-path.md) · [03 CRUSH와 배치 규칙 →](03-crush.md)

[용어 사전](../glossary.md) · [실습 준비](../labs/README.md) · [객체와 배치](https://docs.ceph.com/en/tentacle/architecture/) · [풀](https://docs.ceph.com/en/tentacle/rados/operations/pools/) · [배치 그룹](https://docs.ceph.com/en/tentacle/rados/operations/placement-groups/)

가게 앱에서 오늘 주문에 딸린 `receipt.jpg`를 열면 사진이 잘 보입니다. 그런데 보관용 프로그램에서도 똑같은 이름으로 자료를 읽었더니 크기가 다릅니다. 저장하는 도중에 사진이 잘렸을까요?

먼저 두 프로그램이 **어디에서 그 이름을 찾았는지** 물어봐야 합니다. 이 예에서 가게 앱은 `orders`, 보관 프로그램은 `archive`라는 저장 구역을 사용합니다. Ceph에서 이렇게 이름과 저장 정책의 범위를 나눠 주는 구역을 **풀(pool)**이라고 합니다.

이번에는 사진 대신 세 글자와 네 글자를 저장해 보겠습니다. 한쪽 이름표가 같아도 서로 다른 자료를 읽을 수 있다는 걸 확인한 다음, 이름에서 실제로 요청을 받을 저장 프로그램까지 찾아가는 과정을 따라갑니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| RADOS | 여러 창고를 함께 운영하는 시스템 | Ceph의 분산 객체 저장 계층. 객체의 배치와 복제, 복구를 담당합니다. |
| 객체 ID | 물품 번호 | 객체를 읽고 쓸 때 지정하는 이름 |
| 풀 | 관리 규칙이 같은 물품 구역 | 객체를 한데 묶고 사본을 몇 개 만들지, 어느 서버에 둘지 정하는 단위 |
| 네임스페이스 | 구역 안에서 다시 나눈 칸 | 같은 풀 안에서 객체 이름의 범위를 추가로 나누는 기능 |
| 해시 | 이름을 숫자로 바꾸는 계산 | 같은 입력에서 같은 값을 얻는 함수. 여러 이름에서 같은 값이 나올 수 있습니다. |
| 배치 그룹(PG) | 운송할 때 함께 묶는 단위 | 여러 객체를 묶어 저장 위치와 복구 상태를 관리하는 단위 |
| 주 OSD(primary) | 해당 묶음의 접수 담당 | 그 PG의 클라이언트 쓰기 요청을 받아 다른 OSD와 조율하는 데몬 |

## 2. 구조

**그림 2-1. 물리 구조: 앱이 실행되는 곳과 객체가 기록되는 곳**

```mermaid
flowchart TB
    subgraph CLIENT["앱 서버"]
        APP["주문 프로그램"] -->|"객체 쓰기 요청"| LIB["Ceph 클라이언트 라이브러리<br/>librados"]
    end
    LIB -->|"객체 전송"| A["호스트 a · 주 OSD"]
    A -->|"기록"| DA[("a의 디스크")]
    A -.->|"복제"| B["호스트 b · OSD"]
    A -.->|"복제"| C["호스트 c · OSD"]
    B -->|"기록"| DB[("b의 디스크")]
    C -->|"기록"| DC[("c의 디스크")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP ext
    class LIB,A,B,C proc
    class DA,DB,DC store
```

여기서는 프로그램이 `librados`라는 라이브러리로 직접 객체를 다룹니다. [00강](00-why-ceph.md)의 영수증 앱처럼 S3 방식으로 사진을 올렸다면 게이트웨이가 내부 객체 이름을 정합니다. 사용자가 붙인 파일 이름을 그대로 내부에서 찾을 수 있다고 가정하면 안 됩니다.

**그림 2-2. 논리 구조: 같은 이름을 서로 다른 풀에서 찾기**

```mermaid
flowchart LR
    N["객체 이름<br/>receipt.jpg"]
    N -->|"orders 선택"| A["주문 풀의 객체"]
    N -->|"archive 선택"| B["보관 풀의 객체"]
    A -->|"내용 읽기"| X[("abc · 3바이트")]
    B -->|"내용 읽기"| Y[("abcd · 4바이트")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class N ext
    class A,B proc
    class X,Y store
```

이 그림에서 `orders`와 `archive`는 데이터 구역의 이름입니다. 물리적으로 서로 다른 디스크를 쓴다는 보장은 없습니다. 두 풀이 같은 서버들을 이용해도 객체 이름은 독립적으로 관리할 수 있습니다.

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 최신 지도를 가진 클라이언트가 객체 하나를 읽는 예**

```mermaid
sequenceDiagram
    autonumber
    participant APP as 주문 프로그램
    participant LIB as 클라이언트 (librados)
    participant P as 해당 PG의 주 OSD
    APP->>LIB: orders에서 receipt.jpg 읽기
    Note over LIB: 이름과 풀 설정으로 PG 계산
    Note over LIB: 지도와 배치 규칙으로 담당 OSD 확인
    LIB->>P: 지정한 객체의 내용 요청
    P-->>LIB: 객체 바이트 반환
    LIB-->>APP: 읽은 내용 전달
```

1. 클라이언트는 풀을 선택하고 객체 이름을 지정합니다. 여기서는 기본 네임스페이스를 사용하고 별도 위치 지정 키는 쓰지 않습니다.
2. 객체 이름을 해시한 값과 풀의 PG 설정 등을 이용해 해당 객체가 속할 PG를 계산합니다. 한 PG에는 여러 객체가 들어갈 수 있습니다.
3. 클러스터 지도에서 그 PG를 현재 담당하는 OSD들을 찾습니다. 그림은 기본적인 주 OSD 읽기 경로입니다. 어느 디스크에도 사진이 있는지 차례로 물어볼 필요가 없습니다.

한 풀에 객체가 백만 개이고 PG가 100개라면 산술평균은 PG당 1만 개입니다. 어느 PG에 객체가 하나 더 들어오면 그 객체를 따로 배치 목록에 추가할 필요 없이 같은 그룹의 규칙을 따르게 됩니다. 반대로 한 PG 안의 객체들이 모두 같은 이름일 필요도 없습니다.

## 4. 기능 한눈에

| 확인하려는 것 | 쓰는 기능 | 명령 또는 API |
| --- | --- | --- |
| 사용할 수 있는 풀 이름 | 풀 목록 | `ceph osd pool ls` |
| 풀의 PG 수 | 풀 설정 | `ceph osd pool get orders pg_num` |
| 객체의 예상 위치 | 배치 계산 | `ceph osd map orders receipt.jpg` |
| 실제 객체의 크기와 수정 시각 | [객체 정보 조회](https://docs.ceph.com/en/tentacle/man/8/rados/) | `rados -p orders stat receipt.jpg` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 이름을 쓴 서로 다른 풀 → 각 풀에 남은 실제 객체 내용

1. **Skydive에 요청** “이 실습에서 ‘같은 이름을 쓴 서로 다른 풀’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 같은 이름으로 두 번 저장해 보기’입니다.
3. **결과 확인** **각 풀에 남은 실제 객체 내용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 실습의 archive에서만 객체 내용을 바꾸면 orders의 객체도 바뀔까요?

실행기 계획 · 출력 대조 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. 같은 이름으로 두 번 저장해 보기

메모리 안에 `(풀, 객체 이름)` 두 값을 한 쌍으로 묶어 자료를 찾는 작은 예제입니다. `orders`에는 `abc`, `archive`에는 `abcd`를 넣습니다. 여기서 쓴 영문자는 한 글자가 1바이트입니다. 두 번째 쓰기가 첫 번째 자료를 덮었다면 첫 번째 줄에도 4가 찍힐 겁니다. 저장소 최상위 폴더에서 확인해 봅시다.

```bash
python3 distributed-storage/ceph/labs/demo.py 02
```

**예상 출력**

<!-- lab: expect -->
```text
orders/receipt.jpg | 3바이트
archive/receipt.jpg | 4바이트
```

첫 번째 줄에는 여전히 3이 찍힙니다. 두 쌍의 첫 값인 풀이 서로 다르기 때문입니다. 출력의 `/`는 두 값을 읽기 쉽게 나눈 표시입니다. 파일 시스템의 디렉터리를 만든 것은 아닙니다.

그럼 두 번째 쓰기의 풀도 `orders`로 바꾸고 객체 전체를 교체했다면요? 이 모형에서는 같은 쌍에 새 내용이 들어가므로 `orders`에서 4바이트를 읽게 됩니다. 이전 내용의 이력을 남기려면 별도 보관 방법을 정해야 합니다.

### LAB 2-2. 배치 계산과 실제 존재 여부 비교하기 (선택)

조회 권한이 있는 별도 클러스터에서만 진행합니다. 아래 `orders`는 예시이므로 첫 명령에서 확인한 실습용 RADOS 풀의 이름으로 바꿔 주세요. 첫 실습은 메모리 안에서 끝나므로 클러스터에 풀이나 사진을 만들지 않습니다.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph osd pool ls
ceph osd map orders receipt.jpg
rados -p orders stat receipt.jpg
```

두 번째 명령은 이 이름을 쓴다면 **어디로 갈지** 계산합니다. 세 번째 명령은 **실제로 그 객체가 있는지** 확인합니다. 풀이 있으면 아직 쓴 적 없는 이름에도 배치 결과가 나오므로, 두 번째 명령이 성공해도 세 번째 명령에서 객체를 찾지 못할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 실습의 두 값만으로 모든 객체를 구분할 수는 없음 | 실제 환경은 한 풀 안에서도 네임스페이스를 나눌 수 있음 | 풀과 이름 외에 어떤 네임스페이스를 썼는지 확인 |
| PG당 객체 수가 같아도 저장량은 다름 | 객체 크기가 다를 수 있음 | 개수와 바이트 수를 함께 비교 |
| 서로 다른 풀이 같은 호스트를 쓸 수 있음 | 실제 장치 선택은 배치 규칙이 결정 | [03강](03-crush.md)에서 호스트 경계를 확인 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `orders`라는 풀을 찾지 못함 | 예제 이름과 실제 풀 이름이 다름 | `ceph osd pool ls` |
| 위치는 계산되지만 객체 조회가 실패함 | 아직 쓰지 않은 이름, 잘못된 풀이나 네임스페이스 | `rados -p orders stat receipt.jpg`의 오류 내용과 입력 대조 |
| 같은 이름인데 예상과 크기가 다름 | 보관용 풀을 보고 있거나 내용이 교체됨 | 앱에 설정한 풀과 조회 대상, 수정 시각 확인 |

## 8. 확인 문제

1. 실습의 `archive`에서만 객체 내용을 바꾸면 `orders`의 객체도 바뀔까요?
2. 두 객체가 같은 PG에 속하면 내용도 같을까요?
3. `ceph osd map` 결과만으로 사진 업로드가 끝났다고 판단할 수 있을까요?

<details markdown="1">
<summary>답과 이유 보기</summary>

1. 두 풀은 서로 다른 객체를 가리키므로 이 예에서는 바뀌지 않습니다.
2. 함께 배치되는 단위만 같고 이름도 내용도 다를 수 있습니다.
3. 배치 계산은 데이터가 없어도 됩니다. 실제 객체 조회나 앱에서 읽은 결과를 확인해야 합니다.

</details>

---

[← 01 MON·MGR·OSD](01-components.md) · [학습 순서](../learning-path.md) · [03 CRUSH와 배치 규칙 →](03-crush.md)
