# 학습자료 편집과 게시

글을 시작할 때는 [기술 글쓰기](../foundations/README.md), [글 유형별 예시](../foundations/learning-management.md), [초안](../foundations/registration-template.md)을 참고합니다. 원고와 검증 기록은 아래 위치에서 관리합니다.

| 추가할 자료 | 수정할 원본 | 확인할 내용 |
| --- | --- | --- |
| 분야·과정 | 분야 소개, 과정의 `README.md` 또는 `learning-path.md`, [전체 학습 지도](../STUDY_GUIDE.md) | 대상, 선수 지식, 첫 질문과 글, 준비물, 읽는 순서, 완료 기준 |
| 강의 | 해당 과정의 `lessons/번호-주제.md` | 제목, 질문과 답, 재현할 예시, 해석과 한계, 앞뒤 글 링크 |
| 공통 설명 | 여러 강의에서 연결할 문서 한 곳 | 대표 설명과 예시, 필요한 강의에서 해당 절로 연결 |
| 실습 | 과정의 `labs/README.md`, `labs/lab.yaml` | 실행 위치, 환경·버전, 예상 결과, 정리 방법, 비용·권한과 주의점 |
| 검증 기록 | `labs/validation.md` 또는 실험 원자료 | 확인일, 실측 범위, 수치·단위와 조건, 판정, 미확인 범위 |
| 개념·학습 경로 | [지식 관리 지침](../knowledge/README.md) | 중복 표기, 관계의 방향, 근거와 적용 범위, Pages 검증 결과 |

과정은 지도 표의 한 행에 과정명과 링크, 질문과 첫 글 링크, 실습 준비를 적습니다. [목록 생성기](../scripts/lab/catalog.py)는 이 표와 숫자로 시작하는 강의 파일, 운영 종료 전 실습 설정을 따로 읽습니다. 여러 과정이 환경을 공유하면 각 목록의 개수가 다를 수 있습니다.

실측 근거는 `status.evidence`에 연결하고, 강의마다 비용이나 검증 범위가 다르면 `lessons` 아래 해당 번호에 표시합니다. 직접 측정한 값과 제공된 기록의 분석 결과를 구분합니다. 진행 상태와 검토 일정은 변경 요청에서 관리합니다.

## 검토하고 게시하기

- [ ] 기존 글과 중복되는지 확인하고 관련 과정과 다음 질문에서 연결합니다.
- [ ] 변경한 예제를 확인하고 공개할 출력에서 민감한 값을 제거합니다.
- [ ] 내부 링크 검사와 사이트 빌드 결과를 확인합니다. 실습을 변경했으면 관련 실습 검사도 확인합니다.
- [ ] 기본 브랜치에 반영한 커밋과 Pages 배포 결과를 대조합니다.
- [ ] [공개 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/foundations/catalog/)에서 해당 글을 검색해 본문과 다음 글 링크를 확인합니다.

[강의 표준](../foundations/lesson-standard.md) · [용어](../foundations/terminology.md) · [그림](../foundations/diagram-standard.md) · [실습 표준](../foundations/lab-standard.md) · [실습 운영](../foundations/lab-operations.md)
