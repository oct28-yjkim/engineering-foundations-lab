# GPU·모델 서버 운영 진단

[← 이 코스의 학습 순서·다음 단계](learning-path.md)

[시작](README.md) · [지표](metrics.md) · [대시보드](dashboards.md) · [실험 양식](templates/experiment-report.md)

## 첫 10분의 순서

1. **사용자 영향:** 어떤 모델/입력 길이/요청 유형의 지연·오류·완료율이 변했는지 확인.
2. **시점:** rollout·설정·트래픽·입력 분포·장치 상태 변경을 같은 시각축에 배치.
3. **수집 신뢰성:** raw metric·target up·기대 UUID·단위·reset·label 변경 확인.
4. **경로 분리:** client/gateway, queue/tokenizer, GPU inference, postprocess/downstream 중 느린 구간 확인.
5. **경쟁 가설:** 최소 두 원인을 구별할 관측을 선택. 높은 GPU activity만으로 자원 부족 확정 금지.
6. **제한된 조치:** 입력/동시성/batch/배포 등 한 변경과 원복을 기록.
7. **회복 검산:** 처음과 같은 workload로 정확성·품질·지연·오류·queue·누락/중복을 함께 재검증.

## 증상별 runbook

| 증상 | 경쟁 가설 | 원인을 가르는 관측 | 조치 후보와 회복 확인 |
| --- | --- | --- | --- |
| GPU activity 낮음 + 느린 응답 | CPU tokenizer·I/O·client 병목 / 낮은 수요 / 동기화 대기 | 제공 부하 vs server 도착률, CPU/throttle, queue, copy/kernel 공백 | 전처리/worker/입력 공급 한 조건 수정; 동일 부하의 지연·goodput 확인 |
| GPU activity 높음 + p95 상승 | 실제 포화 / 입력·출력 길이 증가 / 비효율 kernel | token 분포, running/waiting, profiler, 정상 기준선 | admission·batch·길이 정책·replica 검토; 품질/거부율·tail 함께 검증 |
| VRAM 높음 + activity 낮음 | weights/KV/cache 정상 보유 / 다른 process / 누수 | 모델 로드 전후, process UUID, live/reserved 반복 추세 | 필요한 경우 owner별 메모리 조정; 유휴 점유 자체를 장애로 삼지 않음 |
| CUDA OOM | batch/길이/KV 증가 / transient workspace / 다른 process / allocator 문제 | CUDA 예외, peak/live/reserved, GPU process, 입력·설정 | 부하/길이·동시성 원복 또는 검증된 설정 변경; 정상 출력·메모리 추세 재확인 |
| 파드 OOMKilled/exit | host RAM/cgroup 제한 / CUDA 오류에 따른 종료 | 파드 종료 사유·kernel/cgroup 로그·host RAM·CUDA 예외 | host와 device 원인에 맞는 조치; restart만으로 성공 판정 금지 |
| TTFT만 악화 | queue·긴 prefill / cold start / prefix cache 변화 / gateway buffering | client와 server TTFT, queue/prefill, cache·rollout | 발생 구간의 부하/설정 복귀; streaming과 정상 완료 확인 |
| ITL/TPOT 악화 | 높은 동시성 / 메모리 대역폭·통신 / scheduler 간섭 | 출력 event/token 분모, batch·DRAM·NCCL 타임라인 | 동시성/batch/parallel 전략 검토; 전체 goodput과 tail 비교 |
| embedding texts/s 정체 | tokenizer / 작은 batch / 긴 입력·padding / DB 인덱스 병목 | request/text/token 단위, queue, tokenize/inference, 인덱스 backlog | batch/length bucketing/앞뒤 pipeline 개선; 고유 ID·품질 재검산 |
| embedding HTTP 오류 증가 | 입력 validation / client batch 상한 / overload / runtime 실패 | HTTP client 기록, err 유형, 입력 길이, queue | 원인별 정상 입력/부하 복귀; TEI 서로 다른 분모로 오류율 계산 금지 |
| exporter up=1인데 GPU field 없음 | 미지원 GPU/MIG / collector 누락 / 권한/hostengine | raw HELP/TYPE, exporter log, 버전·지원표·UUID inventory | 설정/호환성 복구; 필수 field별 실제 표본 확인 |
| 온도 상승·clock 하락 | thermal 제한 / power 제한 / 정상 절전 상태 | 부하·clock reason·power·온도·device spec | 장치 담당 절차로 대응; 원인 확인 없는 power/clock 변경 금지 |
| Xid/ECC/장치 이탈 | hardware/driver/link 문제 / 이전 사건 잔존 | 새 log 시각·Xid 의미·ECC 증가·node/rank 영향 | workload 보호·담당 runbook; 재시작 후 정상 응답·장치 건강 별도 검산 |
| GPU 추가 후 더 느림 | 통신/NUMA / batch 부족 / rank·부하 불균형 | topology, rank별 시간, replica별 queue, GPU당 처리량 | replica와 TP 실험 분리; 동일 총 작업량·비용·tail 재비교 |

