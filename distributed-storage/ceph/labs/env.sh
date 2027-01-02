#!/usr/bin/env bash
# 저장소 루트에서 source distributed-storage/ceph/labs/env.sh
CEPH_LESSON_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 필요"; return 1; }
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' || {
    echo "FAIL: Python 3.8 이상 필요"; return 1;
  }
  echo "Ceph 원리 실습 준비 완료 (Python, 클러스터 연결 없음)"
}

lab_check() {
  local result
  result="$(python3 -B "$CEPH_LESSON_DIR/demo.py" all)" || {
    echo "FAIL: Python 예제 실행 오류"; return 1;
  }
  grep -Fqx "b 정지 | a c | 2/3" <<<"$result" &&
    grep -Fqx "d에 복구 | a c d | 3/3 | 내용 동일" <<<"$result" || {
    echo "FAIL: 복구 단계의 사본 수와 내용을 확인하세요."; return 1;
  }
  echo "OK: 원리 실습 12개 실행, 사본 2개에서 3개로 복구 확인"
}

lab_down() {
  echo "정리 완료: 임시 폴더는 예제 종료 시 정리되며 서버와 볼륨을 만들지 않습니다."
}
