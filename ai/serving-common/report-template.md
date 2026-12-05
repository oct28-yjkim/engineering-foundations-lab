# 추론 실습 보고서

- LAB / 날짜 / 상태: 조사, 정상 실측, 사건 재현, 복구 확인 중 하나
- Git commit / dirty 여부:
- OS·WSL 여부 / CPU·RAM / GPU·VRAM·driver:
- engine/chart/image digest / Kubernetes context·namespace:
- model 원본·revision / tokenizer·config·weights SHA256:
- 요청 prompt hash / 출력 상한 / seed / concurrency / 측정 횟수:
- 가설과 독립 기대 결과:

| 단계 | 성공/실패 수 | 지연·token/s | GPU·queue·KV 신호 | 출력 검증 |
| --- | --- | --- | --- | --- |
| 정상 기준선 | | | | |
| 변경 또는 사건 | | | | |
| 원복 후 동일 입력 | | | | |

- 한 번에 바꾼 설정과 diff:
- 경쟁 원인 2개와 둘을 구분한 관측:
- 조치 / 부작용 / rollback:
- 새 요청 회복과 진행 중 요청의 손실 여부:
- 소스 파일·함수·commit과 관측의 연결:
- 미검증 범위 / 다음 실험:

로그와 metric 파일은 `runs/`에 둡니다. 임의 생성 로그를 실측으로 제출하지 않습니다. client latency만으로 KV cache hit 또는 GPU 병목을 확정하지 않습니다.
