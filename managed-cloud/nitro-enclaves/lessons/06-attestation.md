# Nitro Enclaves 06. 같은 역할로 실행한 새 버전을 왜 거절할까요?

[← 5강](05-key.md) · [12강 학습 순서](../README.md) · [7강 →](07-eks-node.md)

어제 승인된 프로그램 A를 오늘 B로 교체했습니다. 같은 EC2와 같은 IAM 역할인데 B만 복호화가 거절됩니다. 실행한 사람도 서버도 그대로라면 무엇이 바뀌었을까요?

이 예시의 키 정책은 **실행한 주체와 실행한 이미지**를 함께 봅니다. 보안 담당자가 배포 전에 검토한 이미지 A의 측정값만 허용해 둔 경우입니다. 매번 사람이 승인 버튼을 누르는 절차는 없습니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/set-up-attestation.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 실행 증명 | 실행 환경이 보내는 서명된 증거 | 외부 검증자가 환경의 측정값과 출처를 확인하는 절차 |
| 측정 레지스터 | PCR0로 이미지 확인 | 코드나 실행 환경을 측정한 값이 들어가는 항목 |
| IAM 역할 | shop 역할 | AWS에서 요청에 권한을 부여하는 신원 |
| 키 정책 | 승인 이미지 조건 | KMS 키를 어떤 조건에서 쓸지 지정하는 정책 |
| 해시 | 이미지 내용을 계산한 값 | 입력을 일정한 길이의 값으로 요약해 차이를 확인하는 방법 |

## 2. 구조

**그림 06-1. 물리 구조: 승인 기록과 실행 증거의 출처**

```mermaid
flowchart TB
    B["검토한 빌드 · 측정값"] --> K["KMS 정책과 검증"]
    H["Nitro 하이퍼바이저"] -->|서명 문서| E["실행 중인 앱"]
    E -->|프록시 경유| K
```

**그림 06-2. 논리 구조: 현재 실습에서의 허용 조건**

```mermaid
flowchart TB
    A{"역할 허용?"} -->|예| B{"승인 이미지 증명?"}
    A -->|아니요| D["거절"]
    B -->|아니요| D
    B -->|예| C["수신자용으로 반환"]
```

## 3. 동작 흐름

**그림 06-3. 동작 흐름: 등록된 값과 실행 증명 대조**

```mermaid
sequenceDiagram
    autonumber
    participant O as 승인자
    participant E as 실행 앱
    participant K as KMS
    O->>K: 검토한 A 측정값 등록
    E->>K: B의 증명과 요청
    K-->>E: 조건 불일치
    E->>K: A의 증명과 요청
    K-->>E: 수신자용 암호문
```

빌드 출력은 승인 후보입니다. 실제 요청에는 Nitro가 서명한 증명 문서가 붙습니다. KMS가 문서를 검증하고 정책을 평가합니다. 부모가 전달한 이미지 이름만 믿고 허용 목록을 갱신하면 이 비교의 의미가 사라집니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 이미지 | `PCR0` | `kms:RecipientAttestation:ImageSha384`와 대응 |
| 부팅·앱 | `PCR1`, `PCR2` | 커널 및 부팅 영역과 사용자 프로그램 구분 |
| 부모 | `PCR3`, `PCR4` | 각각 IAM 역할과 인스턴스 ID |
| 서명 | `PCR8` | 이미지 서명에 쓴 인증서의 측정값 |

[KMS 조건 키](https://docs.aws.amazon.com/kms/latest/developerguide/conditions-nitro-enclave.html)와 [전체 권한 평가](https://docs.aws.amazon.com/kms/latest/developerguide/policy-evaluation.html)를 같이 읽으세요. 조건을 붙인 허용문 하나가 다른 정책이나 그랜트의 별도 허용을 취소하지는 않습니다.

아래는 키 정책의 조건 부분만 발췌한 학습용 예시입니다. `<approved-PCR0>` 자리에는 검토한 이미지의 실제 측정값이 들어갑니다. 이 조건만으로는 권한이 부여되지 않습니다.

```json
{
  "Condition": {
    "StringEqualsIgnoreCase": {
      "kms:RecipientAttestation:ImageSha384": "<approved-PCR0>"
    }
  }
}
```

여기서 **미승인 이미지**는 등록한 측정값과 일치하지 않는 이미지를 뜻합니다. 정상적인 오류 수정도 새 측정값을 만들 수 있습니다. 승인자가 새 버전을 검토한 뒤 [12강의 교체 절차](12-release.md)를 따릅니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이미지 버전과 승인 조건 → 같은 역할에서 판정이 갈린 이유

1. **Skydive에 요청** “이 실습에서 ‘이미지 버전과 승인 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 06-1. 실행 증명과 이미지 승인 조건을 대조합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `role=shop image=A allow=True`인지 확인하세요. “**같은 역할에서 판정이 갈린 이유**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** A의 이름을 B에 붙이면 될까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 06-1. 실행 증명과 이미지 승인 조건을 대조합니다

`A`와 `B`는 긴 측정값을 줄여 쓴 기호입니다. `None`은 증명 누락, `zero`는 디버그 실행을 뜻합니다. 각 줄에서 바뀐 입력 하나를 찾아보세요.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 06
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
role=shop image=A allow=True
role=shop image=B allow=False
role=shop image=None allow=False
role=shop image=zero allow=False
role=other image=A allow=False
```

첫 요청만 통과합니다. 새 이미지, 증명 누락, 디버그 실행은 같은 역할로도 실패합니다. 마지막은 승인 이미지여도 역할이 다릅니다. 여기서는 서명 검증과 실제 IAM 평가를 수행하지 않습니다.

</details>

### LAB 06-2. 디버그 출력의 함정

`--debug-mode` 또는 `--attach-console` 실행에서는 증명 문서의 PCR 값이 모두 0이 됩니다. 빌드에서 얻은 PCR0와 다를 수 있으므로 실제 키 검증은 일반 모드로 분리합니다. 운영 키에 0을 허용하지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 승인된 코드도 버그 가능 | 측정값은 동작의 정당성을 판단하지 않음 | 응답과 입력에 별도 검사 |
| 역할과 인증서로 허용 시 | 같은 인증서로 서명한 여러 버전 포함 | 서명 권한과 구버전 철회 계획 수립 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 배포 직후 거절 | 빌드 변경 또는 디버그 모드 | 승인 기록과 실제 증명 비교 |
| 증명 없이도 허용 | 별도 복호화 권한 가능 | 키 정책·IAM·그랜트 재검토 후 사용 재개 |

## 확인 문제

<details markdown="1">
<summary>A의 이름을 B에 붙이면 될까요?</summary>

이름 대신 측정값을 확인합니다.

</details>

<details markdown="1">
<summary>인스턴스 교체 시 달라질 값은요?</summary>

PCR4는 부모 인스턴스 ID에 묶입니다.

</details>

<details markdown="1">
<summary>고객의 주문 권한까지 확인했나요?</summary>

실행 환경만 확인했습니다. 주문과 사용자 관계는 앱에서 검증합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [EKS 파드는 어느 노드에 배치될까요? →](07-eks-node.md)
