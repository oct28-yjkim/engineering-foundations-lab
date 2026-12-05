# GPU 관측 실험 보고서

[시작](../README.md) · [평가](../assessment.md)

## 1. 상태·질문

- 상태: 조사·설계 / 제공 기록 분석 / 정상 실측 / 사건 재현 / 회복 검증
- 핵심 질문·사용자 영향:
- 대상 owner·실습 범위·날짜/시간대:
- 측정하지 못한 구간:

## 2. 환경·계약

- GPU 모델/UUID·장수·MIG/공유·CPU/RAM/NUMA:
- OS·driver·CUDA runtime·framework·서버·exporter·Prometheus:
- model/tokenizer revision·dtype·image digest·실행 설정:
- 입력 fixture/hash·정답/품질 조건·길이·batch·동시성/요청률:
- warmup 조건·관측 시간·반복·중단 상한·원복:
- client/server 시간 경계·수집/scrape 간격·시계 차이:
- SLO/SLI·goodput·비용/energy 분모:
- 실행한 00–08 단계·부하 명령·관측 명령·실제 종료 상태:
- closed-loop/open-loop·요청 투입 창·drain 포함 여부·cache on/off:

## 3. 지표 계약

| 지표 | 의미·type·단위 | entity/labels·집계 | 수집 위치·실제 이름 | 누락/reset·지원 한계 |
| --- | --- | --- | --- | --- |
| | | | | |

## 4. 예상과 실제 증거

| 조건 | 제공/완료/실패/timeout 수 | 길이·batch·token/text 수 | 지연·표본 수 | GPU/CPU·메모리·queue | 품질·누락/중복 |
| --- | --- | --- | --- | --- | --- |
| 정상 기준선 | | | | | |
| 사건/변경 | | | | | |
| 원복/개선 후 | | | | | |

- 예상·근거:
- 실측 raw 파일·쿼리·로그·trace 위치:
- 반복 간 변동·누락·측정 영향:
- 미확정/추론:

| 실행 LAB | 부하 결과 | 같은 시간대 관측 | 해석할 비교 |
| --- | --- | --- | --- |
| 01–02 CUDA | gpu_load JSONL | observe samples.jsonl | idle/hold/compute/delay/copy |
| 03 임베딩 | embed_load JSONL | GPU·allocator·CPU | device/batch/길이 중 한 변수 |
| 04 서빙 | http_load JSON, 성공·오류·response_excerpt | raw /metrics + GPU | client E2E/첫 content와 server queue/TTFT |
| 05·08 수집·복구 | client 정상/실패와 원복 결과 | up·field·CLI·dashboard | 0/no-data/입력 거부 구별 |
| 06–07 공유·profiler | PID별 실행 로그·trace summary | 장치 전체와 process/instance | 귀속·격리·실제 kernel trace 유무 |

## 5. 원인 구별과 복구

- 가설 A / 가설 B:
- 두 가설을 구별한 관측:
- 소스/공식 문서와 실제 version의 연결:
- 적용한 변경 하나·부작용·원복 방법:
- 동일 입력의 정확성·품질·지연·오류·queue 재검증:
- 남은 비용/메모리/후속 작업:
- 알림·runbook·owner·재발 방지:

## 6. 전달

다른 사람이 다시 실행할 절차, 필요한 추가 장비/권한, 비밀을 제외한 설정, 예상 결과와 실제 실행 결과를 분리해 정리합니다. 가상/기대 수치는 실측 표에 넣지 않습니다.
