# RAG 평가 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

- **목적** · 고정된 문서와 답에 대한 세 가지 판정을 독립적인 기댓값과 대조합니다.
- **관련 강의** · [강의와 실습 순서](../README.md)
- **구조** · 2026-12-13, Ubuntu(WSL) Python 3.12.3. 강의마다 같은 PC에서 별도 명령으로 실행했습니다.
- **제약** · AWS 리소스를 생성하거나 외부 서비스를 호출하지 않았습니다. 표의 값은 로컬 예제의 결과입니다.

| 강의 | 확인한 결과 | 범위 |
| --- | --- | --- |
| 00 | 네 사례 중 정답 2개, 근거와 인용까지 맞은 답 1개 | 수동으로 표시한 문장과 정답의 규칙 비교 |
| 01 | 행사 후보 2건, 버전 2의 후보 1건, 버전 3의 후보 0건 | [필터 테스트](test_policy_filter.py)와 Botocore 1.40.76의 RetrievalFilter 형식 검증 |

## 다시 확인하기

저장소 최상위 폴더에서 실행합니다. 첫 명령은 표준 라이브러리만 사용합니다. 두 번째는 [공통 러너](../../../foundations/lab-standard.md) 환경이 필요합니다.

```bash
python3 -B -m unittest discover -s ai-agents/rag-evaluation/labs -p 'test_*.py'
python3 -B scripts/lab_run.py ai-agents/rag-evaluation
```

단위 테스트 8개와 강의의 명령 블록 4개가 통과했습니다. 예상 출력은 공통 러너로 채운 뒤 다시 실행해 대조했습니다. 출력 불일치, 실행 실패와 건너뛴 블록은 모두 0개입니다. Windows의 Python 3.12.14에서도 단위 테스트를 실행했습니다.
