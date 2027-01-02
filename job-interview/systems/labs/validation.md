# 서점 장애 실습 검증 / Bookstore lab validation

2027-01-02 · WSL2 Linux 5.15.167.4 · Python 3.12.3 · Docker 28.0.1 · Compose 2.33.1

[실행 절차 / Reproduce](README.md) · [본문 / All cases](../README.md)

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 실측한 값과 모형에서 계산한 값을 구분합니다.

**Goal** Separate measurements from model outputs.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

| 사건 / Case | 관찰값 / Observed result | 검증 범위 / Scope |
| --- | --- | --- |
| 01 | 30 × 200 → 20 × 200 + 10 × 502 → 20 × 200 + 10 × 504 → 30 × 200 | Nginx 1.28.0, 세 포트 응답과 수량·합계 확인 / Checked all three ports and response bodies |
| 02 | DNS와 기본 조회 일치, 파일 조회 미일치, 주문 200 / DNS and default agree, files miss, HTTP 200 | 컨테이너 내 조회 출처 전환 / Per-command NSS selection |
| 03 | 1 MiB, 링크 수 1 → 0, 마지막 FD 해제 / One link to zero, handle closed | 임시 파일과 새 기록 / Temporary file and replacement log |
| 04 | CLOSE_WAIT 12, FD delta +12 → 0 | 한 프로세스의 루프백 / Single-process loopback |
| 05 | 1초 간격 두 표본 / Two samples one second apart | 직접 부하를 만들지 않음. 본문 수치는 가상 / Live sampling only, exercise trace is synthetic |
| 06 | active/idle/queue 0/2/0 → 2/0/4 → 0/2/0 | PHP-FPM 8.4.12, 본문 6건과 회복 확인 / Six responses and recovery |
| 07 | 8000 → 20 rows, loops=1, IDs 8000…7981 | MySQL 8.4.4, 임시 테이블 1만 행 / Temporary table of 10,000 rows |
| 08 | shared peak 100/s, max queue 18, complete 24 | 모의 계산, 재시도 없음 / Offline model without retries |

첫 실험에서는 한 대상이 자동으로 제외되어 30건이 모두 성공해도 복구가 확인되지 않았습니다. 현재는 교육용 설정에서 제외를 끄고 마지막 30건 중 세 포트가 모두 등장하는지 검사합니다. 이 설정은 운영 권장값이 아닙니다.

In the first trial, one target stayed out of rotation even though all 30 responses succeeded. The lab now disables passive exclusion for that target and checks all three ports during recovery. Keep this setting confined to the exercise.

검증 범위에는 실제 외부 서비스, 운영 데이터, 물리 서버 사이의 네트워크, 전력 손실, 운영 환경의 처리량 측정이 포함되지 않습니다.

These checks cover a small local environment. They do not measure production throughput, external dependencies, inter-host networking or power-loss recovery.
