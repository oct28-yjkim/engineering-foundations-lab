# 학습 지식 관리

[개념별 학습 경로](https://oct28-yjkim.github.io/engineering-foundations-lab/knowledge/) · [배포 파일 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/knowledge/v1/manifest.json) · [편집과 게시](../.github/CONTRIBUTING.md)

이 폴더는 여러 과정에 흩어진 설명, 실습, 비교 자료와 면접 문제를 **같은 질문으로 연결하는 규칙**을 관리합니다. 온톨로지 기술 자체를 배우려면 [온톨로지 강의](../ai-agents/ontology/README.md)를 참고하세요.

예를 들어 ‘주문 응답이 사라지면 어떤 키로 다시 보낼까?’라는 질문은 [재시도의 원리](../observability/distributed-performance/lessons/11-retries.md), [주문 키 실습](../managed-cloud/gcp-reliability/lessons/15-retry.md), [이벤트 중복 처리](../managed-cloud/aws-reliability/lessons/26-outbox.md), [문자 발송 면접](../job-interview/system-design/posts/01-notifications.md)으로 이어집니다. 실습 환경과 한계를 함께 읽어야 로컬 결과를 외부 발송 보장으로 오해하지 않습니다.

## 무엇을 어디에서 고치나요?

| 바꾸려는 내용 | 관리하는 원본 |
| --- | --- |
| 제목, 본문, 실행 절차와 결과 | 과정의 Markdown, 실습 코드, `labs/lab.yaml`, `labs/validation.md` |
| 과정명, 첫 질문, 첫 글 | [전체 학습 지도](../STUDY_GUIDE.md) |
| 개념의 고유 ID, 대표어, 별칭, 학습 질문, 선행 개념, 설명의 한계 | [concepts.yaml](concepts.yaml) |
| 추천 순서, 글의 역할, 핵심 내용, 검증 환경과 출처 | [mappings.yaml](mappings.yaml) |
| 클래스와 관계의 의미 | [ontology.ttl](ontology.ttl) |
| RDF 데이터의 필수값과 범위 | [shapes.ttl](shapes.ttl) |
| 검색 예시와 배포 전 질의 검사 | [queries/path.rq](queries/path.rq) |
| 공개 페이지 안내문 | [index.md](index.md) · 두 주석 위치에 경로와 내려받기 링크가 생성됩니다. |
| 추출·검증·내보내기 | [원본 처리](../scripts/knowledge/source.py) · [그래프 생성](../scripts/knowledge/build.py) · [회귀 검사](../scripts/lab/test_knowledge.py) |

**Git에서 위 원본을 관리합니다.** `dist/knowledge/v1/`, `.site-src/`, `site/`는 매번 생성하므로 직접 편집하거나 원본 브랜치에 커밋하지 않습니다. 실습 명령과 글 제목을 별도로 복제하지 않습니다. 실행 결과는 검증 기록에 남기고 경로에는 해당 결과의 짧은 해석을 적습니다.

## 글 한 편을 추가하거나 수정할 때

1. **글 작성자**가 독자의 질문에 답하는 글을 작성하고 용어 표와 실습 기록을 갱신합니다. 기존 개념이 있는지 ID, 대표어와 별칭으로 찾습니다. 강의 수나 검색어 후보를 수동으로 갱신할 필요는 없습니다.
2. **경로 편집자**가 기존 개념에 글을 연결하거나 새 개념을 정의합니다. 한 사람이 두 역할을 맡아도 됩니다. 짧게 언급만 한 글은 자동 후보로 남겨 둡니다.
3. **검토자**는 변경 요청에서 관계의 방향, 근거가 실제로 뒷받침하는 조건, 결과와 한계, 공개 범위를 대조합니다. 원문·코드·버전·공식 지침이 바뀌면 연결된 항목을 같은 변경에서 다시 확인합니다. 실습 재검토 시점은 각 `lab.yaml`의 `review_by`를 따릅니다.
4. **게시 담당자**는 검사 결과를 확인한 후 기본 브랜치에 반영합니다. 배포 뒤 파일 목록의 `sourceCommit`과 기본 브랜치 커밋을 대조하고 바뀐 경로와 근거를 열어 봅니다.

### 새 개념과 관계 작성 예시

아래는 기존 항목의 구조를 줄여 보인 예시입니다. 같은 ID를 중복 등록하지 마세요.

```yaml
# concepts.yaml
- id: distributed.idempotency
  label: 멱등성
  aliases: [idempotency, 중복 처리 방지]
  question: 같은 주문을 재시도하면 몇 건이 남을까요?
  boundary: 외부 문자 업체의 중복 판별은 따로 확인합니다.
```

```yaml
# mappings.yaml
distributed.idempotency:
  - role: explains
    doc: observability/distributed-performance/lessons/11-retries.md
    match: 동일 요청을 반복해도
    point: 요청 횟수와 업무 효과를 구별합니다.
```

- ID는 영문 소문자로 시작하고 소문자, 숫자, 점, 하이픈을 씁니다. 글 이동이나 개명에도 유지합니다. 다른 뜻에 재사용하지 않습니다. 병합과 폐기 때는 참조하는 `requires`와 매핑을 모두 옮기고 변경 요청에 이전 ID와 대체 ID를 남깁니다.
- `aliases`가 없으면 빈 목록을 씁니다. 같은 뜻의 한·영 표기는 한 ID에 둡니다. 의미가 다른 ‘토큰’은 분야별 ID를 유지합니다. `lookup`에서 같은 별칭에 여러 ID가 나오면 문맥을 먼저 선택합니다.
- `requires`는 지금 개념을 이해하기 전에 필요한 개념 ID 목록입니다. 예를 들어 `aws.sqs.visibility-timeout`에는 `[aws.sqs]`를 둡니다. 추천 순서는 `mappings.yaml`의 목록 순서입니다. 필수 선행 관계에 순환이 있으면 빌드가 중단됩니다.
- 각 개념에는 `explains`가 하나 이상 필요합니다. `applies`는 적용 사례, `practices`는 연습 문제, `compares`는 비교, `followUp`은 다음 읽을거리입니다. 글에서 개념으로 향하는 관계입니다. 한 경로의 동일 글과 역할 조합은 한 번만 등록합니다.
- `doc`은 카탈로그의 글이나 클라우드 서비스 대응표 경로입니다. `match`는 그 파일에서 한 행만 찾아야 합니다. 줄 번호는 빌드가 계산합니다. 근거가 사라지면 원문과 주장을 재검토한 다음 수정합니다.
- 실습의 `check`에는 실행 범위 `scope`, 인용부호로 감싼 날짜 `asOf`, 관측 결과 `result`, 같은 과정의 `labs/validation.md` 경로 `source`와 `match`를 적습니다. 선택적인 `code`는 해당 과정의 `labs/` 바로 아래 Python 파일을 지원합니다. 다른 형식은 허용 범위와 검사를 함께 확장합니다.
- 개념의 `limitSource`는 검증 기록이나 실습 설정에서 한계를 확인하는 `source`와 `match`입니다. 선택적인 `reference`는 경로의 모든 글이 인용하는 공통 HTTPS URL입니다. 본문에 없는 참고 자료를 자동으로 결론의 근거로 쓰지 않습니다.

## 자동 추출과 검증

[Pages 작업](../.github/workflows/pages.yml)에서 문서 링크 검사 후 [사이트 준비](../scripts/prepare_site.py)를 실행합니다. [카탈로그](../scripts/lab/catalog.py)를 한 번 생성하고 동일한 자료를 그래프와 학습자료 목록에 사용합니다. 사전의 ‘용어 / 영문 / 쉬운 말 / 강의’ 표와 글의 첫 열이 ‘용어’인 표에서 `candidateTerm`을 수집합니다. 후보는 검색용 문자열입니다. 설명과 선수 관계는 편집한 원본에서만 만듭니다.

- **배포 차단**　YAML 키와 개념 ID 중복, 미등록 필드, 잘못된 경로, 모호한 근거 구절, 선행 관계 오류, SHACL 위반, SPARQL 조회 누락, 두 RDF 출력 형식의 트리플 불일치가 있으면 생성 단계가 실패합니다. 이후 MkDocs 엄격 빌드도 통과해야 합니다.
- **보완 대상**　실측 상태인데 등록된 근거 링크가 없는 환경은 검증 보고서의 `measuredLabsWithoutEvidenceLink`에 남습니다. 기존 기록을 찾아 확인하고 실제로 검증한 범위만 연결합니다. 자동 검사는 글의 사실 여부와 외부 URL의 최신성을 판단하지 않습니다.
- **공개 경계**　이 저장소의 Git 이력 자체가 공개됩니다. 실계정 식별자, 사내 정책, 비밀값, 내부 주소와 원본 운영 로그는 커밋하지 않습니다. 별도 권한의 저장소에서 개념 ID만 공유합니다. 빌드는 `knowledge/`와 `dist/`를 통째로 복사하지 않으며 생성한 안내 페이지와 지정된 여섯 파일만 해당 공개 경로에 씁니다.

### 로컬 확인

저장소 최상위에서 Python 3.13 가상 환경을 사용합니다. Windows에서 실행 파일 이름이 `python` 또는 `py`라면 명령의 `python3` 부분을 바꿉니다.

```bash
python3 -m pip install -r requirements-docs.txt
python3 scripts/check_links.py
python3 -B -m unittest discover -s scripts/lab -p 'test_knowledge.py'
python3 scripts/prepare_site.py
python3 -m mkdocs build --strict
```

[LAB 작업](../.github/workflows/labs.yml)은 변경 요청과 기본 브랜치에서 원본 검사 테스트를 실행합니다. Pages도 변경 요청에서 그래프 생성과 사이트 빌드를 확인합니다. 공개 배포는 기존 Pages 작업이 `main`에서 성공한 경우에만 `gh-pages` 브랜치로 진행합니다.

## 공개 데이터 읽기와 복구

[manifest.json](https://oct28-yjkim.github.io/engineering-foundations-lab/knowledge/v1/manifest.json)의 `version`, `sourceCommit`, `generatedAt`, `counts`, `files`를 먼저 확인합니다. 각 파일의 주소, 바이트 수, SHA-256이 있습니다. 캐시가 섞이면 파일 목록을 다시 확인하고 같은 배포의 파일끼리 비교합니다.

| 파일 | 용도 |
| --- | --- |
| `concepts.json` | `lookup`으로 별칭을 ID 목록으로 변환한 뒤 `concepts`에서 질문, 설명 범위, 순서와 근거를 읽습니다. 별칭 검색은 NFKC, casefold, 연속 공백 정리를 적용합니다. |
| `ontology.ttl` | 클래스와 관계의 의미를 정의합니다. |
| `knowledge-graph.ttl`, `knowledge.jsonld` | 같은 공개 그래프의 두 표현입니다. 과정 실습 등급은 개별 강의의 검증 결과와 구분합니다. |
| `validation-report.json` | 생성 검사 결과와 실측 근거 링크 보완 대상을 확인합니다. |

예를 들어 로컬에서 영어 별칭으로 조회하면 발행된 데이터가 가리키는 글과 근거를 확인할 수 있습니다.

```python
from pathlib import Path
from rdflib import Graph, Literal

graph = Graph().parse("dist/knowledge/v1/knowledge-graph.ttl", format="turtle")
query = Path("knowledge/queries/path.rq").read_text(encoding="utf-8")
for row in graph.query(query, initBindings={"search": Literal("visibility timeout")}):
    print(row.position, row.doc, row.scope, row.proof)
```

기존 의미를 유지하는 자료 추가는 `v1`에 반영합니다. 필드 삭제, ID 체계나 관계 의미의 호환되지 않는 변경은 새 버전 경로와 이전 안내를 준비한 뒤 반영합니다. 잘못된 배포는 원인 커밋을 되돌리는 변경 요청이나 수정 커밋으로 복구합니다. Git 기록을 기준으로 다시 빌드하고 Pages 배포와 파일 해시를 확인합니다. 생성 시각이나 직렬화 순서가 달라질 수 있으므로 재빌드 간 의미 비교는 트리플을 기준으로 합니다.
