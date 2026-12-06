#!/bin/bash
#SBATCH --job-name=ring-allreduce
#SBATCH --nodes=3
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=2
#SBATCH --output=/shared/jobs/%x-%j.out
# 첫 노드를 rendezvous 주소로 씁니다. 노드 이름이 연속 번호라고 가정하지 않습니다.
export MASTER_ADDR=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -1)
export MASTER_PORT=29500
echo "job $SLURM_JOB_ID nodes=$SLURM_JOB_NODELIST master=$MASTER_ADDR"
srun python3 /shared/jobs/ring_allreduce.py --sizes 8K,64K,512K,4M
