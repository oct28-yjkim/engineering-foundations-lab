# Local Python process only. No gcloud, kubectl, project state or persistent ports.
lab_up() {
  python3 -c 'import sys, sqlite3; sys.exit(0 if sys.version_info >= (3, 9) and sqlite3.sqlite_version_info >= (3, 25) else 1)' ||
    { echo 'FAIL: Python >=3.9 and SQLite >=3.25 required'; return 1; }
}
lab_check() {
  python3 -B -m unittest discover -s managed-cloud/gcp-reliability/labs -p 'test_*.py'
}
lab_down() {
  echo "Local only. Servers and in-memory databases close on process exit."
}
