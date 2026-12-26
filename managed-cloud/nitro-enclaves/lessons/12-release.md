# Nitro Enclaves 12. 새 버전 배포 후 이전 버전은 언제 닫을까요?

[← 11강](11-bedrock.md) · [12강 학습 순서](../README.md) · [전체 복습 →](../README.md)

새 이미지 B의 준비가 끝나자마자 이전 이미지 A를 승인 목록에서 뺐습니다. 아직 A를 쓰는 노드에서 복호화 오류가 납니다. B가 정상인지, A가 의도대로 거절됐는지 어떻게 구분할까요?

배포를 시작하기 전에 **새 버전의 성공과 이전 버전의 거절**을 각각 확인할 시점을 정합니다. 마지막에는 B에서 담당 외 주문도 거절되는지 확인합니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/logging-enclaves-using-cloudtrail.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 점진 배포 | 새 노드부터 B로 전환 | 대상 일부에서 먼저 확인한 뒤 범위를 확대하는 배포 |
| 철회 | A 허용을 제거 | 이전 주체나 버전의 새 접근을 막는 조치 |
| 감사 기록 | KMS 호출 이력 | 어떤 주체가 언제 어떤 API를 호출했는지 남는 기록 |

## 2. 구조

**그림 12-1. 물리 구조: 두 노드와 한 키의 사용 이력**

```mermaid
flowchart TB
    A["이전 노드 · A"] --> K["AWS KMS"]
    B["새 노드 · B"] --> K
    K --> T["CloudTrail · 호출 기록"]
```

**그림 12-2. 논리 구조: 계획된 버전 전환**

```mermaid
flowchart TB
    X["A만 허용"] --> Y["검토한 A와 B 동시 허용"]
    Y --> Z{"B 정상과 거절 시험 통과?"}
    Z -->|예| O["A 중단 후 허용 철회"]
    Z -->|아니요| H["전환 보류와 원인 확인"]
```

## 3. 동작 흐름

**그림 12-3. 동작 흐름: B의 성공과 A의 거절 확인**

```mermaid
sequenceDiagram
    autonumber
    participant O as 배포 담당
    participant K as 키 정책
    participant W as 테스트
    O->>K: 승인한 B 추가
    W->>K: B 요청
    K-->>W: 성공 확인
    O->>O: 트래픽 전환과 A 종료
    O->>K: A 제외
    W->>K: 격리된 A 시험 요청
    K-->>W: 새 요청 거절 확인
```

두 버전을 신뢰할 수 있는 정상 교체 시나리오입니다. A에 문제가 발견된 긴급 상황이라면 동시 허용을 전제로 하지 않습니다. 먼저 위험한 실행과 자격 증명을 격리하고 영향 범위를 조사합니다. 승인을 철회해도 이미 메모리에 들어간 데이터 키는 사라지지 않습니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 실행 상관관계 | `attestationDocumentModuleId` | 실행 ID와 비교 |
| 이미지 대조 | `attestationDocumentEnclaveImageDigest` | 승인한 PCR0와 비교 |
| 업무 실패 | `stop-order` | 키 접근과 별도인 업무 검사를 추적 |

CloudTrail의 KMS 이벤트에서 `additionalEventData`에 남은 두 필드를 확인합니다. 증명 누락 등 모든 실패에 두 필드가 있다고 가정하지 마세요. [AWS 13강](../../aws/lessons/13-cloudtrail-investigation.md) · [평문으로 기록되는 암호화 컨텍스트](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　신구 버전의 승인 기간 → 철회 전 확인할 복구 경로

1. **Skydive에 요청** “이 실습에서 ‘신구 버전의 승인 기간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 12-1. 교체와 철회를 연습하고 중단 사유를 구별합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 7줄입니다. 첫 줄이 `A A send-minimal`인지 확인하세요. “**철회 전 확인할 복구 경로**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 왜 B가 성공한 것만으로 부족한가요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 12-1. 교체와 철회를 연습하고 중단 사유를 구별합니다

첫 칸은 허용된 이미지 집합, 둘째 칸은 실행한 이미지, 마지막 칸은 판정입니다. 전환 전과 후에 거절되는 버전을 각각 찾아보세요.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 12
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
A A send-minimal
A B stop-image
AB A send-minimal
AB B send-minimal
B A stop-image
B B send-minimal
wrong-order stop-order
```

처음에는 B가, 마지막에는 A가 거절됩니다. 중간 AB 구간에는 둘 다 통과합니다. 마지막 시험은 승인된 B의 담당 주문만 바꿨습니다. `stop-order`가 보여야 합니다. `send-minimal`은 로컬에서 메시지를 만들었다는 뜻입니다.

</details>

### LAB 12-2. 운영자가 남길 인수 기록 작성하기

[최종 과제](../assessment.md)에 성공·거절 결과와 확인할 이벤트 항목을 적습니다. 로컬 출력으로 확인한 값과 AWS에서 확인할 값을 분리하고, 중단 시 어떤 버전을 허용할지 근거를 남기세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 정책 변경 직후 전파 지연 가능 | KMS의 최종 일관성 | 시간 제한을 두고 새 요청으로 재검증 |
| 이미 복호화한 키가 남을 수 있음 | 정책 철회는 메모리 삭제가 아님 | 이전 실행 종료와 캐시 폐기 확인 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| B만 거절 | 신규 측정값 또는 부팅 모드 오류 | 빌드와 실행 기록 대조 |
| 철회 후 A 새 요청 성공 | 다른 권한 경로 또는 이전 결과 사용 | 신규 이벤트와 키 정책·그랜트 확인 |

## 확인 문제

<details markdown="1">
<summary>왜 B가 성공한 것만으로 부족한가요?</summary>

이전 버전과 담당 외 주문이 계속 허용되는지도 확인해야 합니다.

</details>

<details markdown="1">
<summary>경보에 고객 메모를 넣어도 되나요?</summary>

실행 참조값과 사유만 사용합니다.

</details>

<details markdown="1">
<summary>실습을 마치면 어떤 비용을 점검하나요?</summary>

전용 EC2, EKS 클러스터, 저장소, 네트워크, KMS와 로그의 잔여 비용을 확인합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [학습 순서로 돌아가기](../README.md)
