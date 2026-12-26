# Nitro Enclaves 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[강의 목록](../README.md) · [실습 코드](shop.py) · [테스트](test_shop.py) · [가상 노드 자료](nodes.json) · [실환경 체크리스트](../environment.md)

- 목적은 B-102의 입력 경계, 승인 조건, 업무 권한, 출력과 교체 순서를 검증하는 것입니다.
- 관련 강의는 [실행 증명](../lessons/06-attestation.md)과 [EKS](../lessons/07-eks-node.md), [Bedrock](../lessons/11-bedrock.md)입니다.
- 구조는 한 프로세스의 고정 입력·함수·[두 소켓](../lessons/04-vsock.md)으로 이루어집니다.
- 제약은 실제 Nitro 격리, 서명 검증, IAM·KMS 평가, 쿠버네티스 스케줄링과 원격 추론을 실행하지 않는다는 점입니다.

## 로컬 실행 기록

2026년 12월 21일에 Windows Python 3.12.14와 WSL Linux Python 3.12.3에서 단위 테스트 14개를 통과했습니다. 저장소 실습 실행기에서 12강의 명령 13개가 모두 통과했고, 건너뛴 명령이나 출력 불일치는 없었습니다.

| 구간 | 검증한 내용 | 실환경에서 별도로 관찰할 항목 |
| --- | --- | --- |
| 01~03 | 민감 필드 노출 위치, CPU·메모리 계산, 빌드와 시작 순서 | 실제 이미지와 할당 서비스, 실행 ID |
| 04 | 소켓으로 전송한 두 조각을 조립하고 미완성·긴 요청을 거절 | AF_VSOCK과 CID, 서비스 기동 순서 |
| 05~06 | 응답 필드 구분, 허용된 역할과 이미지의 조합 | KMS 응답과 실제 증명 검증, 별도 권한 경로 |
| 07~09 | 장치 잔여량, 주문 대조, 파드 격리 방식 선택 | 실제 노드와 장치, 권한 발급자, Cedar 정책 |
| 10~11 | 판본·자료형·응답 필드 검사, 기존 [37강 코드](../../bedrock/labs/shop.py)와 결과 일치 | 실제 모델 요청과 로그 수집 결과 |
| 12 | 전환 시점별 승인 집합과 주문 거절 | 승인 철회 이후의 신규 호출과 CloudTrail 기록 |

## 다시 실행하기

[독립 실행 문제 12개](basics.md)는 저장소 공통 검사 `scripts/lab/test_basics.py`에서 별도로 실행해 게재된 예상 출력과 대조합니다.

저장소 최상위에서 첫 명령은 Python만 사용합니다. 두 번째 명령은 Linux나 WSL에서 저장소의 LAB 도구와 의존성이 필요합니다.

```bash
python3 -B -m unittest discover -s managed-cloud/nitro-enclaves/labs -p 'test_*.py'
python3 scripts/lab_run.py managed-cloud/nitro-enclaves --mode full
```
