# AI 엔지니어링 실습 용어 사전

[과정 안내](README.md) · [원문 목록](catalog.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 구조화된 출력 | structured output | 프로그램이 다음 단계에서 읽을 수 있도록 필드와 자료형을 정한 결과입니다. | [01](lessons/01-structured-output.md) |
| 스키마 | schema | 필수 이름과 각 값의 자료형을 정합니다. | [01](lessons/01-structured-output.md) |
| 업무 규칙 | business rule | 이번 요청의 사실관계와 허용 수량을 따집니다. | [01](lessons/01-structured-output.md) |
| 문맥 | context | 이번 요청에 실제로 전달하는 질문과 근거입니다. | [02](lessons/02-context.md) |
| 입력 예산 | context budget | 선택한 자료의 비용 합이 넘지 않아야 하는 한도입니다. | [02](lessons/02-context.md) |
| 최신성 | freshness | 같은 사실을 가리킬 때 어느 시점의 값이 유효한지 판단하는 기준입니다. | [02](lessons/02-context.md) |
| 청크 | chunk | 검색 결과로 한 번에 전달하는 문서의 일부입니다. | [03](lessons/03-chunking.md) |
| 경계 | boundary | 다음 조각이 시작하는 위치입니다. | [03](lessons/03-chunking.md) |
| 근거 | evidence | 행사 상품에 3일이 적용된다고 확인할 수 있는 내용입니다. | [03](lessons/03-chunking.md) |
| 후보 | candidate | 첫 검색에서 남긴 문서입니다. | [04](lessons/04-reranking.md) |
| 상위 k개 | top-k | 두 번째 단계에 넘기는 최대 문서 수입니다. | [04](lessons/04-reranking.md) |
| 재순위 | reranking | 이미 남은 문서에 추가 기준을 적용해 순서를 정합니다. | [04](lessons/04-reranking.md) |
| 검색 성공 | hit | 반환 목록에 P2가 있으면 1입니다. | [05](lessons/05-evaluation.md) |
| 역순위 | reciprocal rank | 정답이 r번째면 1/r, 없으면 0입니다. | [05](lessons/05-evaluation.md) |
| 인용 검증 | citation support | 인용한 P2가 실제로 검색됐고, 답한 기한도 그 문장과 일치하는지 봅니다. | [05](lessons/05-evaluation.md) |
| 정답 여부 | correctness | 답이 행사 상품의 정답인 3일이면 1입니다. | [05](lessons/05-evaluation.md) |
| 에이전트 루프 | agent loop | 행동을 선택하고 결과를 기록한 뒤 종료 여부를 정하는 반복입니다. | [06](lessons/06-agent-loop.md) |
| 관찰 | observation | 이번 요청에서 조회한 수량입니다. | [06](lessons/06-agent-loop.md) |
| 단계 한도 | step limit | 조회와 종료 판단을 포함해 실행할 단계 수의 상한입니다. | [06](lessons/06-agent-loop.md) |
| 제안 | proposal | 실행하려는 요청 번호, 지점, 품목, 수량을 한데 모은 값입니다. | [07](lessons/07-approval.md) |
| 승인 | approval | 사람이 확인한 특정 제안의 고정 기록입니다. | [07](lessons/07-approval.md) |
| 트랜잭션 | transaction | 재고 차감과 예약 삽입을 함께 반영하거나 모두 취소합니다. | [07](lessons/07-approval.md) |
| 멱등 키 | idempotency key | 재시도해도 같은 업무 요청임을 식별할 값입니다. | [08](lessons/08-recovery.md) |
| 커밋 | commit | DB가 변경을 반영하는 시점입니다. 고객이 답을 받은 시점과 다를 수 있습니다. | [08](lessons/08-recovery.md) |
| 재개 | resume | 저장한 결과를 확인한 뒤 남은 작업을 결정합니다. | [08](lessons/08-recovery.md) |
| 셀 | cell | 행과 열 번호로 위치를 구별하는 표의 한 칸입니다. | [09](lessons/09-receipt.md) |
| 검산 | cross-check | 단가와 수량으로 합계를 다시 계산해 읽은 값과 대조합니다. | [09](lessons/09-receipt.md) |
