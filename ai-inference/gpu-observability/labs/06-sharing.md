# 06. 한 GPU 공유와 GPU 분할은 무엇이 다른가?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** GPU 공유 방식 → 다른 작업의 영향을 받는 범위

1. **Skydive에 요청** “이 문서에서 ‘GPU 공유 방식’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **다른 작업의 영향을 받는 범위**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 한 장을 시간으로 나눠 쓰는 경우와 자원을 분할한 경우에 각각 무엇을 보장할 수 있나요?

실행기 계획 · 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 수집·대시보드](05-metrics.md) · [목록](README.md) · [다음: 프로파일링](07-profiling.md)

두 프로그램이 같은 GPU를 사용할 수 있다고 해서 각자 쓸 자원이 자동으로 분리되지는 않습니다. RTX 3050에서는 CUDA 프로세스 간 공유를 실습하고, MIG와 vGPU는 어떤 장치에서 지원되는지 조사합니다.

모델 서버는 먼저 종료합니다. 터미널 A에서 100초 수집을 시작합니다.

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 100 --output "$LAB_RESULTS/06-sharing"
```

터미널 B에서 단독 실행 후 같은 크기의 두 프로세스를 동시에 실행합니다.

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/gpu_load.py --size 1024 --seconds 30 --fraction 0.15 > "$LAB_RESULTS/06-alone.jsonl"
"$PY" scripts/gpu_load.py --size 1024 --seconds 30 --fraction 0.15 > "$LAB_RESULTS/06-a.jsonl" &
PID_A=$!
"$PY" scripts/gpu_load.py --size 1024 --seconds 30 --fraction 0.15 > "$LAB_RESULTS/06-b.jsonl" &
PID_B=$!
wait "$PID_A"
wait "$PID_B"
```

실행 중 별도 터미널에서:

<!-- lab: paid tier=gpu -->
```bash
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_gpu_memory --format=csv
nvidia-smi mig -lgip
```

마지막 명령은 지원 profile **조회**이며 MIG 재구성이 아닙니다. RTX 3050에서는 지원 장치를 찾지 못하는 것이 예상 결과입니다.

## 비교할 경계

| 방법 | 나누거나 제한하는 것 | 보장하지 않는 것 | 이 LAB |
| --- | --- | --- | --- |
| 일반 CUDA 다중 프로세스 | 같은 물리 GPU의 스케줄링 공유 | 고정 성능 비율·VRAM/장애 격리 | 위 명령으로 직접 확인 |
| PyTorch memory fraction | 해당 프로세스의 PyTorch caching allocator 한도 | 다른 라이브러리 할당·SM quota·예약된 전용 VRAM | 두 process 각각 0.15 설정 |
| vLLM gpu-memory-utilization | 해당 instance의 메모리 예산 설정 | 45% GPU 연산 성능 보장·MIG partition | 04의 0.45와 연결 |
| Kubernetes time-slicing | device plugin의 논리 공유 슬롯 | slot 수만큼 GPU 성능·메모리/장애 격리 | 추가 클러스터 |
| MPS | MPS server를 통한 client 실행과 지원 자원 제한 | MIG와 같은 물리 instance 격리 | 현재 WSL 조합은 server 실행 실패 |
| MIG | 지원 GPU의 hardware GPU instance/compute instance | 모든 GPU·모든 metric 지원 | RTX 3050 불가; 지원 GPU 필요 |
| vGPU / GPU-P / passthrough | hypervisor의 guest GPU 제공 방식 | Vagrant 파일만으로 생성되는 범용 CUDA 분할 | host·GPU·hypervisor·driver/라이선스 확인 |

`--fraction 0.15`를 둘에 준다고 GPU가 15%씩 전용 분할되는 것은 아닙니다. allocator 한도와 강한 격리는 별개입니다. [PyTorch memory fraction](https://docs.pytorch.org/docs/stable/generated/torch.cuda.memory.set_per_process_memory_fraction.html), [MIG 지원 GPU](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-gpus.html), [Kubernetes sharing](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html)을 대조합니다.

## 관측·검산·복구

두 로그의 PID·동시 실행 구간·정확성 PASS와 각각의 iteration/s를 비교합니다. 장치 activity를 두 프로세스의 전용 사용률로 복제하거나 단순히 2로 나누지 않습니다. 두 작업의 시작·종료가 정확히 같지 않으므로 전체 평균으로 정밀한 공정성 결론을 내리지 않습니다. WSL/WDDM에서 PID는 보여도 프로세스 VRAM은 N/A일 수 있습니다. 각 프로세스 allocator 로그가 보완 자료입니다.

동시 실행 종료 후 단독 조건을 다시 실행합니다. 중간 중단은 해당 shell의 `kill "$PID_A" "$PID_B"`이며 다른 process/GPU를 reset하지 않습니다.

**완료:** 실제 공유 실험과 추가 장치가 필요한 분할 실험을 구분한 표, 단독/동시/원복 성능, 귀속 가능한 지표와 불가능한 지표. 더 깊은 클러스터·MIG entity 관측은 [분산 문서](../distributed.md)로 이어집니다.
