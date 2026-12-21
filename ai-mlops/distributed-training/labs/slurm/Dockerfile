# Slurm 23.11.4 (Ubuntu 24.04 apt) + munge. GPU 없이 스케줄러 동작을 익히는 실습용 이미지
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends slurm-wlm munge libpmix2t64 python3 iproute2 procps \
 && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /var/spool/slurmctld /var/spool/slurmd /var/log/slurm /run/munge \
 && chown -R slurm:slurm /var/spool/slurmctld /var/spool/slurmd /var/log/slurm \
 && chown munge:munge /run/munge
COPY slurm.conf cgroup.conf /etc/slurm/
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
