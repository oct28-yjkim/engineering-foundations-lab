# 실행 검증 범위

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [02강 느린 노드와 집합 통신](../lessons/02-collectives.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py ai-mlops/distributed-training 02`를 실행했습니다. 기본 실행 대상 3개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039447)

**LAB 5-3**　Ubuntu Slurm 3노드에서 50 Mbit/s 제한을 적용했습니다. 세 크기 모두 OK였고 16 MiB에서 busbw는 6.1 MB/s였습니다. 유료 GPU 단계는 제외했습니다.

[코스 홈](../README.md)

2026-12-06에 클라우드 컨테이너(Ubuntu 24.04, Docker 29.9, cgroup v1, 4 CPU)에서 확인한 범위입니다.

| LAB | 상태 | 확인한 내용 |
| --- | --- | --- |
| 00 통신 시간 계산 | 실행함 | 출력 수치가 강의 본문과 같음 |
| 01 Slurm 3노드 | 실행함 | Slurm 23.11.4, `sinfo` idle 3노드, munge `Success (0)`, `srun --mpi=list`에 pmix, rank·local 번호, `sbatch` 결과 파일 |
| 01 함정 재현 | 실행함 | `--export=FOO=1`에서 `execve(): bash: No such file or directory`, `-c2`로 CPU 2개 배정, `--immediate` 실패 메시지, node3 정지 시 `idle*` → `down*` → 재시작 후 `idle` |
| 02 ring all-reduce | 실행함 | rank 2·3·6개에서 결과 검사 OK, 큰 메시지 교착을 송수신 동시 처리로 수정 후 16 MiB까지 통과 |
| 02 straggler | 실행함 | node3에 `tc tbf 50mbit` → 전체 busbw 약 6 MB/s로 하락. `netem`은 이 커널에 모듈이 없어 `tbf`로 대체 |
| 02 GPU nccl-tests (선택) | 실행 못 함 | GPU 인스턴스 없음. 명령은 튜토리얼 원본 기준이며 nccl-tests 경로는 AMI마다 달라 `ls`로 찾게 함 |
| 03 KubeRay LoRA | 실행 못 함 | AWS 계정 없음. `run.sh`는 `bash -n` 문법 검사만 통과. 각 단계 명령은 튜토리얼 원본(커밋 f7ac3b2)과 같음 |
| 04 EP 배치 계산 | 실행함 | 출력이 강의 본문과 같음 |
| aws-lab.sh | 일부 실행 | `tut_get`(고정 커밋 받기), `lab_start`·`lab_cost` 동작 확인. AWS 호출 함수(`quota_check`·`gpu_left` 등)는 계정이 없어 미실행 |

같은 날 공통 러너(`python3 scripts/lab_run.py ai-mlops/distributed-training`)로 00·01·02·04 강의 블록을 다시 실행해 통과했고, 예상 출력을 실측값으로 채웠습니다. 컨테이너 안 명령은 `n1 <<'SH'`로 넘기도록 바꿨습니다(`bash -s`로 넘기면 `srun`이 표준 입력을 가져가 뒤 줄이 실행되지 않음).

직접 실행할 때 기록해 둘 것: Slurm 버전, Docker·커널 버전, `ring_allreduce.py` 출력 표, (AWS) 실제 걸린 시간과 `lab_cost` 값.
