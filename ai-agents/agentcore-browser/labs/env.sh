# The shared runner never provisions a browser or cloud resources.
lab_up() {
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'
}
lab_check() {
  python3 -B -m unittest discover -s ai-agents/agentcore-browser/labs -p 'test_*.py'
}
lab_down() {
  echo 'Local checks finished.'
}
