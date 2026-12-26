# GCP 운영 심화 검증 범위

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

- 목적은 [08~21강](../README.md)의 예제 입력, 실패 조건, 복구 결과를 재현하는 것입니다.
- 관련 강의는 [08강](../lessons/08-rollout.md), [13강](../lessons/13-schema.md), [21강](../lessons/21-incident.md)입니다.
- 실행 환경은 Windows의 CPython 3.12.14, 루프백 HTTP와 인메모리 SQLite입니다. [선택 환경 구조](../practice.md)는 별도입니다.
- 제약은 시간과 경로 선택을 단순화한 모형입니다. GCP 실계정, 실제 쿠버네티스 배포, 리전별 장애 전환 시간은 이 기록의 범위 밖입니다.

## 2026-12-13 로컬 검산

저장소 루트에서 아래 두 명령으로 전체 예제와 회귀 검사를 재실행합니다.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py all
python3 -B -m unittest discover -s managed-cloud/gcp-reliability/labs -p 'test_*.py'
```

| 대상 | 확인한 결과 | 범위 |
| --- | --- | --- |
| 08 | 200, 503, 200에서 200, 200, 200으로 변경 | 한 HTTP 서버의 준비 상태를 요청 전에 지정 |
| 12 | 연결 여유 5, −5, −15개, 풀 축소 후 3개 | 동시 최대 수요의 산술 계산 |
| 13 | 이름 변경 후 구버전 오류, 복원 후 42번 tea와 43번 coffee 일치 | 메모리 DB에서 실제 SQL 실행 |
| 15 | 2건 1,400원과 1건 700원 | 응답 유실을 가정하고 실제 두 번 쓰기 |
| 21 | 개선 후 올바른 조회 3건, 오류 0건, 저장 1건 | 두 실험의 결과를 합쳐 확인 |

단위 테스트 14개가 통과했습니다. 선택 실습의 Bash 구문, YAML 구조와 내장 Python 구문은 정적으로 확인합니다. Kubernetes 실측을 추가할 때는 컨텍스트 유형, 버전, 요청 수, 버전별 응답과 정리 결과를 같이 기록하세요.
