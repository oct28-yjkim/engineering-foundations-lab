# Run from the repository root. All state is scoped to one process.
lab_up() {
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || { echo 'FAIL: Python 3.9 이상'; return 1; }
}
lab_check() {
  python3 -B -m unittest discover -s platform-engineering/self-service/labs -p 'test_*.py'
}
lab_down() {
  echo "No persistent lab resources."
}