조치 후보는 자동 처방이 아닙니다. 모델별 지원 설정·버전을 확인하고 적용 범위를 제한합니다. Xid는 driver event와 공식 [Xid Errors](https://docs.nvidia.com/deploy/xid-errors/index.html)를 대조하며 코드 숫자의 대소로 심각도를 판단하지 않습니다.

## 세 가지 사건 카드

### A. “새 모델 배포 후 느려졌다”

- 정상 기준: 이전 revision, 동일 입력·동시성·cache 조건의 client/server 분포.
- 가설: 모델/dtype의 계산량 변화, cold start, tokenizer 변경, batch/KV 설정 회귀.
- 구별: 모델 로드 완료/compile 시간, 입력 token 분포, queue/prefill/decode와 GPU 타임라인.
- 조치: 검증된 모델 **및 tokenizer/설정** 조합으로 복귀하거나 warmup/readiness 조건 수정.
- 회복: 출력 계약·품질·지연·완료율·GPU당 비용 확인. 모델 파일만 돌려놓은 상태를 완전 복구로 가정하지 않음.

### B. “임베딩 배치를 키웠더니 일부 문서가 사라졌다”

- 정상 기준: 원문 ID→chunk ID→요청 ID→vector ID 원장과 예상 ID 집합.
- 가설: validation/길이 상한, timeout 재시도 중복/누락, downstream 인덱스 실패.
- 구별: client 완료 기록·TEI 오류·반환 수/차원·인덱스 성공 ID 집합의 차이.
- 조치: batch/길이 원복, 실패 ID만 멱등하게 재처리, 같은 모델 revision 유지.
- 회복: 총 응답 수보다 **고유 ID의 누락/중복·vector 품질·인덱스 상태**를 검산.

### C. “GPU 사용률이 갑자기 0이 됐다”

- 정상 기준: 실제 device UUID와 endpoint·collector·series.
- 가설: 유휴, process 종료, device 이탈, exporter 실패, label 변경, dashboard 쿼리 불일치.
- 구별: nvidia-smi와 프로세스·client 응답, raw metrics, up와 기대 UUID 목록.
- 조치: 문제 계층만 복구하고 모델/장치를 불필요하게 reset하지 않음.
- 회복: workload·GPU field·수집 coverage를 함께 확인. 그래프가 다시 그려진 것만으로 서비스 회복을 단정하지 않음.

## 사건 종료의 증거

조치 전후 동일 조건, 실패/timeout을 포함한 분모, 최소 표본 수, 품질 검산, backlog 회복, 남은 제약과 재발 탐지를 [보고서](templates/experiment-report.md)에 기록합니다. hardware 건강 진단·stress test는 추가 부하를 줄 수 있으므로 읽기 전용 monitoring과 구분하고 별도 환경에서 선택합니다.
