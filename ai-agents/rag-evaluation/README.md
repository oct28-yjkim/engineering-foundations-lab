# RAG 평가 · 찾은 문장과 답이 맞는지 따로 확인하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [AI 에이전트](../README.md)

행사 상품의 반품 기한은 3일입니다. 챗봇이 배송 안내를 인용하면서 3일이라고 대답했습니다. 숫자를 맞혔다는 이유만으로 답변을 믿어도 될까요?

[00. 반품 규정을 찾았는데 챗봇은 왜 기한을 틀릴까요?](lessons/00-retrieval-and-answer.md)에서 같은 질문에 대한 답 네 개를 채점합니다. 검색 결과에 근거가 있었는지, 실제로 인용한 문장이 답을 뒷받침하는지, 숫자가 맞는지 손으로 먼저 표시해 보세요.

[01. 행사 도서의 반품 기한이 왜 다시 7일로 나올까요?](lessons/01-metadata.md)에서는 상품이 같아도 주문 시점의 규정에 따라 답이 달라지는 경우를 다룹니다. Bedrock Knowledge Bases의 필터 형식으로 후보를 좁히고 문서가 없을 때도 확인합니다.

## 실습 준비

[실습 파일을 내려받은 뒤](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 저장소 최상위 폴더에서 Python 3.9 이상으로 실행합니다. Windows는 `py -3`도 됩니다. 모델과 AWS 계정이 필요 없고 외부로 데이터를 보내지 않습니다.

```bash
python3 ai-agents/rag-evaluation/labs/evaluate.py
```

`lucky`와 `grounded`는 둘 다 정답입니다. 그중 근거까지 통과하는 행은 하나입니다. [짧은 예제](labs/basics.md) · [용어 사전](glossary.md) · [검증 기록](labs/validation.md)

## 다음 실험

같은 규정을 직접 나눠 검색하려면 [03강 문서 분할](../ai-engineering/lessons/03-chunking.md) → [04강 재순위](../ai-engineering/lessons/04-reranking.md) → [05강 검색과 인용 채점](../ai-engineering/lessons/05-evaluation.md)으로 이어집니다.

[Qdrant 검색](../../search/qdrant/learning-path.md)에서 같은 질문을 찾아보거나 [AWS 20 Bedrock](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md)으로 실제 답을 생성할 때도 검색 결과와 생성 결과를 함께 보관하세요. 클라우드 호출에는 별도 요금이 생길 수 있습니다.
