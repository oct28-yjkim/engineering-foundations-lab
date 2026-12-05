# 관측·문제 해결

[← 이 코스의 학습 순서·다음 단계](learning-path.md)

[LAB](labs/README.md) · [기록 양식](../../../foundations/templates/incident-report.md)

명령은 게스트의 전용 kubeconfig와 `kind-kubeflow` context에서 수행합니다. 먼저 `kubectl config current-context`를 확인합니다. `kubectl top`·Prometheus·Grafana는 기본 제공 검증에 포함하지 않습니다.

| 증상 | 처음 볼 증거 | 원인 구분 / 조치 | 회복 확인 |
| --- | --- | --- | --- |
| VM 시작 실패 | 호스트 `vagrant status`, VirtualBox 오류 | provider·가상화·메모리·box architecture 구분 | SSH 후 `free -h`, `lsblk -f` |
| Docker permission denied | `id`, `docker info` | docker group 적용 전 세션인지 확인; SSH 재접속 | `docker info` 성공 |
| Pod Pending | `kubectl -n <ns> describe pod <name>` | FailedScheduling의 CPU/memory/taint와 PVC 미해결을 구분 | 같은 workload가 완료되고 출력도 일치 |
| PVC Pending | `kubectl get sc`, `describe pvc` | 기본 SC, 용량, WaitForFirstConsumer, 소비 Pod 배치 확인 | 소비 Pod 정상 + PVC Bound |
| ImagePullBackOff | Pod events의 image·registry 오류 | 태그/아키텍처·인터넷·rate limit·인증 구분 | 같은 이미지 digest로 Ready |
| CrashLoopBackOff / OOMKilled | `logs --previous`, terminated reason | 애플리케이션 예외와 메모리 제한을 구분 | 원인 수정 후 동일 데이터 처리 |
| Dashboard 접속 불가 | 터널 2개, `curl -I localhost:8080`, ingress Pod | 호스트/게스트 포트 혼동·8080 충돌·upstream readiness 구분 | 로그인 후 실제 사용자 namespace 표시 |
| 로그인은 되지만 API 403 | SA/RBAC·Istio 정책·요청 경로 | 인증과 인가 구별; admin kubeconfig로 권한을 판단하지 않음 | 허용 요청 성공 + 다른 principal 거부 |
| Pipeline 실패 | Run의 실패 task 로그·Pod events | compile 오류 / scheduling / Python 예외 / artifact 저장 실패 구분 | 수정 입력의 새 Run과 이전 실패 기록 |
| Katib Trial 멈춤 | Experiment status·Trial·Job·metrics collector 로그 | job 실패와 loss 형식/collector 주입 실패 구분 | 3개 Trial metric과 best parameter |
| KServe 400 / 404 / 503 | 요청 path·body, predictor logs·readiness | schema 오류 / 잘못된 모델명 / 미준비 endpoint 구분 | 같은 정상 요청의 예측·model_version |
| 디스크 부족 | `df -h /srv/kubeflow`, `docker system df`, PVC 현황 | 이미지·artifact·노드 데이터 증가량 구분 | 필요한 데이터 보존 후 여유·정상 Run 확인 |

## 증거 수집

```bash
kubectl get nodes -o wide
kubectl get pods -A
kubectl -n kubeflow-user-example-com get events --sort-by=.lastTimestamp
kubectl -n kubeflow-user-example-com describe pod POD_NAME
kubectl -n kubeflow-user-example-com logs POD_NAME -c CONTAINER_NAME --tail=100
# 재시작 전 컨테이너 로그가 존재할 때만:
kubectl -n kubeflow-user-example-com logs POD_NAME -c CONTAINER_NAME --previous --tail=100
docker stats --no-stream
df -h /srv/kubeflow  # Vagrant 경로; WSL2는 Docker Desktop의 실제 저장소/host drive 여유 확인
```

실제 `POD_NAME`, `CONTAINER_NAME`은 `get pods`와 `describe`에서 확인합니다. sidecar가 있는 Pod에서 기본 container 로그만 보고 결론 내리지 않습니다. 상태·event는 시점 값이며 CPU 사용률과 같지 않습니다. `docker stats`의 kind node 사용량은 내부 Pod별 사용량이 아닙니다. 원본 Secret·kubeconfig·토큰을 보고서에 붙이지 않습니다.

## 제한된 Pending 사건

```bash
cd "$LAB_ROOT"  # 기본 LAB의 환경 변수 설정을 먼저 수행
kubectl apply -f manifests/pending-pod.yaml
kubectl -n kubeflow-user-example-com describe pod lab-pending
kubectl -n kubeflow-user-example-com get events --field-selector involvedObject.name=lab-pending
# 관측 보존 후 해당 fixture만 제거
kubectl -n kubeflow-user-example-com delete pod lab-pending
sed 's/cpu: "100", memory: 64Mi/cpu: 100m, memory: 64Mi/; s/cpu: "100", memory: 128Mi/cpu: "1", memory: 128Mi/' manifests/pending-pod.yaml > runs/recovered-pod.yaml
kubectl apply -f runs/recovered-pod.yaml
kubectl -n kubeflow-user-example-com wait --for=jsonpath='{.status.phase}'=Succeeded pod/lab-pending --timeout=180s
kubectl -n kubeflow-user-example-com logs lab-pending
kubectl -n kubeflow-user-example-com delete pod lab-pending
```

기대 로그는 `scheduled successfully`입니다. Pod resource 변경은 필드에 따라 불변성/resize 제약이 있어 이 실습은 삭제 후 새 Pod를 생성합니다. 증거를 지우기 전에 기록합니다. 이 작은 실패를 고치려고 클러스터 전체 삭제·무제한 메모리 증가·`docker system prune --volumes`를 실행하지 않습니다.

## 저장과 복구 경계

Notebook PVC, Pipeline DB, artifact storage, 모델 metadata를 각각 백업 대상으로 식별합니다. kind node 컨테이너 내부 local-path 데이터는 worker가 삭제되면 보존을 보장하지 못합니다. 3개 kind 노드는 1개 VM/디스크를 공유하므로 호스트 장애·디스크 상실 복구 실습으로 인정하지 않습니다. 영구 데이터를 사용하는 외부 환경에는 별도 저장소와 일관성 있는 백업·복원 검증을 추가해야 합니다.
