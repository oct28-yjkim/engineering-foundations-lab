# Local exercises only. The scripts do not connect to AWS.
lab_up() {
  python3 -c 'import sys, sqlite3; sys.exit(0 if sys.version_info >= (3, 9) and sqlite3.sqlite_version_info >= (3, 24) else 1)' ||
    { echo 'FAIL: Python >=3.9, SQLite >=3.24 required'; return 1; }
}

lab_check() {
  python3 -B -m unittest discover -s managed-cloud/aws-reliability/labs -p 'test_*.py' ||
    { echo 'FAIL: local exercise checks'; return 1; }
}

lab_down() {
  echo "Local exercises finished. No persistent resources."
}
