# 08. 정상 → 사건 → 복구의 증거 완성

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 사건 전후의 동일 요청 → 회복을 입증하는 응답과 지표

1. **Skydive에 요청** “이 문서에서 ‘사건 전후의 동일 요청’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **회복을 입증하는 응답과 지표**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 같은 입력으로 재시도했을 때 어떤 지표와 결과가 돌아와야 회복을 인정할 수 있나요?

실행기 계획 · 기본 제외 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 프로파일링](07-profiling.md) · [목록](README.md) · [다음: 평가·제출](../assessment.md)

GPU 지표 수집이 끊긴 경우와 서버가 요청을 거부한 경우를 각각 재현합니다. 두 경우 모두 복구한 뒤 같은 입력으로 정상 동작을 확인해야 합니다. 먼저 [04의 정상 서빙](04-serving.md)을 확인합니다. 오류 상태를 고의로 만들기 전에 부하·원복 조건을 기록합니다.

## 사건 A. GPU 유휴와 수집 단절 구별

[05](05-metrics.md)의 exporter·Prometheus·Grafana와 모델 서버 하나를 기동합니다. 터미널 B는 90초 nvidia-smi+서버 metrics 수집, C는 60초 c1 부하로 설정합니다.

모델 요청이 정상일 때 별도 터미널에서:

<!-- lab: paid tier=gpu -->
```bash
docker pause gpu-lab-dcgm
```

약 15초 동안 target의 scrape timeout/`up=0`, GPU field의 마지막 표본 시각, nvidia-smi·모델 정상 응답을 대조합니다. **pause 직후 마지막 gauge 값이 즉시 0이 되지는 않습니다.** 다음 scrape 실패와 stale 처리 시점을 봅니다. 그 뒤 반드시 원복합니다.

<!-- lab: paid tier=gpu -->
```bash
docker unpause gpu-lab-dcgm
curl --fail http://127.0.0.1:19400/metrics
curl --fail -G http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=up{job="dcgm"}'
```

`up=1`뿐 아니라 필수 UUID/field와 정상 모델 출력이 유지되는지 봅니다. pause는 `--rm` 컨테이너를 삭제하지 않으므로 같은 설정으로 복구합니다. Grafana의 no-data와 0을 구별하고, 실제 알림 전달은 별도 Alertmanager/receiver가 없는 기본 구성에서 검증했다고 쓰지 않습니다.

## 사건 B. TEI 요청 상한 위반과 정상 복구

vLLM을 종료하고 [04 설정](04-serving.md)의 TEI를 실행합니다. max-client-batch-size는 8입니다. 정상 batch=2를 다시 확인한 뒤 합성 batch=9 한 건만 전송합니다.

<!-- lab: paid tier=gpu -->
```bash
"$PY" -c 'import json; json.dump({"inputs":["A cat sleeps."]*9,"truncate":False},open("results/08-too-many.json","w"))'
curl --silent --show-error --max-time 20 -o "$LAB_RESULTS/08-error-body.json" -w '%{http_code}\n' http://127.0.0.1:18352/embed -H 'Content-Type: application/json' --data-binary @"$LAB_RESULTS/08-too-many.json"
"$PY" scripts/http_load.py --kind tei --url http://127.0.0.1:18352 --batch 2 --seconds 5 --max-requests 10 --output "$LAB_RESULTS/08-recovered.json"
```

HTTP 오류 body·상태 코드·server validation 지표와 GPU activity를 함께 기록합니다. 버전별 정확한 오류 코드는 실측합니다. 이 사건은 **입력 validation 거부**이며 GPU OOM·GPU 포화 재현이 아닙니다. 정상 batch로 되돌린 뒤 출력 count/차원/norm·성공 수를 검산합니다.

TEI를 실행할 수 없으면 [02의 CPU 공급 지연](02-cuda-load.md)을 두 번째 사건으로 선택합니다. 작은 환경에서 queue 포화가 재현되지 않아도 부하를 무제한 늘리지 않습니다.

## 제출과 정리

[보고서 양식](../templates/experiment-report.md)에 다음을 연결합니다.

1. OS·GPU·driver/runtime·모델 revision·서버 인자·실제 image digest.
2. 같은 fixture의 기준선/사건/원복과 UTC 측정 창.
3. client 성공/오류·처리량·지연, server queue/작업량, GPU activity/VRAM.
4. 경쟁 가설 두 개, 원인을 가른 관측, 실행하지 못한 항목.
5. GPU 공유/분할·profiler의 지원 조건과 현재 결과.

<!-- lab: paid tier=gpu -->
```bash
docker unpause gpu-lab-dcgm
docker stop gpu-lab-tei gpu-lab-grafana gpu-lab-prometheus gpu-lab-dcgm
nvidia-smi
```

이미 종료되었거나 pause되지 않은 이름의 오류는 상태를 확인하고 구별합니다. 시작하지 않은 컨테이너는 정리 목록에서 제외합니다. vLLM은 A 터미널에서 `Ctrl+C`. 결과·모델 cache는 보존되며 image나 다른 사용자의 컨테이너를 삭제하지 않습니다.

**완료:** [평가표](../assessment.md)로 정상 기능·관측·제약·두 사건·복구를 점검한 뒤 [14모듈 심화](../curriculum.md)로 이어갑니다.
