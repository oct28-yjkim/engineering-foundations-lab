lab_up() {
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'
}
lab_check() {
  python3 -B -m unittest discover -s managed-cloud/bedrock/labs -p 'test_*.py'
}
lab_down() {
  echo "No cloud resources created."
}
