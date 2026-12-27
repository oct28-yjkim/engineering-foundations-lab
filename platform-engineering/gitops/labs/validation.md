# GitOps와 지속적 배포 실습 검증

[과정으로 돌아가기](../README.md) · [실행 코드](gitops_lab.py) · [경계값 테스트](test_gitops.py)

2026년 12월 27일 Ubuntu WSL에서 Python 3.12.3로 확인했습니다. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다. 원격 서비스의 성능, 장애 빈도, 정책 전파 시간은 측정 범위에서 제외합니다.

| 강의 | 첫 실행 | 비교 실행 |
| --- | --- | --- |
| [배포 허용 여부](../lessons/01-promotion.md) | `tag=v2 decision=allow` | `tag=v2 decision=hold` |
| [변경할 클러스터](../lessons/02-fleet.md) | `targets=1 change=- test=v1` | `targets=2 change=west test=v1` |
| [진행·보류·중단](../lessons/03-gate.md) | `candidate=0 errors=0 decision=pause` | `candidate=100 errors=5 decision=abort` |

03강은 실패 수를 직접 지정해 보류·승인·중단과 잘못된 입력 거절을 추가로 검사합니다.

Lesson 03 also checks pause, approval, abort and invalid input using explicit failure counts.

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 실행 결과 확인하기</summary>

**실습 목표** 세 강의에서 입력별 기대값과 실제 출력을 대조합니다.

1. **Skydive에 요청** “위 표에서 두 출력이 달라진 조건을 하나씩 질문해 줘.”
2. **직접 실습** 단위 테스트와 공통 실행기를 실행하고 실패한 강의 번호와 첫 불일치 값을 기록합니다.
3. **결과 확인** 각 강의에서 명령 두 개가 통과하고 출력 불일치가 없는지 확인합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 아래 명령으로 다시 검사합니다. 첫 명령은 단위 테스트, 마지막 명령은 저장소의 [공통 실행기](../../../foundations/lab-standard.md)로 본문의 출력을 검사합니다.

```bash
python3 -B -m unittest discover -s platform-engineering/gitops/labs -p 'test_*.py'
python3 scripts/lab_run.py platform-engineering/gitops
```

입력은 프로세스 안에서 생성됩니다. 프로세스 종료 후 별도로 삭제할 실습 자원은 없습니다.
