# Python 표준 라이브러리로 실행하며 별도 서비스는 띄우지 않는다.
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
