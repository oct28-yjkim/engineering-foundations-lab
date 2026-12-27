# llm-d 실행 LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 여러 추론 서버 중 어디로 요청을 보낼지 결정하는 기준을 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** HTTP 응답이 없는 연결 오류와 라우터의 503을 구분하고 각 복구 직후 성공 건수와 Ready 파드 수를 확인하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 라우터가 요청을 분배한 결과를 어떤 서버별 수치로 확인할 수 있나요?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[설치](../environment.md)를 마칩니다. **저장소 루트의 Bash**에서 매 터미널마다 context를 고정합니다.

```bash
export KUBECONFIG="$PWD/ai-inference/llm-d/runs/kubeconfig"
export LAB_KUBE_CONTEXT=kind-llmd-lab
source ai-inference/llm-d/labs/env.sh
source ai-inference/llm-d/versions.env
RUN=$(mktemp -d "$LLMD_LAB/runs/replay-XXXXXX")
lab_forward
```

`k`, `h`는 명시한 context만 사용하는 helper입니다. 클러스터 생성·설치·port-forward를 한 번에 하려면 `source ai-inference/llm-d/labs/env.sh` 후 `lab_up`, 확인은 `lab_check`, 클러스터 삭제는 `lab_down`입니다. `python3 scripts/lab_run.py ai-inference/llm-d`는 `lab_up` → 아래 블록 → `lab_check` → `lab_down`을 차례로 실행합니다([LAB 표준](../../../foundations/lab-standard.md)). 이 페이지는 `lab_forward`가 백그라운드로 포트를 관리합니다. 설치 과정에서 직접 띄운 포트 전달은 먼저 그 터미널에서 종료합니다. `RUN`은 재실행마다 새로 만들어 이전 결과를 보존합니다. 다음 명령의 배포 대상은 simulator이고 실제 GPU backend로 바꾼 뒤에는 deployment 이름을 섞지 않습니다.

## D01–03: 정상 경로와 endpoint 선택

```bash
k -n llmd-lab get inferencepool llmd-lab -o yaml
k -n llmd-lab get pods -l app=llmd-lab-model -o wide --show-labels
k -n llmd-lab get service llmd-lab-epp -o yaml
k -n llmd-lab get deployment llmd-lab-epp -o jsonpath='{.spec.template.spec.containers[*].name}'
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 --prompt 'routing lab' \
  --requests 20 --concurrency 2 --stream --out "$RUN/router-baseline.json"
bash ai-inference/llm-d/scripts/02-check.sh
```

InferencePool의 selector가 simulator 파드 label과 맞고 targetPort=8000인지 확인합니다. EPP는 backend 파드 후보를 발견합니다. 단순 Service endpoints 수만으로 EPP의 후보 목록/최종 선택을 모두 알 수 있다고 가정하지 않습니다. backend별 request counter 증가량과 router log를 함께 봅니다.

직접 호출과 비교하려면 `k -n llmd-lab port-forward pod/<위에서 확인한 Pod 이름> 8002:8000`을 별도 터미널에서 실행하고 client의 `--url`을 8002로 바꿉니다. 직접 경로는 성공하고 router 경로만 실패하면 model weight보다 selector·EPP·proxy를 먼저 조사합니다.

## D04: replica와 장애 복구

```bash
k -n llmd-lab scale deployment/llmd-sim --replicas=1
k -n llmd-lab rollout status deployment/llmd-sim --timeout=180s
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 \
  --requests 12 --out "$RUN/one-replica.json"
k -n llmd-lab scale deployment/llmd-sim --replicas=2
k -n llmd-lab rollout status deployment/llmd-sim --timeout=180s
```

전후 파드 이름·request counter 분포·오류율을 기록합니다. random picker는 짧은 표본에서 정확한 50:50을 보장하지 않습니다. 새 파드는 cache가 차갑고 counter가 새로 시작합니다. 선택 실험으로 확인한 simulator 파드 하나를 삭제하고 지속 요청 중 오류·새 요청 회복 시간을 관측합니다. 진행 중 요청은 실패할 수 있으며 retry가 무손실을 증명하지 않습니다.

## D05: prefix/load-aware 설정 교체

```bash
h template llmd-lab "$ROUTER_CHART" --version "$ROUTER_CHART_VERSION" -n llmd-lab \
  -f ai-inference/llm-d/values/router.yaml -f ai-inference/llm-d/values/prefix.yaml \
  > ai-inference/llm-d/runs/prefix-rendered.yaml
h upgrade llmd-lab "$ROUTER_CHART" --version "$ROUTER_CHART_VERSION" -n llmd-lab \
  -f ai-inference/llm-d/values/router.yaml -f ai-inference/llm-d/values/prefix.yaml --wait --timeout 5m &&
lab_forward && lab_expect router 200
```

