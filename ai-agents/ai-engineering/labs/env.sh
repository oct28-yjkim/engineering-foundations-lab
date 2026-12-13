# Each example is isolated and removes its own temporary database.
lab_up() {
  python3 -c 'import sqlite3, sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' ||
    { echo 'FAIL: Python >=3.9 with SQLite required'; return 1; }
}

lab_check() {
  python3 -B -m unittest discover -s ai-agents/ai-engineering/labs -p 'test_*.py' ||
    { echo 'FAIL: bookshop tests'; return 1; }
}

lab_down() {
  echo "Bookshop exercises completed. No persistent cloud resources."
}
