# 01. 서버 한 대가 멈췄을 때 누가 무슨 일을 할까요?

[← 00 Ceph가 필요한 순간](00-why-ceph.md) · [학습 순서](../learning-path.md) · [02 RADOS와 객체 이름 →](02-rados.md)

[용어 사전](../glossary.md) · [실습 준비](../labs/README.md) · [MON의 합의 방식](https://docs.ceph.com/en/tentacle/rados/configuration/mon-config-ref/) · [관리자 프로세스](https://docs.ceph.com/en/tentacle/mgr/) · [상태 명령](https://docs.ceph.com/en/tentacle/man/8/ceph/)

영수증 사진을 a, b, c에 한 장씩 두었습니다. a가 꺼지면 두 장이 남습니다. 마침 담당자가 상태 화면을 보고 “세 개 중 두 개가 살아 있어요”라고 말합니다. 이때 화면에 적힌 단어가 `mon`이었다면, 담당자는 사진을 한 장도 세지 않은 셈입니다.

Ceph에는 **어느 서버가 어떤 상태인지 합의하는 일**과 **사진의 실제 내용을 기록하는 일**을 각각 맡은 프로그램이 있습니다. 한 서버에서 두 프로그램을 같이 실행할 수 있어서, 서버 한 대가 멈추면 두 종류의 숫자가 한꺼번에 바뀔 수도 있습니다.

이번에는 상태 화면을 읽을 때 어느 줄에서 무슨 질문에 답할 수 있는지 살펴보겠습니다. 모니터가 셋이면 왜 둘 이상이 서로 연락할 수 있어야 하는지도 계산해 봅시다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 데몬 | 교대 없이 일하는 담당자 | 서버에서 계속 실행되며 요청을 처리하는 프로그램 |
| 모니터(MON) | 공동 명부 관리자 | 여러 모니터가 서버 구성과 상태에 합의하고 그 정보를 다른 구성 요소에 알려 주는 프로그램 |
| 쿼럼(quorum) | 의결에 필요한 참석 인원 | 합의에 참여할 수 있는 과반수의 MON 집합 |
| 관리자(MGR) | 현황판 담당자 | 통계와 상태를 모아 관리·관측 기능을 제공하는 데몬 |
| OSD | 저장 창구 | 디스크 등 저장 장치에 객체를 기록하고 복제·복구하는 데몬 |
| 클러스터 맵 | 최신 주소록 묶음 | 어떤 데몬이 어디에 있는지, 어떻게 배치할지 등을 나타내는 지도들의 집합 |
| 메타데이터 서버(MDS) | 파일 목록 담당자 | CephFS의 디렉터리, 파일 이름, 권한 등의 정보를 관리하는 데몬 |

## 2. 구조

**그림 1-1. 물리 구조: 서버마다 여러 프로그램을 함께 실행하는 예**

```mermaid
flowchart TB
    subgraph A["서버 a"]
        MA["MON a"]
        GA["MGR · 활성"]
        OA["OSD 0"] -->|"기록"| DA[("디스크")]
    end
    subgraph B["서버 b"]
        MB["MON b"]
        GB["MGR · 대기"]
        OB["OSD 1"] -->|"기록"| DB[("디스크")]
    end
    subgraph C["서버 c"]
        MC["MON c"]
        OC["OSD 2"] -->|"기록"| DC[("디스크")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class MA,MB,MC,GA,GB ctrl
    class OA,OB,OC proc
    class DA,DB,DC store
```

그림에서 서버 a를 가려 보세요. MON 둘이 남고, 대기 중인 MGR 하나가 있으며, OSD 둘이 보입니다. 서버마다 디스크를 추가해 OSD를 하나씩 더 실행한다면 전체 OSD 수는 여섯으로 늘겠지만 MON은 여전히 셋입니다.

**그림 1-2. 논리 구조: 지도를 받는 경로와 사진이 오가는 경로**

```mermaid
flowchart LR
    M["MON 집합"] -.->|"클러스터 맵 제공"| C["Ceph 클라이언트"]
    C -->|"객체 쓰기"| O["담당 OSD"]
    O -.->|"내용 복제"| R["다른 OSD들"]
    O -.->|"통계 보고"| G["MGR"]
    G -.->|"상태 제공"| V["관리 화면"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class M,G ctrl
    class O,R proc
    class C,V ext
```

사진을 받아 저장하는 게이트웨이도 저장소를 이용할 때는 Ceph 클라이언트입니다. MON에서 지도를 받은 클라이언트는 담당 OSD를 계산하고 그곳에 데이터를 보냅니다. 관리 화면이 늦게 갱신됐다고 해서 사진 쓰기까지 그만큼 늦어졌다고 단정할 수 없는 이유입니다.

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 첫 접속에서 저장 요청까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (게이트웨이)
    participant M as 모니터 (MON)
    participant P as 쓰기 담당 OSD
    participant R as 나머지 OSD들
    C->>M: 인증과 최신 지도 요청
    M-->>C: 지도와 인증 정보 전달
    Note over C: 지도로 저장 위치 계산
    C->>P: 객체 기록 요청
    P->>R: 사본 기록 요청
    R-->>P: 기록 완료
    P-->>C: 쓰기 성공
```

1. 처음 접속하면 클라이언트가 MON과 통신합니다. 지도에는 각 사진의 목록 대신 위치를 계산할 수 있는 정보가 담깁니다.
2. 클라이언트는 지도를 보관해 두고 사용합니다. 새 사진을 올릴 때마다 MON에 사진을 전달하지 않습니다.
3. 정상 상태에서는 해당 쓰기를 맡은 OSD가 다른 OSD의 기록 완료까지 확인합니다. 구성 변경이 필요할 때 MON들이 합의하는 과정과 별개입니다.

## 4. 기능 한눈에

| 질문 | 담당 | 조회 명령 |
| --- | --- | --- |
| 누가 합의에 참여하고 있나? | MON | `ceph mon stat` |
| 어떤 관리자가 활성 상태인가? | MGR | `ceph -s`의 `mgr` |
| 어떤 저장 프로그램이 어느 서버에 있나? | OSD | `ceph osd tree` |
| 공유 폴더의 이름·경로를 관리하는 서버는? | [CephFS의 MDS](https://docs.ceph.com/en/tentacle/cephfs/) | `ceph fs status` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　호스트 하나가 빠진 배치 → 남은 사본과 읽기·쓰기 가능 여부

1. **Skydive에 요청** “이 실습에서 ‘호스트 하나가 빠진 배치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. 왜 셋 중 둘일까?’입니다.
3. **결과 확인** **남은 사본과 읽기·쓰기 가능 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** MON이 다섯이면 최소 몇 개가 합의에 참여해야 할까요?

실행기 계획 · 출력 대조 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 1-1. 왜 셋 중 둘일까?

세 사람 a, b, c 중 두 명씩 고르는 방법은 ab, ac, bc입니다. 어느 두 조합을 골라도 반드시 한 사람이 겹칩니다. 한 명만으로 의결할 수 있다면 a와 b가 서로 전혀 모르는 결정을 내릴 수 있겠죠. 과반수는 합의에 참여하는 집합이 서로 겹치게 만듭니다.

MON이 셋으로 구성돼 있고 응답하는 MON들은 서로 통신할 수 있다고 가정합니다. 저장소 최상위 폴더에서 **구성원 수를 셋으로 고정한 채** 응답 수만 둘에서 하나로 줄여 봅니다.

```bash
python3 distributed-storage/ceph/labs/demo.py 01
```

**예상 출력**

<!-- lab: expect -->
```text
MON 3개 중 2개 응답 | 과반수 2개 | 충족
MON 3개 중 1개 응답 | 과반수 2개 | 부족
```

`3 ÷ 2`에서 소수점을 버리고 1을 더하면 2입니다. 서버가 꺼져도 MON 명부가 자동으로 세 명에서 두 명으로 줄어드는 것은 아닙니다. 둘째 줄의 과반수도 여전히 2입니다. 이 모형은 인원수 조건만 계산하므로 실제 합의 성립 여부와 데이터 상태는 따로 확인해야 합니다.

### LAB 1-2. 상태 화면에서 세 줄로 나눠 읽기 (선택)

조회 가능한 [실습 클러스터](08-cluster.md)가 있다면 다음 명령에서 `mon`, `mgr`, `osd` 줄을 찾아보세요.

<!-- lab: skip reason="별도 Ceph 실습 클러스터 필요" -->
```bash
ceph -s
ceph mon stat
ceph osd tree
```

`mon`에서는 명부의 전체 수와 `quorum`에 표시된 이름을 비교합니다. `mgr`에서 활성 관리자를 찾고 `osd`에서는 살아 있는 수(`up`)와 배치에 포함된 수(`in`)를 구별합니다. 잠시 응답하지 않는 OSD도 배치에 포함돼 있을 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| MON 셋을 한 서버에 띄우면 서버 장애 한 번에 셋이 멈춤 | 실행 위치가 같음 | 서로 다른 호스트에 분산됐는지 확인 |
| MON 3개와 4개는 모두 1개 장애까지만 과반수 유지 | 각각 최소 2개, 3개 필요 | 숫자를 늘리기 전에 5개일 때의 과반수도 계산 |
| 과반수만으로 사진 조회 성공을 보장할 수 없음 | 게이트웨이와 저장 장치 상태는 별도 | OSD 상태와 실제 앱의 요청 결과도 확인 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| MON이 셋인데 쿼럼에는 이름이 두 개 | 한 MON이 중단됐거나 통신이 끊김 | `ceph mon stat`과 `ceph health detail` |
| 관리 화면 통계가 오래된 값임 | 활성 MGR 문제일 수 있음 | `ceph -s`의 `mgr` 줄 |
| 특정 호스트 아래 여러 OSD가 동시에 `down` | 공통 호스트나 연결 문제 | `ceph osd tree`에서 상위 호스트 비교 |

## 8. 확인 문제

1. MON이 다섯이면 최소 몇 개가 합의에 참여해야 할까요?
2. MON 두 개가 쿼럼에 참여 중이면 영수증도 두 장 남은 걸까요?
3. 클라이언트가 사진을 올릴 때 모든 사진이 MON을 지나갈까요?

<details markdown="1">
<summary>답과 이유 보기</summary>

1. 셋입니다. 다섯의 절반보다 커야 합니다.
2. 사진 수는 알 수 없습니다. MON은 구성 정보를 합의하고 실제 내용은 OSD가 저장합니다.
3. 클라이언트는 MON에서 지도를 받고, 객체 내용은 담당 OSD로 보냅니다.

</details>

지도를 통해 저장 위치를 계산한다면 어떤 값을 지도에 대입할까요? 다음 글에서는 이름이 같은 사진 두 장을 구분해 봅니다.

---

[← 00 Ceph가 필요한 순간](00-why-ceph.md) · [학습 순서](../learning-path.md) · [02 RADOS와 객체 이름 →](02-rados.md)
