# GCP 운영 심화 실습 08~21

<!-- reading:start -->

<a id="read"></a>

## 배포 직후 몇 초의 실패가 왜 중요할까?

**Why do a few seconds of rollout errors matter?**

**해설 / Reading**　기초 / Basic

옛 버전이 9,900건을 모두 처리하고 새 버전은 100건 중 5건을 실패했습니다. 전체 오류율은 0.05%지만 새 버전은 5%입니다.

The old version serves 9,900 requests successfully. The new version fails five of 100. Overall errors are 0.05%, while the new version is at 5%.

후보에 보내는 비중이 작을수록 전체 평균이 문제를 가립니다. 확대하기 전에 후보에 실제로 들어간 요청의 종류도 확인하세요.

A small rollout can hide failures in the average. Check which requests reached the candidate before shifting more traffic.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

카나리 후보만 따로 집계하고 트래픽 전환과 복구 조건을 제시한다.

Measure the candidate separately and choose a rollback condition.

[과제 자료 / Exercise material](lessons/17-canary.md) · [원리 더 읽기 / Further reading](lessons/08-rollout.md) · [관련 글 / Related · AWS](../aws/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) · [GCP 기초 00~07](../gcp/README.md) · [개념부터 이해하기](concepts.md) · [운영 기록지](runbook.md)

세 번 조회한 주문 42가 배포 도중 한 번 사라졌습니다. 잠시 뒤 조회는 회복됐지만 금액이 두 배라면 배포를 재개해도 될까요? 요청이 실패한 위치와 저장된 데이터를 함께 확인해 봅니다.

**기본 과정은 로컬에서 0원입니다.** Python 3.9 이상과 SQLite 3.25 이상이 필요합니다. 표준 라이브러리만 쓰며 GCP 결제 계정, Docker, 클러스터가 없어도 됩니다. 00~07에서 만든 자원은 먼저 정리해도 됩니다.

## 첫 10분

저장소를 내려받아 최상위 폴더에서 실행합니다. Windows에서 Python 실행 명령이 `py`라면 `python3` 자리에 `py -3`을 사용하세요.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 08
```

`early`의 두 번째 응답은 503이고 `gated`는 v1이 한 번 더 처리합니다. 마지막에는 두 경우 모두 v2가 주문 42를 반환합니다. [08강](lessons/08-rollout.md)에서 차이를 확인하고 [21강](lessons/21-incident.md)에서 데이터까지 확인해 보세요.

## 어떤 순서로 배울까요?

- **첫날 45분** · 08 → 09 → 11. 배포할 때만 실패하는 HTTP 요청을 따라갑니다.
- **둘째 날 60분** · 12 → 13 → 14 → 15. 연결 부족, 열 변경, 재시작, 주문 중복을 구분합니다.
- **셋째 날 60분** · 10 → 16 → 17 → 18 → 19. 노드·트래픽·인프라·권한의 변경 순서를 검토합니다.
- **마지막 30분** · 20 → 21. [기록지](runbook.md)에 중단과 재개 결정을 남깁니다.

| 강의 | 실행 방식 | 남길 증거 |
| --- | --- | --- |
| [08. 새 버전이 준비되기 전의 503](lessons/08-rollout.md) | 로컬 HTTP | 두 번째 요청의 본문과 버전 |
| [09. 종료 신호와 마지막 요청](lessons/09-shutdown.md) | 시간 모형 | 마지막 요청이 끝날 수 있는 시간 |
| [10. GKE 노드 교체와 파드 분산](lessons/10-node-upgrade.md) | 배치 모형 | 퇴거 허용 수와 장애 후 생존 수 |
| [11. 로드 밸런서에서 502와 503 구별하기](lessons/11-draining.md) | 경로 모형 | 작업 종료 시각별 오류 가설 |
| [12. 배포 순간의 DB 연결 고갈](lessons/12-connection-pool.md) | 용량 계산 | 여섯 프로세스에서의 연결 여유 |
| [13. 두 버전이 함께 읽는 주문 테이블](lessons/13-schema.md) | SQLite | 기존 행과 신규 행의 두 열 비교 |
| [14. Cloud SQL 재시작과 복구 시간](lessons/14-recovery.md) | 합성 기록 | 일시 성공을 제외한 복구 구간 |
| [15. 재시도와 주문 중복 방지](lessons/15-retry.md) | SQLite와 시간 모형 | 처리 금액과 재시도 기한 |
| [16. 자동 확장이 DB에 주는 부하](lessons/16-autoscaling.md) | 용량 계산 | 증원 후에도 허용되는 풀 크기 |
| [17. Cloud Run 카나리와 트래픽 복원](lessons/17-canary.md) | 요청 분배 모형 | 전체와 후보의 오류율 차이 |
| [18. Terraform 교체 순서와 데이터 보호](lessons/18-terraform.md) | 예제 계획 분석 | 삭제를 포함하는 변경 주소 |
| [19. 권한을 끊지 않고 계정 교체하기](lessons/19-iam.md) | 시간 모형 | 기존 권한을 회수할 시점 |
| [20. 성공률과 장애 감지 시간](lessons/20-slo.md) | 합성 기록 | 장애가 있어도 울리지 않는 경보 |
| [21. 종합 훈련과 배포 재개 판단](lessons/21-incident.md) | 로컬 HTTP와 SQLite | 재개 여부와 판단 근거 |

## 실행 범위와 검증

08과 21은 이 PC의 임시 루프백 포트로 HTTP를 주고받습니다. 13·15·21은 메모리 SQLite에 SQL을 실행합니다. 18은 합성 계획 파일을 읽습니다. 나머지는 실험 조건을 바꾸는 계산과 합성 기록 분석입니다. GCP의 실제 중단 시간이나 제품 보장으로 해석하지 마세요.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py all
python3 -B -m unittest discover -s managed-cloud/gcp-reliability/labs -p 'test_*.py'
```

실행이 끝나면 HTTP 서버와 메모리 DB도 닫힙니다. 저장소 공통 러너를 사용한다면 [LAB 표준](../../foundations/lab-standard.md)에 따라 준비하고 다음 명령을 사용합니다.

```bash
python3 scripts/lab_run.py managed-cloud/gcp-reliability --mode full
```

[검증 범위](labs/validation.md) · [실제 Kubernetes와 GCP에서 확인하는 선택 실습](practice.md) · [비용표](../shared/cost.md#gcp)

유료 실습은 선택 문서에 분리했습니다. `managed-cloud/gcp`는 실습 프로젝트를 사용하는 별도 과정입니다. 위 로컬 명령의 경로를 확인하세요.
