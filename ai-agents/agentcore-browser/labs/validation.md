# AgentCore Browser 검증 기록

[8강 목차](../README.md) · [실습 환경](../environment.md) · [실행기](run.py) · [단위 테스트](test_run.py)

2026년 12월 21일 · Windows, Python 3.12.14, Playwright 1.66.1, Chrome 158.0.8127.108, bedrock-agentcore 1.30.0, boto3 1.45.5

[가상 서점](bookshop.html) 한 페이지를 사용했습니다. 실습 명령은 저장소 최상위에서 실행합니다.

<!-- lab: skip reason="검증 환경과 동일한 Chrome과 선택 SDK를 설치한 경우 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py all --channel chrome --snapshot lab-workspaces/browser
python3 -B -m unittest discover -s ai-agents/agentcore-browser/labs -p 'test_*.py' -v
```

| 강의 | 로컬에서 확인한 값 |
| --- | --- |
| 01 | B-101은 7일, B-102는 3일 · [화면](lesson-01.png) |
| 02 | 로컬 탭 제목과 B-102, P2-v2, 3일, 16,000원 |
| 03 | B-999 조회에서 앞 주문 삭제와 저장 차단, B-102 재조회 성공 |
| 04 | 세션 A에 넣은 테스트 쿠키가 새 Chrome의 세션 B에 없음 |
| 05 | 16,000원 승인 뒤 17,000원으로 변경하면 저장 불가 · [화면](lesson-05.png) |
| 06 | 원래 순서 통과, 승인만 제거한 사본 재검토 |
| 07 | 존재하지 않는 주문에서 500ms 대기 시간 초과 후 로컬 브라우저 종료 |
| 08 | 모의 승인 후 저장 2회, 초안 1건 · [화면](lesson-08.png) |

단위 테스트 7개를 통과했습니다. 기본 Python만 있으면 순서 검사 4개와 연결·종료 예외 검사 2개를 실행하고 SDK 검사는 건너뜁니다. 선택 SDK 설치 시에는 Botocore Stubber로 시작·종료 요청을 가로채 매개변수를 검사하고 서명 헤더가 모의 CDP 연결에 전달되는지 확인합니다.

AWS 유료 세션, 실제 IAM 허용 여부, 원격 탭 연결, Live View 제어 전환, 프로필 복원, S3 녹화·재생, 실서비스 주문과 모델 호출은 확인 범위 밖입니다.
