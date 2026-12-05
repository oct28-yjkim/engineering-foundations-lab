# 환경 준비와 처음 모니터링하는 방법

[시작](README.md) · [지표](metrics.md) · [실습](labs/README.md)

복사해서 순서대로 실행하려면 **[00 환경](labs/00-prepare.md) → [01 기준선](labs/01-baseline.md) → [02 부하 생성](labs/02-cuda-load.md)**으로 시작합니다. [05](labs/05-metrics.md)에는 실제 수집 스택의 실행 명령·설정 파일이 있습니다. 이 문서는 설정의 원리와 대안을 설명합니다.

기본 실측은 **WSL2 Ubuntu 또는 native Linux GPU 호스트**를 기준으로 합니다. 이 문서는 드라이버·컨테이너·서버를 자동 설치하거나 클라우드를 생성하지 않습니다. [플랫폼·버전별 지원표](platforms.md)에서 Windows/WSL2의 실제 확인 결과를 보고, Linux DCGM·프로세스 지표·profiling 지원을 동일하다고 가정하지 않습니다.

## 1. 실험 원장

| 범주 | 기록할 값 |
| --- | --- |
| 하드웨어 | GPU 모델/UUID/VRAM·장수·MIG·공유 여부, CPU·RAM·NUMA·PCIe/NVLink |
| 소프트웨어 | OS/kernel·driver·CUDA runtime·PyTorch·vLLM/TEI/Triton·DCGM/exporter·Prometheus/Grafana |
| 배포 | 설치 package 버전 또는 image digest, 실행 인자, 컨테이너 GPU 노출, 호스트/Pod |
| 모델 | 모델 ID와 revision·tokenizer·dtype/quantization·최대 길이·메모리 설정 |
| workload | 입력 fixture/hash·길이 분포·동시성/요청률·출력 상한·warmup·측정 시간·반복 |
| 관측 계약 | 수집 간격·scrape 간격·시간대·타임스탬프·labels·누락·종료 조건 |

