# CS25 LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 논문의 주장이 어떤 평가 기준에서 성립하는지 작은 사례로 따져 봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 수행 불가능한 행동과 비효율적인 행동을 분리해 세고, 평가 기준을 바꾸면 결론도 달라지는지 보세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 [cs25.py](cs25.py) 한 파일로 돌아갑니다. python3 표준 라이브러리만 쓰므로 GPU·API 키·패키지 설치가 필요 없고 **비용은 0원**입니다. 숫자는 장난감 크기이지만 강연의 핵심 현상(붕괴, 고정 상태의 회상 한계, ZeRO 메모리, 파이프라인 버블, RLP 보상, 역전의 저주, Elo 토너먼트, VQ 정보 손실, 추측 디코딩 속도 향상)을 그대로 재현합니다.

## 준비

Ubuntu 22.04/24.04, Amazon Linux 2023 공용. 저장소 루트에서:

```bash
source ai-models/cs25/labs/env.sh
cs25 list
```

python3가 없다면 Ubuntu `sudo apt-get install -y python3`, Amazon Linux `sudo dnf install -y python3`.

## 명령 목록

| 강연 | 명령 | 무엇을 보나 |
| --- | --- | --- |
| 01 | `cs25 halluworld [--policy world]` | 같은 주장이 참조 세계·충돌 규칙에 따라 환각/정상/계획 오류로 갈림 |
| 02 | `cs25 collapse`, `cs25 plan` | 상수 인코더의 손실 0과 투영 정규성 점수, CEM+MPC 잠재 계획 |
| 03 | `cs25 state`, `cs25 recall --dim 32` | KV 캐시 vs SSM 상태 크기, 고정 상태의 연상 회상 한계 |
| 04 | `cs25 zero`, `cs25 collectives`, `cs25 tp`, `cs25 bubble` | ZeRO 메모리, AllReduce 분해, TP 검산, 파이프라인 버블 |
| 05 | `cs25 blend`, `cs25 rlp` | 자연 분포 vs 2단계 혼합, 정보 이득 보상과 그룹 이득 |
| 06 | `cs25 reversal [--facts 2000]` | 파라미터·문맥·보강·검색의 역방향·삼단논법 정답률과 비용 |
| 07 | `cs25 tournament [--evolve 5]` | 노이즈 있는 토론으로 Elo 순위, 생성·순위·진화 루프 |
| 08 | `cs25 patchify`, `cs25 vq` | 이미지·비디오 토큰 수, 코드북 크기별 복원 오차 |
| 09 | `cs25 bench`, `cs25 spec`, `cs25 replicas` | 하나씩 vs 한꺼번에, 추측 디코딩 기대 토큰, 복제본 수·이용률 |

각 명령은 `--help`로 인자를 봅니다. 예: `cs25 zero --help`. `cs25 vq`만 약 2초, 나머지는 0.1초 안에 끝납니다.

## 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/cs25            # 전체 강의
python3 scripts/lab_run.py ai-models/cs25 05         # 05 강의만
python3 scripts/lab_run.py ai-models/cs25 --fill 05  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## 실제 시스템으로 넘어가려면

이 LAB은 개념 확인용입니다. 실제 분산 학습은 [분산 학습 인프라](../../../ai-mlops/distributed-training/README.md)의 Docker Slurm 클러스터, 실제 서빙은 [vLLM](../../../ai-inference/vllm/README.md)과 [클라우드 GPU 서빙](../../../ai-inference/cloud-gpu-serving/README.md)으로 이어집니다. 클라우드 GPU를 빌리면 시간당 요금이 들므로 [GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md)의 요금표로 먼저 계산하세요.
