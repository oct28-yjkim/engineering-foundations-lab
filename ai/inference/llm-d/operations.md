# llm-d 운영·진단·복구

[← 이 코스의 학습 순서·다음 단계](learning-path.md)

[기본 LAB](labs/README.md) · [보고서](../common/report-template.md)

## 정상 관측의 순서

client 성공/실패·stream 완료 → proxy HTTP → EPP 선택/오류 → pool 후보 → backend readiness → vLLM queue·KV·GPU 순서로 좁힙니다. proxy metrics와 modelserver `/metrics`를 합쳐 하나의 GPU 성능 지표처럼 해석하지 않습니다. simulator의 metrics는 합성임을 label/보고서에 표시합니다.

```bash
source ai/inference/llm-d/scripts/common.sh
k -n llmd-lab get pods,inferencepool,svc -o wide
k -n llmd-lab get events --sort-by=.lastTimestamp
k -n llmd-lab describe inferencepool llmd-lab
k -n llmd-lab get deployment llmd-lab-epp -o jsonpath='{.spec.template.spec.containers[*].name}'
# 위 출력의 실제 container 이름을 사용
k -n llmd-lab logs deployment/llmd-lab-epp --all-containers --tail=200
bash ai/inference/llm-d/scripts/02-check.sh
```

| 증상 | 경쟁 원인 | 구별 관측 | 회복 기준 |
| --- | --- | --- | --- |
| Pod Pending | CPU/RAM/GPU 부족, selector·taint | describe events, allocatable, requests | 올바른 Node에 배치되고 실제 inference 성공 |
| ImagePullBackOff | image typo·registry auth·network | image digest/tag, events | 정확한 image로 Ready, model hash 확인 |
| router만 실패 | pool selector/port, EPP/plugin, proxy | 직접 backend와 경유 결과, values·EPP log | 동일 입력의 경유 completion/stream 회복 |
| ready backend 없음 | scale 0, readiness 실패, 잘못된 label | desired/current replicas·probe·selector | 원인에 맞는 복구 후 후보와 요청 정상 |
| prefix 효과 없음 | cache 미지원/꺼짐, 짧은 prefix, eviction, 추정 오차 | backend hit/query 증가량·block·정확한 tokenizer | hit와 latency를 각각 평가; 과장 없는 결과 |
| hot spot | affinity 과도, 불균일 입력, metric stale | Pod별 request·queue·TTFT·scrape 나이 | cache hit뿐 아니라 tail·오류 개선 |
| rollout 정체 | GPU surge 부족, warm-up, EPP HA readiness | rollout/events, old/new resources | 중단/손실 범위를 기록한 교체 완료 |

## 실패 정책과 가용성

기본 values는 `FailClose`와 `proxy.failOpen=false`입니다. EPP 실패 때 선택 정책을 우회해 계속 보내는 경로와 실패를 반환하는 경로의 의미를 구분하려는 선택입니다. fail-open을 켜면 응답 가용성은 나아질 수 있지만 locality·tenant 정책·관측이 우회될 수 있습니다. 운영 요구에 맞춰 별도 실험합니다.

1 EPP/1 proxy Pod는 단일 실패 지점입니다. model replica가 2개라는 이유로 router HA가 성립하지 않습니다. 1.0 chart의 leader-elected standby는 Ready 상태/Helm wait 동작이 다를 수 있어 `replicas: 2`만 변경하지 말고 upstream HA 지침의 strategy와 mode를 함께 검토합니다.

## 변경·rollback·cleanup

- Helm release: chart version·values·렌더 YAML·`helm history`로 router 설정을 보존합니다.
- 직접 apply한 backend: Git manifest·deployment revision·image digest로 보존합니다. Helm rollback이 이 자원을 복원하지 않습니다.
- 단일 GPU: 추가 replica의 자원이 없으므로 `Recreate`로 중단 배포합니다. 롤링 업데이트를 선언한다고 여유 GPU가 생기지 않습니다.
- 2개 이상 GPU: readiness·termination grace·client retry 한도를 정의하고 old/new 모델 혼재를 피하는 version/route 전략을 세웁니다. 진행 중 stream 재시도는 중복 생성 비용/응답 중복을 만들 수 있습니다.
- cleanup: 결과를 저장한 뒤 전용 namespace만 삭제합니다. 학습 모델 registry·PVC·image cache·CRD는 별도 수명이며 자동 삭제되지 않습니다.

기본 환경에는 외부 ingress·TLS·사용자 인증·tenant quota가 없습니다. 외부 공개 전에 Gateway의 인증·rate/size/time limit·metrics 접근 제한을 별도 구성하고 잘못된 token/과도한 요청/timeout 테스트를 추가합니다.
