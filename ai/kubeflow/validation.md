# 작성·검증 기록

확인일: **2026-12-05 (Asia/Seoul)**. 이 문서는 교재 작성자의 검증 범위이며 개인 학습 진도나 전체 플랫폼 설치 성공 기록이 아닙니다.

## 실제 수행

| 확인 | 결과 / 범위 |
| --- | --- |
| 공식 버전 대조 | KCD 26.10.0 commit, 설치 helper, Workspaces sample, Katib fixture, KServe Standard 상수 확인 |
| Vagrant | Windows Vagrant 2.4.9에서 `vagrant validate` 성공; VM 생성은 하지 않음 |
| Bash / Ruby | WSL2 준비를 포함한 스크립트 7개의 `bash -n`, Vagrantfile `ruby -c` 통과 |
| KFP 컴파일 | Python 3.12.14, kfp 2.18.0으로 centroid pipeline 컴파일 성공 |
| GPT smoke 컴파일 | kfp-kubernetes 2.18.0 포함, `Never` image pull policy와 cache-off task 컴파일 성공 |
| 데이터→학습→평가 계산 | 실제 component 함수 실행: train 160/test 40, disjoint rows, seed 42 accuracy 1.0, 예측 `[0,1]`, threshold 1.1 거부, 같은 seed 동일 모델/다른 seed 다른 모델 |
| HTTP 계약 | 실제 loopback server의 정상 예측·버전, 잘못된 shape/type/NaN/Inf 거부, 400 후 정상 회복, 다른 모델명 404 검사 통과 |
| 테스트 합계 | `test_pipeline.py` 1개 + `test_serve.py` 4개, 총 5개 통과 |
| upstream manifest | SHA256 확인한 Kustomize v5.8.1 Windows binary로 고정 릴리스 `example`과 실제 설치용 `.lab` overlay 각각 710개 리소스 렌더 성공, Dex Secret 교체 확인 |
| 실습 YAML | Workspace·Experiment·InferenceService를 렌더된 해당 버전 CRD JSON schema와 대조; Pod/PVC/Job은 YAML parse 확인 |
| 문서 | 상대 파일 링크·버전/namespace·실행 위치 검토, `git diff --check` |

로컬 테스트의 seed 42 모델 버전은 `c5ccbb7fb196`, seed 43은 `47e86eb9f858`이었습니다. 이 값은 기록한 Python 환경의 관측이며 모든 Python/아키텍처에서 bitwise 동일하다는 보장이 아닙니다. SDK의 transitive dependency 전체를 lock하지 않았고, 실행 시 runtime별 package/image ledger를 남겨야 합니다.

## 실행하지 않은 항목

- WSL2/Docker Desktop integration 준비·실제 전체 설치, `vagrant up`, 데이터 디스크 초기화·Docker/kind 실제 생성, Kubeflow 전체 apply/readiness/UI 로그인.
- Workspaces pause/resume, 클러스터의 KFP Run·artifact/cache, Katib Trial, KServe controller/ingress/Pod 배포와 실제 장애 복구.
- GPT smoke Docker image build/Job/클러스터 Pipeline 실행, PyTorch 학습, 124M 사전학습, GPU·DDP, generation serving.
- HA·부하·보안 경계 전체·애플리케이션 백업 복원. CRD JSON schema 검사는 admission webhook/CEL·스케줄링·runtime 검증을 대체하지 않습니다.

Vagrant/Bash/Python 일부 검사는 Windows sandbox의 pipe/임시 디렉터리 제한으로 첫 시도가 실패했고, 로컬 검증 명령에 허용된 실행 권한으로 다시 수행해 통과했습니다. Windows Kustomize artifact는 `.zip`이며 Linux 게스트 설치 helper는 `.tar.gz`를 사용합니다.

## 재검증 명령

게스트 또는 해당 SDK가 설치된 Python 환경에서, 코스 루트 기준:

```bash
python -m pip install -r labs/requirements.txt
python -m pip install kfp-kubernetes==2.18.0
python labs/pipeline.py
python llm/pipeline_smoke.py
python -m unittest discover -s labs -p 'test_*.py' -v
for script in scripts/*.sh; do bash -n "$script"; done
```

Vagrant 선택 시 호스트 `vagrant/`에서 `vagrant validate`를 수행합니다. 다음 실제 확인은 [WSL2](wsl2.md) 또는 [Vagrant](environment.md) 환경에서 LAB 01부터 증거를 채우는 일입니다. 5개 코드 검사가 통과했다는 이유로 [학습 완료 기준](assessment.md)을 완료 표시하지 않습니다.
