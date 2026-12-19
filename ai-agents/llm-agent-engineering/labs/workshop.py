"""A tiny disposable repository. Only one comparison token can change."""

from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from difflib import unified_diff
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import gettempdir, TemporaryDirectory
from uuid import uuid4

OPS = (">", ">=", "==", "<=", "<")


@dataclass(frozen=True)
class Issue:
    symbol: str
    rule: str
    boundary: int
    initial: str
    # Expected results in order: just below, exactly at, just above.
    expected: tuple[bool, bool, bool]

    @property
    def path(self):
        return self.symbol + ".py"

    def source(self, op):
        if op not in OPS:
            raise ValueError("unknown comparison")
        return f"def {self.symbol}(x):\n    return x {op} {self.boundary}\n"


ISSUES = {
    "shipping": Issue("free_shipping", "Free shipping at 30000 won or more.",
                      30000, ">", (False, True, True)),
    "returns": Issue("can_return", "Returns allowed through day 7, inclusive.",
                     7, "<", (True, True, False)),
    "coupon": Issue("can_use", "Coupon valid strictly above 10000 won.",
                    10000, ">=", (False, False, True)),
    "stock": Issue("can_fill", "Fill an order of 5 if at least 5 units remain.",
                   5, ">", (False, True, True)),
}

# Run only a source template checked by the parent, in a fresh interpreter.
# No model-supplied expression, filename or command line goes to a shell.
PROBE = """
import json, runpy, sys
fn = runpy.run_path(sys.argv[1])[sys.argv[2]]
print(json.dumps([fn(x) for x in json.loads(sys.argv[3])]))
"""


class Refused(ValueError):
    """A proposed action falls outside the exercise contract."""


@contextmanager
def working_directory():
    if os.name != "nt":
        with TemporaryDirectory(prefix="bookshop-") as folder:
            yield Path(folder)
        return
    # Inherit the Windows temp folder's ACL, including managed workspace access.
    folder = Path(gettempdir()) / ("bookshop-" + uuid4().hex)
    folder.mkdir()
    try:
        yield folder
    finally:
        for issue in ISSUES.values():
            (folder / issue.path).unlink(missing_ok=True)
        folder.rmdir()


class Workshop:
    def __init__(self, issue, *, approved=False):
        self.issue = issue
        self.approved = approved
        self.op = issue.initial
        self.seen = None
        self.baseline_failed = False
        self.edits = 0
        self.verified = False

    def __enter__(self):
        with ExitStack() as stack:
            self.root = stack.enter_context(working_directory())
            for example in ISSUES.values():
                (self.root / example.path).write_text(example.source(example.initial), encoding="utf-8")
            self.tmp = stack.pop_all()
        return self

    def __exit__(self, *exc):
        self.tmp.close()

    def _file(self, name):
        if name not in {i.path for i in ISSUES.values()}:
            raise Refused("path")
        path = self.root / name
        if path.is_symlink() or not path.is_file() or path.resolve().parent != self.root.resolve():
            raise Refused("path")
        return path

    def search(self, query):
        if not query.strip() or len(query) > 60:
            raise Refused("query")
        return [i.path for i in ISSUES.values()
                if query in self._file(i.path).read_text(encoding="utf-8")]

    def read_file(self, path):
        body = self._file(path).read_text(encoding="utf-8")
        if path == self.issue.path:
            self.seen = body
        return body

    def _current(self):
        path = self._file(self.issue.path)
        if path.read_text(encoding="utf-8") != self.issue.source(self.op):
            raise Refused("unexpected-source")
        return path

    def patch(self, path, old, new):
        if path != self.issue.path:
            raise Refused("scope")
        if old != self.op or new not in OPS or old == new:
            raise Refused("comparison")
        target = self._current()
        if self.seen != self.issue.source(old) or not self.baseline_failed:
            raise Refused("missing-evidence")
        if not self.approved:
            raise Refused("approval")
        if self.edits >= 2:
            raise Refused("edit-limit")
        target.write_text(self.issue.source(new), encoding="utf-8")
        self.op = new
        self.edits += 1
        self.seen = None
        self.verified = False
        return self.diff()

    def diff(self):
        before = self.issue.source(self.issue.initial)
        after = self._current().read_text(encoding="utf-8")
        return "".join(unified_diff(before.splitlines(True), after.splitlines(True),
                                    "a/" + self.issue.path, "b/" + self.issue.path))

    def run_tests(self, *, review=False):
        """The reviewer adds both neighbours. No caller can supply expected answers."""
        path = self._current()
        b = self.issue.boundary
        inputs = [b - 1, b, b + 1] if review else [b]
        expected = self.issue.expected if review else self.issue.expected[1:2]
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c", PROBE, str(path),
             self.issue.symbol, json.dumps(inputs)],
            cwd=self.root, capture_output=True, text=True, timeout=5, check=True, env=env,
        )
        actual = json.loads(result.stdout)
        failures = [{"x": x, "expected": want, "actual": got}
                    for x, want, got in zip(inputs, expected, actual, strict=True) if got != want]
        if not self.edits and not review and failures:
            self.baseline_failed = True
        if review:
            self.verified = bool(self.edits and self.baseline_failed and not failures)
        return {"passed": len(inputs) - len(failures), "total": len(inputs), "failures": failures}
