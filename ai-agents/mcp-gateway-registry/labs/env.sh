# 헤더 테스트는 Python 표준 라이브러리로 임시 루프백 서버를 실행한 뒤 닫는다.
lab_up() {
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' ||
    { echo 'FAIL: Python >=3.9 required'; return 1; }
}

lab_check() {
  python3 -B -m unittest discover -s ai-agents/mcp-gateway-registry/labs -p 'test_*.py'
}

lab_down() {
  echo "Local exercise finished. No persistent resources."
}
