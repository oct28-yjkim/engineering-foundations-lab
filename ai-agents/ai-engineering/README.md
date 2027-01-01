# AI 엔지니어링 실습 · 반품 안내에서 재고 예약까지

<!-- reading:start -->

<a id="read"></a>

## 형식을 통과한 2,400원 환불 신청을 승인해도 될까?

**Should a well-formed ₩2,400 refund go through?**

**해설 / Reading**　기초 / Basic

수량 2와 단가 12,000원은 모두 정상적인 숫자입니다. 할인이 없다면 합계는 24,000원입니다. 읽은 금액 2,400원도 정수이므로 형식 검사만으로는 오류를 놓칩니다.

Quantity two and unit price ₩12,000 imply ₩24,000 before discounts. The extracted ₩2,400 is also an integer, so a type check misses the error.

차액이 실제 할인인지 인식 오류인지 확인하기 전에는 자동 환불을 멈춥니다. 합계를 다시 계산하는 일과 돈을 보내는 권한은 다릅니다.

Pause automatic refunds until the gap is explained by a discount or a reading error. Recomputing an amount does not authorize payment.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

단가와 수량을 다시 계산하고 승인 또는 보류의 근거를 남긴다.

Reconcile quantity, unit price and discount. Record a decision to approve or hold.

[과제 자료 / Exercise material](lessons/09-receipt.md) · [원리 더 읽기 / Further reading](lessons/01-structured-output.md) · [관련 글 / Related · Amazon Bedrock](../../managed-cloud/bedrock/README.md#read)

<!-- reading:end -->

---

[AI 에이전트](../README.md) · [AI 전체 지도](../../ai-models/ai-overview.md) · [20단계 학습 지도](roadmap.md) · [원문 542편 찾기](catalog.md)

**“행사 도서도 7일 안에 반품할 수 있나요? 서울에 다섯 개 남았다면 예약해 주세요.”** 서점의 일반 상품은 7일, 행사 상품은 3일 이내에 반품할 수 있습니다. 서울에는 일곱 개가 남았습니다. 챗봇이 규정은 맞혔어도 예약을 두 번 만들었다면 고객의 요청은 해결되지 않았습니다.

이 사례를 여덟 단계로 나누어 입력, 검색 결과, 도구 호출과 실제 저장 내역을 차례로 확인합니다. 원본 [AI Engineering from Scratch](https://aiengineeringfromscratch.com/)를 참고해 한국어로 구성한 실습입니다. **원문 목록 542편**은 외부 교재로 연결됩니다. 여기에 AWS Samples의 영수증 검산 예제를 더해 **총 9편**을 실습할 수 있습니다.

## 어떤 문제부터 풀까요?

[AI 시스템 핵심 15선](ai-systems-15.md)은 *The System Design Newsletter*의 글을 이 서점 사례와 연결합니다. 모델이 반품 기한을 맞히고도 근거 검사에서 실패하는 이유를 [무료 실습](ai-systems-15.md#practice)으로 확인하세요.

[15 AI systems concepts](ai-systems-15.md) pairs articles from *The System Design Newsletter* with this bookstore. Run the [free exercises](ai-systems-15.md#practice) to see how an answer can give the right deadline and still fail the evidence check.

서점의 배송 코드를 직접 고치는 실습은 [LLM Agent Engineering 12강](../llm-agent-engineering/README.md)에서 이어집니다. 06강의 행동 목록을 [실행 기록으로 다음 도구를 고르는 루프](../llm-agent-engineering/lessons/04-loop.md)로 바꿔 보세요.

| 순서 | 질문 | 확인할 결과 |
| --- | --- | --- |
| 01 | [JSON 형식은 맞는데 왜 반품 접수가 거절될까요?](lessons/01-structured-output.md) | 문법·자료형·구매 수량 오류 |
| 02 | [대화가 길어지면 어떤 규정이 사라질까요?](lessons/02-context.md) | 8칸에 질문과 두 근거가 남는지 |
| 03 | [반품 기한이 왜 제목과 다른 조각에 들어갔을까요?](lessons/03-chunking.md) | 행사 조건과 3일이 같은 조각에 있는지 |
| 04 | [정답이 검색됐는데 왜 두 번째 줄에 있을까요?](lessons/04-reranking.md) | 후보 수가 순위에 주는 영향 |
| 05 | [반품 기한은 맞는데 왜 인용한 문장이 틀렸을까요?](lessons/05-evaluation.md) | 검색·인용·정답의 차이 |
| 06 | [챗봇은 언제 재고를 조회하고 언제 멈출까요?](lessons/06-agent-loop.md) | 도구의 실제 호출 수와 중단 이유 |
| 07 | [재고를 조회할 권한으로 예약까지 할 수 있을까요?](lessons/07-approval.md) | 승인 전후 예약 건수와 남은 재고 |
| 08 | [재개 버튼을 눌러도 예약이 한 건만 남을까요?](lessons/08-recovery.md) | 재접속 뒤에도 예약 1건과 재고 5개 |
| 09 | [영수증에서 읽은 2,400원을 그대로 환불해도 될까요?](lessons/09-receipt.md) | Textract 표의 열 번호와 금액 검산 |

**한 번에 30분씩** 진행하려면 01~02강, 03~04강, 05~06강, 07~08강으로 나누세요. 09강은 01강 직후에도 할 수 있습니다. 각 실습은 별도로 실행할 수 있습니다.

## 실습 준비

Python 3.9 이상과 표준 라이브러리 SQLite를 사용합니다. [저장소를 내려받고](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행합니다. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

```bash
python3 -c "import sqlite3, sys; print(sys.version.split()[0], sqlite3.sqlite_version)"
python3 -B ai-agents/ai-engineering/labs/shop.py business
```

주문 42번으로 두 권을 샀습니다. 수량 0과 3은 거절되고 2만 통과하면 준비가 끝났습니다. [첫 강의](lessons/01-structured-output.md)에서 그 이유를 확인하세요.

## 실행 범위

- 모델이 반환할 문장과 행동은 미리 정했습니다. 검색 규칙과 검증 코드는 직접 실행합니다. GPU·모델·유료 API를 사용하지 않습니다.
- 07강은 메모리 DB에 예약을 씁니다. 08강은 임시 파일에 저장하고 연결을 닫았다가 다시 엽니다. 명령이 끝나면 임시 파일을 정리합니다.
- 09강에서는 가상 응답에 담긴 영수증의 단가, 수량, 합계를 비교합니다.
- 원본 교재를 따라 별도 서비스나 모델을 사용한다면 각 강의의 실행 환경과 비용을 확인하세요.

[짧은 예제 9개](labs/basics.md) · [용어 사전](glossary.md) · [검증 기록](labs/validation.md) · [출처와 라이선스](sources.md)