router 파드가 바뀌면 기존 port-forward가 끊길 수 있습니다. 두 번의 Helm 변경 직후마다 `lab_forward`가 포트를 다시 열고 `lab_expect`가 정상 응답을 확인합니다. 같은 prompt를 20회 보낸 뒤 backend별 request counter를 비교하고, 서로 다른 첫 문장도 비교합니다. 이 단계는 plugin 구성·선택의 관측이며 simulator timing에서 실제 GPU 성능 향상을 주장하지 않습니다. 기본 simulator에는 neural KV cache가 없고 prefix hit 개선의 실측은 GPT-2 2 replicas로 확장합니다.

`peakPrefillThroughput: 1000`은 실험용 placeholder입니다. 실제 장비에는 calibration 후 사용합니다. random 기준선으로 돌아가는 명령:

```bash
h upgrade llmd-lab "$ROUTER_CHART" --version "$ROUTER_CHART_VERSION" -n llmd-lab \
  --reset-values -f ai-inference/llm-d/values/router.yaml --wait --timeout 5m &&
lab_forward && lab_expect router 200
```

<a id="lab-recheck"></a>

## D06–07: selector 오류와 backend 부재

> **재검증 통과 · 2026-12-27**　A와 B에서 각각 HTTP 503이 발생했습니다. 원복한 뒤 A는 4/4건, B는 스트리밍 12/12건이 성공했습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885260)

사건 A에서는 대상 파드가 살아 있지만 InferencePool이 다른 label을 선택합니다.

```bash
(
  set -e
  selector() {
    k -n llmd-lab patch inferencepool llmd-lab --type=merge \
      -p "{\"spec\":{\"selector\":{\"matchLabels\":{\"app\":\"$1\"}}}}"
  }
  trap 'selector llmd-lab-model' EXIT
  selector does-not-exist
  k -n llmd-lab get pods -l app=does-not-exist
  lab_expect selector-failure '5[0-9][0-9]'
  selector llmd-lab-model
  trap - EXIT
  lab_expect selector-recovery 200
  python3 ai-inference/common/client.py --url http://127.0.0.1:8001 \
    --requests 4 --out "$RUN/selector-recovery.json"
)
```

설정이 전파되는 동안 200이 나올 수 있어 최대 30회 확인합니다. 라우터가 실제로 HTTP 5xx를 반환해야 장애 재현에 성공합니다. 포트가 끊겨 HTTP 응답이 없는 경우는 실패입니다. 복구 후 정상 요청 4건의 결과를 저장합니다.

사건 B에서는 selector가 맞지만 Ready backend가 없습니다.

```bash
(
  set -e
  replicas() { k -n llmd-lab scale deployment/llmd-sim --replicas="$1"; }
  trap 'replicas 2' EXIT
  replicas 0
  k -n llmd-lab rollout status deployment/llmd-sim --timeout=180s
  for i in {1..60}; do
    pods=$(k -n llmd-lab get pods -l app=llmd-lab-model -o name)
    [ -z "$pods" ] && break
    sleep 1
  done
  [ -z "$pods" ]
  lab_expect no-backend '5[0-9][0-9]'
  replicas 2
  trap - EXIT
  k -n llmd-lab rollout status deployment/llmd-sim --timeout=180s
  lab_expect backend-recovery 200
  python3 ai-inference/common/client.py --url http://127.0.0.1:8001 \
    --requests 12 --stream --out "$RUN/backend-recovery.json"
)
```

두 사건은 HTTP 증상이 비슷해도 조치가 다릅니다. A에서는 selector를 고치고 B에서는 복제본을 두 개로 복구합니다. `trap`은 중간에 검사에 실패해도 실험 설정을 원복합니다.

## D08: 설정 이력·되돌림·정리

> **재검증 통과 · 2026-12-27**　설정 이력과 최종 설정을 저장한 뒤 `lab_check`에서 Ready 복제본 2개와 EPP 경유 요청 성공을 확인했습니다. `lab_down`도 정상 종료됐습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885260)

```bash
h history llmd-lab -n llmd-lab
h get values llmd-lab -n llmd-lab -a > ai-inference/llm-d/runs/final-values.yaml
bash ai-inference/llm-d/scripts/02-check.sh
```

`helm rollback llmd-lab <history에서 확인한 정상 REVISION> -n llmd-lab --wait`는 router Helm 자원을 복구합니다. 별도로 `kubectl apply`한 simulator/GPT-2 Deployment는 Helm rollback 대상이 아닙니다. 두 배포 이력을 구분한 뒤 정상 입력을 재검사합니다. 이후 [정리](../environment.md)의 명령을 사용합니다.
