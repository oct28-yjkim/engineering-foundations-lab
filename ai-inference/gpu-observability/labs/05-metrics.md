# 05. 부하 → DCGM·Prometheus → Grafana 연결

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 시각에 발생한 부하 → 원본 지표와 대시보드 사이에서 누락된 표본

1. **Skydive에 요청** “이 문서에서 ‘같은 시각에 발생한 부하’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **원본 지표와 대시보드 사이에서 누락된 표본**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** Grafana에 값이 비면 GPU에서 대시보드까지 어느 지점을 먼저 대조할까요?

실행기 계획 · 기본 제외 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 서빙](04-serving.md) · [목록](README.md) · [다음: 공유·분할](06-sharing.md)

GPU에 작업을 하나 실행하고 같은 장치의 값이 명령줄에서 Grafana 화면까지 어떻게 전달되는지 확인합니다. 수집기가 내보낸 원래 값과 Prometheus에 저장된 시계열을 차례로 대조합니다.

이 구성은 **Linux host network가 있는 Docker Engine**용입니다. WSL Ubuntu 내부 Engine도 이 경로를 사용합니다. Windows native 컨테이너·Docker Desktop의 bridge 주소에 그대로 적용하지 않습니다. 서버와 관측 포트는 loopback에 둡니다.

## 1. 제한된 필드로 exporter 시작

[00의 환경 변수](00-prepare.md)를 설정하고 다음을 실행합니다.

<!-- lab: paid tier=gpu -->
```bash
export DCGM_IMAGE=nvcr.io/nvidia/k8s/dcgm-exporter@sha256:148b0c025e5f2850256816fa33754fbf4733b7a086697a95613fc0ba3db5b003
docker run -d --rm --name gpu-lab-dcgm --gpus all --cap-add SYS_ADMIN -p 127.0.0.1:19400:9400 -v "$PWD/monitoring/dcgm-fields.csv:/etc/dcgm-exporter/lab.csv:ro" "$DCGM_IMAGE" -f /etc/dcgm-exporter/lab.csv --collect-interval 1000
docker logs gpu-lab-dcgm
curl --fail http://127.0.0.1:19400/metrics
```

NVIDIA 공식 [설치 예시](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html)의 GPU·권한 요구를 사용합니다. DCGM 4.6.1 / exporter 4.8.4에서 확인한 image입니다. WSL은 DCGM의 native Linux/full passthrough 공식 지원 경로와 다릅니다. **현재 RTX 3050 WSL에서는 이 기본 필드가 실제 나왔지만 profiling counter 지원은 없었습니다.** 기본 필드 성공을 모든 WSL·모든 field 지원으로 확대하지 않습니다.

NVLink/ECC/메모리 온도의 0은 이 장치에서 실제 정상 측정이라는 증거가 아닙니다. 제공 CSV는 확인할 기본 field만 선택합니다. exporter가 안 되면 [01의 nvidia-smi 수집](01-baseline.md)과 서버 metrics로 계속 진행하고 DCGM은 실패/미지원으로 남깁니다.

## 2. Prometheus와 Grafana 시작

작은 로컬 재현용 고정 버전입니다. 운영 배포·보안 패치 최신성을 의미하지 않습니다. [Prometheus release](https://github.com/prometheus/prometheus/releases/tag/v3.2.1), [Grafana release](https://github.com/grafana/grafana/releases/tag/v11.6.0).

<!-- lab: paid tier=gpu -->
```bash
docker run --rm --entrypoint promtool -v "$PWD/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro" prom/prometheus:v3.2.1 check config /etc/prometheus/prometheus.yml
docker run -d --rm --name gpu-lab-prometheus --network host -v "$PWD/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro" prom/prometheus:v3.2.1 --config.file=/etc/prometheus/prometheus.yml --web.listen-address=127.0.0.1:19090 --storage.tsdb.retention.time=2h
docker run -d --rm --name gpu-lab-grafana --network host -e GF_SERVER_HTTP_ADDR=127.0.0.1 -e GF_SERVER_HTTP_PORT=13000 -e GF_AUTH_ANONYMOUS_ENABLED=true -e GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer -e GF_ANALYTICS_REPORTING_ENABLED=false -v "$PWD/monitoring/provisioning:/etc/grafana/provisioning:ro" -v "$PWD/monitoring/dashboards:/var/lib/grafana/dashboards:ro" grafana/grafana:11.6.0
docker image inspect prom/prometheus:v3.2.1 grafana/grafana:11.6.0 --format '{{json .RepoDigests}}' > "$LAB_RESULTS/05-images.txt"
```

[Prometheus targets](http://127.0.0.1:19090/targets) → [GPU LAB 대시보드](http://127.0.0.1:13000/d/gpu-lab/gpu-lab) 순서로 확인합니다. 익명 권한은 로컬 viewer이며 운영 인증 구성이 아닙니다. 기본 관리자 계정은 이 LAB에 사용하지 않습니다. 컨테이너를 내리면 시계열·UI 수정이 사라집니다. 제출할 자료를 먼저 저장합니다.

vLLM·TEI를 둘 다 등록했으므로 실행하지 않은 서버의 `up=0`은 예상된 상태입니다. 실행 중인 job만 판단하고 실제 평가에서는 사용하지 않는 target을 설정에서 제외합니다.

## 3. 실제 부하를 겹쳐 보기

터미널 B에서:

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 90 --metrics-url http://127.0.0.1:19400/metrics --output "$LAB_RESULTS/05-dcgm"
```

C에서 [02의 compute](02-cuda-load.md)를 30초 실행해 GPU activity/VRAM/전력 변화를 확인합니다. 이어서 [04](04-serving.md)의 서버 하나와 동일한 client 부하를 다시 실행합니다. 서버가 정상인 경우에만 요청을 시작합니다.

대시보드는 GPU activity, VRAM, 전력, 온도, target up, vLLM 성공률·TTFT histogram p95, TEI request counter 변화율을 제공합니다. TEI request counter는 method label을 확인하고 client 성공률로 간주하지 않습니다. 없는 metric을 0으로 채우지 않습니다. 상세 패널은 [대시보드 설계](../dashboards.md)로 확장합니다.

<!-- lab: paid tier=gpu -->
```bash
curl --fail -G http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=up'
curl --fail -G http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=DCGM_FI_DEV_GPU_UTIL'
curl --fail -G http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=histogram_quantile(0.95, sum by (le) (rate(vllm:time_to_first_token_seconds_bucket[1m])))'
```

1분 rate에는 최소 두 표본과 충분한 요청이 필요합니다. 30초 smoke 뒤의 p95는 검산용입니다. 성능 비교는 관측 창을 늘리고 bucket·표본 수를 확인합니다. exporter 자체 수집은 1초, scrape는 5초이므로 kernel 하나의 타임라인은 [07](07-profiling.md)에서 봅니다.

## 4. 수집 단절 사건과 정리

[08의 복구 절차](08-recovery.md)로 모델 요청은 유지한 채 exporter만 잠시 중지·재시작합니다. 완료 후 **이 LAB이 만든 이름만** 종료합니다.

<!-- lab: paid tier=gpu -->
```bash
docker stop gpu-lab-grafana gpu-lab-prometheus gpu-lab-dcgm
```

**완료:** CLI→raw field→Prometheus query→Grafana의 같은 UUID/시각을 대조하고 metric 누락·0·target down을 구분합니다. Grafana 화면과 HTTP query 결과를 보고서에 남깁니다.
