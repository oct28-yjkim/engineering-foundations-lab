# 실행 검증 범위

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 홈](../README.md)

2026-12-06, 클라우드 컨테이너(Python 3.12)에서 확인했습니다. 같은 날 공통 러너(`python3 scripts/lab_run.py ai-mlops/gpu-capacity-planning`, Python 3.13)로 00~04 강의 블록을 다시 실행해 예상 출력을 실측값으로 채웠습니다(AWS 계정·Hugging Face 블록은 `skip`).

| LAB | 상태 | 확인한 내용 |
| --- | --- | --- |
| 00 결정표 | 해당 없음 | 표 채우기 연습 |
| 01 사양 비교 | 실행함 | `prices.py` 출력의 GPU 수·GPU 메모리 열로 비교 |
| 02 sizing.py | 실행함 | Llama 3.3 70B 4K 요청 1건 KV 1.34 GB(공식 2×80×8×128×4096×2), 8K×32 합계 238.5 GB, Qwen3-8B 전체 학습 131 GB + 여유, L40S 48GB의 Qwen3-8B KV 약 182K 토큰 (튜토리얼의 "약 17만 토큰"과 같은 범위) |
| 03 prices.py | 실행함 | us-east-2·ap-northeast-2 오퍼 파일(게시 2026-12-03T19:01:39Z)에서 본문 요금표 생성 |
| 04 cb_probe.py | 일부 실행 | `--mock 13`으로 이진 탐색 6회 확인. 실제 AWS 조회는 계정이 없어 미실행 |
| 04 Spot placement score | 실행 못 함 | AWS 계정 없음 |

알려진 차이: 튜토리얼 가속기 선택 가이드 4절의 "Llama 3.3 70B 요청 1건당 1.07 GB(4K)" 표는 공식대로 계산하면 1.34 GB입니다. 이 코스는 공식 계산값을 씁니다.

추가 메모:

- 02의 5-5(Hugging Face `config.json` 내려받기)는 이 컨테이너에서 huggingface.co가 막혀 있어, 같은 필드(층 28, KV head 8, head_dim 128)로 만든 로컬 config로 `--config` 경로만 확인했습니다.
- 03의 리전 비교(`join`)와 한 달 비용 계산 출력은 본문 그대로 실행해 확인했습니다.
- 04의 `--mock 0`(조회 6회, 없음)과 `--mock 64`(조회 7회)로 경계 동작을 확인했습니다.
