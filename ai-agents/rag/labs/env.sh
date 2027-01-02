# No persistent state and no model or network calls in the default examples.
lab_up() {
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'
}

lab_check() {
  python3 -B -m unittest discover -s ai-agents/rag/labs -p 'test_*.py'
}

lab_down() {
  echo "No resources to release."
}
