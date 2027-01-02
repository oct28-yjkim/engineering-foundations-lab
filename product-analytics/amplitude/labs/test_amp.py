"""amp.py 정답 계산·트래킹 플랜 검사 단위 테스트. 네트워크·브라우저 없음."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import amp

HERE = pathlib.Path(__file__).resolve().parent
FIX = HERE / "fixtures"


def run(*args: str, work: str | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ, AMP_WORK=work or tempfile.mkdtemp())
    return subprocess.run([sys.executable, "-B", str(HERE / "amp.py"), *args], capture_output=True,
                          text=True, env=env, check=False)


class Oracle(unittest.TestCase):
    def test_funnel_this_order_and_any_order(self):
        steps = "Product Viewed>Checkout Started>Purchase Completed"
        out = run("oracle", "--input", str(FIX / "funnel.jsonl"), "--funnel", steps, "--window", "600").stdout
        self.assertIn("4 -> 2 -> 1", out)
        out = run("oracle", "--input", str(FIX / "funnel.jsonl"), "--funnel", steps, "--window", "600",
                  "--order", "any").stdout
        self.assertIn("4 -> 3 -> 1", out)
        out = run("oracle", "--input", str(FIX / "funnel.jsonl"), "--funnel", steps, "--window", "60").stdout
        self.assertIn("4 -> 1 -> 0", out)

    def test_totals_and_uniques(self):
        out = run("oracle", "--input", str(FIX / "funnel.jsonl")).stdout
        self.assertIn("사용자 5명", out)
        self.assertIn("Purchase Completed=3", out.splitlines()[2])
        self.assertIn("Purchase Completed=2", out.splitlines()[3])

    def test_retention_timezone_changes_cohort(self):
        utc = run("oracle", "--input", str(FIX / "retention.jsonl"), "--retention", "Start,Return", "--days", "2").stdout
        self.assertIn("Day 1: Return On 1/3", utc)
        self.assertIn("Return On or After 2/3", utc)
        kst = run("oracle", "--input", str(FIX / "retention.jsonl"), "--retention", "Start,Return", "--days", "2",
                  "--tz", "+09:00").stdout
        self.assertIn("코호트 ['user-a']", kst)

    def test_identity_rule_last_known_user_and_merge(self):
        rows = [
            {"device_id": "dev-a", "_t": 1},                      # 로그인 전 익명 → 병합
            {"device_id": "dev-a", "user_id": "user-a", "_t": 2},
            {"device_id": "dev-a", "_t": 3},                      # 로그아웃 뒤 익명 → 마지막 사용자
            {"device_id": "dev-b", "_t": 4},                      # 새 디바이스
        ]
        self.assertEqual(amp.resolve_users(rows, naive=False), ["user-a", "user-a", "user-a", "device:dev-b"])
        self.assertEqual(amp.resolve_users(rows, naive=True),
                         ["device:dev-a", "user-a", "device:dev-a", "device:dev-b"])

    def test_dedup_by_insert_id(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            for _ in range(2):
                fh.write(json.dumps({"device_id": "dev-a", "event_type": "A", "time": 1793577600000,
                                     "insert_id": "same"}) + "\n")
        out = run("oracle", "--input", fh.name, "--dedup").stdout
        self.assertIn("이벤트 1개 (insert_id 중복 1개 제거)", out)


class Validate(unittest.TestCase):
    def test_plan_violations(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            rows = [
                {"event_type": "Purchase Completed", "time": 1,
                 "event_properties": {"order_id": "o-1", "price": 12000, "currency": "KRW"}},
                {"event_type": "purchase completed", "time": 2, "event_properties": {}},
                {"event_type": "Purchase Completed", "time": 3,
                 "event_properties": {"order_id": "o-2", "price": "12000원", "currency": "KRW", "email": "x"}},
            ]
            fh.writelines(json.dumps(r) + "\n" for r in rows)
        res = run("validate", str(FIX / "tracking-plan.json"), "--input", fh.name, "--strict")
        self.assertEqual(res.returncode, 1)
        self.assertIn("플랜에 없는 이벤트", res.stdout)
        self.assertIn("price 타입 str", res.stdout)
        self.assertIn("플랜에 없는 속성 email", res.stdout)
        self.assertIn("위반 3개", res.stdout)


class Ledger(unittest.TestCase):
    def test_ledger_counts(self):
        work = tempfile.mkdtemp()
        steps = [{"n": 1, "step": "init"}, {"n": 2, "step": "track:A", "code": 500},
                 {"n": 3, "step": "track:B", "code": 0}, {"n": 4, "step": "track:C", "code": 200}]
        pathlib.Path(work, "result.json").write_text(json.dumps(steps))
        reqs = [{"seq": 1, "status": 500, "events": [{"insert_id": "a"}, {"insert_id": "c"}]},
                {"seq": 2, "status": 200, "events": [{"insert_id": "c"}]}]
        pathlib.Path(work, "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in reqs))
        out = run("ledger", work=work).stdout
        self.assertIn("1. 앱이 부른 track: 3", out)
        self.assertIn("2. SDK가 건너뜀(code 0, opt-out): 1", out)
        self.assertIn("3. 전송한 이벤트(고유 insert_id): 2", out)
        self.assertIn("4. 수락된 이벤트(상태 200 요청): 1", out)


if __name__ == "__main__":
    unittest.main()
