lab_up() {
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' ||
    { echo "FAIL: Python >=3.10 required"; return 1; }
}

lab_check() {
  python3 -B -m unittest discover -s ai-agents/llm-agent-engineering/labs -p 'test_*.py' ||
    { echo "FAIL: coding agent tests"; return 1; }
}

lab_down() {
  echo "Each exercise closes its own temporary workspace."
}
