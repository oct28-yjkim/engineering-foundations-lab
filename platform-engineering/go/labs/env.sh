# Run from the repository root. All state is scoped to one process.
lab_up() {
  go version || { echo 'FAIL: Go 1.22 이상'; return 1; }
}
lab_check() {
  go -C platform-engineering/go/labs test ./...
}
lab_down() {
  echo "No persistent lab resources."
}
