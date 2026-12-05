# llm-d 출처와 고정 버전

확인일 2026-12-05. 기본은 1.0.0의 standalone 경로를 교육용 자원과 공식 simulator로 축소한 독자 실습입니다. upstream 대형 GPU benchmark를 이 저장소의 실측으로 재사용하지 않습니다.

| 항목 | 기준 |
| --- | --- |
| [llm-d release](https://github.com/llm-d/llm-d/releases/tag/v1.0.0) | v1.0.0, commit `378b42d18dabe0b9c4ced4e6f3670d93b52db08e` |
| [Quickstart](https://github.com/llm-d/llm-d/blob/v1.0.0/docs/getting-started/quickstart.md) | standalone·InferencePool·EPP·modelserver 배포 경계 |
| [버전 env](https://github.com/llm-d/llm-d/blob/v1.0.0/guides/env.sh) | GAIE 1.6.2, router chart/image 1.0.0 |
| [Router chart](https://github.com/llm-d/llm-d-router/tree/v1.0.0/config/charts/llm-d-router-standalone) | chart v1.0.0, OCI digest `sha256:c1d1af55382ef1097188d188070385c6de02b771f34681678e658a59e975024c` |
| [Router library values](https://github.com/llm-d/llm-d-router/blob/v1.0.0/config/charts/routerlib/values.yaml) | resource·metrics·failure mode·HA defaults |
| [random picker 고정 계약](https://github.com/llm-d/llm-d-router/blob/v1.0.0/test/testdata/plugins/stable/v1/random-picker.yaml) | v1 EndpointPickerConfig·basic picker |
| [Prefix affinity](https://github.com/llm-d/llm-d-router/tree/v1.0.0/pkg/epp/framework/plugins/scheduling/filter/prefixcacheaffinity) | locality·saturation·calibration |
| [Optimized baseline](https://github.com/llm-d/llm-d/blob/v1.0.0/guides/optimized-baseline/README.md) | model/accelerator별 지원·reference 구분 |
| [Simulator 설정](https://github.com/llm-d/llm-d-inference-sim/blob/v1.0.0/docs/configuration.md) | echo·model·port·readiness·합성 cache의 의미 |
| [InferencePool CRD](https://github.com/kubernetes-sigs/gateway-api-inference-extension/releases/tag/v1.6.2) | `inference.networking.k8s.io/v1`, selector·targetPorts·endpointPickerRef |
| [Observability](https://github.com/llm-d/llm-d/blob/v1.0.0/docs/operations/observability/setup.md) | 별도 모니터링 스택의 준비 |

단독 vLLM 코스는 0.34.0, llm-d 1.0의 이 GPU 예제는 upstream 모델 이미지 표의 0.30.0을 사용합니다. 태그는 최초 다운로드 후 digest를 기록해 고정합니다. 차트 내부 Envoy image도 함께 기록합니다. 새 버전으로 바꿀 때는 chart schema·plugin API·CRD·engine flags·GPT-2 loader·metric 이름을 다시 검증합니다.
