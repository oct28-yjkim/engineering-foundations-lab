# 01. 유휴 → 할당 → 종료의 기준선

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 할당과 해제 시각 → 메모리 점유량과 사용률이 각각 바뀐 시점

1. **Skydive에 요청** “이 문서에서 ‘할당과 해제 시각’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **메모리 점유량과 사용률이 각각 바뀐 시점**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** GPU 사용률이 0%여도 메모리를 점유할 수 있는 이유는 무엇인가요?

실행기 계획 · 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 환경](00-prepare.md) · [목록](README.md) · [다음: CUDA 부하](02-cuda-load.md)

GPU 사용률이 0%인데 그래픽 메모리(VRAM)가 사용 중입니다. 프로그램을 실행하고 메모리를 할당한 뒤 종료하면서 화면 출력, 실행 환경, 데이터와 캐시가 차지하는 공간을 구분합니다.

## 관측을 먼저 시작

터미널 A에서 [공통 환경 변수](00-prepare.md)를 설정한 뒤:

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 90 --output "$LAB_RESULTS/01-baseline"
```

터미널 B에서 idle 표본을 약 10초 관찰한 뒤:

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/gpu_load.py --mode hold --mib 128 --seconds 30 > "$LAB_RESULTS/01-hold.jsonl"
```

128MiB tensor를 만들고 유지합니다. **계속 연산하는 부하가 아닙니다.** 시작 시 초기화 kernel 이후 대부분 쉬며 프로세스 종료 시 할당이 반환됩니다. 모니터는 종료 후까지 계속 기록합니다. 같은 출력 디렉터리 재사용은 오류로 막으므로 재실행은 이름에 `-r2` 등을 붙입니다.

<!-- lab: paid tier=gpu -->
```bash
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_gpu_memory --format=csv
"$PY" -c 'import json,os; p=os.path.join(os.environ["LAB_RESULTS"],"01-baseline","samples.jsonl"); [print(r["utc"],r.get("gpu_csv",r.get("smi_error"))) for r in map(json.loads,open(p))]'
```

## 해석과 정상 검산

| 기록 | 무엇을 보는가 | 기대하는 비교; 실측값은 직접 기록 |
| --- | --- | --- |
| GPU CSV memory.used (MiB) | 장치 전체 VRAM | idle 대비 증가; 정확히 128MiB 차이일 필요는 없음 |
| allocated/reserved (bytes) | 현재 PyTorch 프로세스 allocator | tensor 실사용과 예약량 비교 |
| utilization.gpu (%) | sampling 창에서 kernel이 실행된 시간 비율 | 할당 유지 중에도 낮을 수 있음 |
| process used_gpu_memory | 드라이버가 제공하는 프로세스 통계 | WSL/WDDM의 N/A를 0으로 바꾸지 않음 |
| 종료 후 값 | context/tensor 반환과 다른 작업 | idle과 차이가 남으면 다른 프로세스·화면 출력도 확인 |

스크립트는 tensor 양끝 값과 별도 CPU↔CUDA 행렬 계산을 검사합니다. 장치 사용률은 프로세스의 값과 범위가 다릅니다. 1초 sampling으로 짧은 kernel 하나를 빠짐없이 볼 수는 없습니다.

**완료:** idle/hold/종료의 UTC 시각, 장치 VRAM과 allocator VRAM을 기록하고 “메모리 점유 ≠ 계산 중”을 설명합니다. 출력이 틀리거나 collector 오류이면 먼저 원인을 해결합니다. 종료는 자동이며 중간에는 B의 `Ctrl+C`; A의 collector는 최대 90초 뒤 끝납니다.