`nvidia-smi`의 CUDA Version은 드라이버가 지원하는 CUDA 버전을 나타내며 설치된 PyTorch runtime 버전을 그대로 의미하지 않습니다. 모델 크기만으로 VRAM 적합성을 보장하지 말고 weights 외의 KV·activation·workspace·여유 공간을 함께 확인합니다. [NVIDIA SMI 공식 문서](https://docs.nvidia.com/deploy/nvidia-smi/index.html)

## 2. CLI로 장치와 프로세스 확인

아래는 Linux shell 예시입니다. CLI 옵션/필드 지원은 설치한 버전의 help와 실제 출력을 기준으로 합니다.

```bash
nvidia-smi
nvidia-smi -L
nvidia-smi --help-query-gpu
nvidia-smi --query-gpu=timestamp,index,uuid,name,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw --format=csv
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_gpu_memory --format=csv
```

시계열을 60초만 저장합니다. `timeout`은 Linux 명령이며 이 명령의 시간 만료 종료 코드는 정상적인 수집 종료일 수 있습니다.

```bash
timeout 60s nvidia-smi --query-gpu=timestamp,uuid,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw --format=csv -l 1 > gpu-baseline.csv
```

진단 보조로 지원 장치에서 `nvidia-smi dmon -d 1 -c 60`, `nvidia-smi pmon -d 1 -c 60`을 사용합니다. 미지원 값/N/A는 0으로 치환하지 않습니다. 컨테이너 PID와 호스트 PID가 다를 수 있으며, 빠른 짧은 kernel은 1초 표본만으로 설명하기 어렵습니다. 프로세스별 메모리도 공유·MIG·플랫폼 조건을 확인합니다.

## 3. 지속 수집은 DCGM Exporter와 Prometheus로

1. 해당 GPU/driver/DCGM 조합의 지원 범위를 확인합니다.
2. 패키지·컨테이너·Kubernetes 중 **한 관리 주체**로 exporter를 준비합니다. 이미 GPU Operator가 관리하면 중복 설치하지 않습니다.
3. DCGM과 exporter의 호환 release 조합 및 선택한 collector CSV를 기록합니다.
4. 최초에는 일반 장치 지표로 시작하고 profiling 지표는 지원·권한·간섭을 확인한 후 추가합니다.
5. exporter HTTP endpoint를 직접 읽은 뒤 Prometheus target `up`과 실제 지표를 확인합니다.

설치 옵션은 [NVIDIA 설치 안내](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html)를 따릅니다. 별도 hostengine 연결 여부와 라이브러리 호환성도 이 문서에서 확인합니다. 이미지 이름에 `latest`만 남기지 말고 사용한 tag/digest를 원장에 고정합니다.

```bash
curl --fail --silent --show-error http://127.0.0.1:9400/metrics
```

예를 들어 별도 collector CSV에 필요한 필드를 선택할 수 있습니다. 다음 세 행은 구성 형식 예시이며 실제 CSV에 대한 경로/기동 인자는 사용한 배포 방식에서 지정합니다.

```csv
DCGM_FI_DEV_GPU_UTIL,gauge,GPU activity percent
DCGM_FI_DEV_FB_USED,gauge,Used framebuffer memory
DCGM_FI_DEV_GPU_TEMP,gauge,GPU temperature
```

필드 선택이 실제 수집 성공을 보장하지 않습니다. `# HELP`·`# TYPE`·값·entity를 함께 확인하고 이름/단위는 [exporter 문서](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html) 및 [DCGM 필드](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html)에 대조합니다.

## 4. Prometheus에 서로 다른 관측 target 연결

아래는 **Prometheus와 대상 서비스가 같은 호스트 네트워크에서 실행되는 경우**의 최소 구성 예시입니다. TEI는 이 실습에서 HTTP 포트 8080을 선택했다고 가정합니다. 별도 컨테이너 안의 `127.0.0.1`은 그 컨테이너 자신이므로 서비스 DNS/실제 주소로 바꿉니다.

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
scrape_configs:
  - job_name: dcgm
    static_configs:
      - targets: ["127.0.0.1:9400"]
        labels:
          lab: gpu-observability
  - job_name: vllm
    static_configs:
      - targets: ["127.0.0.1:8000"]
        labels:
          lab: gpu-observability
  - job_name: tei
    static_configs:
      - targets: ["127.0.0.1:8080"]
        labels:
          lab: gpu-observability
          model: embedding-lab
  - job_name: node
    static_configs:
      - targets: ["127.0.0.1:9100"]
        labels:
          lab: gpu-observability
```

이 예시는 설치된 서비스를 발견하는 설정이며 서비스를 기동하지 않습니다. 실행하지 않은 job은 해당 실험의 설정에서 제외합니다. Node Exporter도 별도 준비합니다. 설정 파일을 저장한 뒤 `promtool check config <파일>`로 검사하고 실제 환경의 정상 배포/재시작 절차로 적용합니다. [Prometheus configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)

**15초는 학습용 scrape 선택값**입니다. DCGM 자체 수집 주기가 더 길면 같은 표본을 반복해서 읽을 수 있습니다. 짧은 요청 하나를 관찰하려면 서버 histogram·trace를 사용하고, scrape를 과도하게 줄여 kernel profiling을 대신하지 않습니다. 최소 5분 이상의 안정된 관측 창으로 [예제 쿼리](dashboards.md)의 `rate(...[5m])`를 검산합니다.

## 5. 모델 서버의 지표를 별도로 확인

- **vLLM:** 준비한 서버의 `/metrics`에서 `vllm:` 계열, TTFT·queue·KV·token counter를 확인합니다. 실제 노출 이름과 서버 버전을 기록합니다. [공식 Production Metrics](https://docs.vllm.ai/en/latest/usage/metrics/)
- **TEI:** 선택한 HTTP 포트의 `/metrics`를 확인합니다. dedicated metrics port 사용 여부/지원 버전에 따라 주소가 달라집니다. 정상 inference 후 처음 생기는 series도 있습니다. [공식 metrics](https://huggingface.co/docs/text-embeddings-inference/metrics)
- **Triton:** 별도의 metrics endpoint와 request/queue/compute 지표를 확인합니다. 기본 설정의 metrics 포트는 8002지만 실제 기동 설정이 우선입니다. [Triton metrics](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/metrics.html)
- **직접 작성한 PyTorch API:** gateway/API에 request counter·latency histogram·in-flight·queue·batch·에러 유형을 추가해야 합니다. PyTorch가 HTTP 지표를 자동 제공하는 것으로 가정하지 않습니다.

metrics endpoint는 합성 실습 네트워크/loopback에 둡니다. API key가 metrics도 보호하는지 별도 확인합니다. 외부 고객 prompt·문서·토큰을 metric label에 넣지 않습니다.

## 6. 최초 정상 확인

1. 한 개의 합성 요청이 올바른 형태로 완료되는지 확인합니다.
2. raw /metrics를 저장하고 생성된 series를 기록합니다.
3. Prometheus에서 `up{job="dcgm"}`, `up{job="vllm"}` 또는 `up{job="tei"}` 확인.
4. `up=1` 외에도 GPU UUID·필수 field·서버 요청 counter의 변화 확인.
5. Grafana에 Prometheus datasource를 연결하고 [5행 대시보드](dashboards.md)를 구성합니다.
6. 모델 로드/warmup/측정 시작/종료를 같은 시각축에 표시합니다.

미측정 GPU가 있거나 정상 출력이 틀리면 부하 실습으로 넘어가지 않습니다. 클라이언트·exporter·모델 서버 시간이 어긋나면 그 차이부터 기록하고 동기화합니다.
