#!/usr/bin/env bash
# 04 강의용 매퍼: 입력 한 줄을 받아 N초 기다린 뒤 "호스트<TAB>줄"을 출력(어느 노드에서 돌았는지 기록).
# 표준 오류에는 컨테이너 로그(yarn logs)로 확인할 수 있게 실행 위치를 남깁니다.
sleep "${SLEEP_SECONDS:-4}"
while read -r line; do printf '%s\t%s\n' "$(hostname)" "$line"; done
echo "map on $(hostname)" >&2
