#!/usr/bin/env bash
# 호스트의 설정, 블록 장치, 인증서, 네트워크를 물려주지 않는다.
set -eu
cd "$(dirname "$0")"
image=quay.io/ceph/ceph@sha256:4337ac8ac81d40df136e5eac92ca53bb52360a5e039f3d1f7935e729eb5ef42c
exec docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,mode=1777,size=3g \
  --cap-drop ALL --security-opt no-new-privileges --user ceph \
  --memory=6g --pids-limit=1500 --entrypoint /usr/bin/python3 -i \
  "$image" -u - "$@" < live.py
