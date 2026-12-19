"""Behavioral checks using fake CLI responses; never contacts a cloud."""

import contextlib
import io
import json
import os
import subprocess
import unittest
from unittest.mock import Mock, patch

import observe


PROJECT = "11111111-1111-1111-1111-111111111111"
SERVER = "22222222-2222-2222-2222-222222222222"
VOLUME = "33333333-3333-3333-3333-333333333333"
OTHER = "44444444-4444-4444-4444-444444444444"
RUN = ["--run", "--cloud", "lab", "--expect-project-id", PROJECT, "--server", SERVER]


def response(data, code=0, stderr=""):
    return subprocess.CompletedProcess([], code, json.dumps(data), stderr)


class ObserveTests(unittest.TestCase):
    def invoke(self, arguments, runner):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = observe.main(arguments, runner=runner)
        return code, json.loads(output.getvalue()), output.getvalue()

    def test_default_and_explicit_plan_never_spawn_cli(self):
        for args in ([], RUN[1:]):
            with self.subTest(args=args):
                runner = Mock(side_effect=AssertionError("must not execute"))
                code, report, _ = self.invoke(args, runner)
                self.assertEqual(code, 0)
                self.assertEqual(report["mode"], "PLAN")
                runner.assert_not_called()

    def test_scope_mismatch_stops_before_resource_reads(self):
        runner = Mock(return_value=response({"project_id": OTHER, "id": "SECRET_TOKEN"}))
        code, report, raw = self.invoke(RUN, runner)
        self.assertEqual(code, 1)
        self.assertEqual(report["error"], "project_mismatch")
        self.assertEqual(runner.call_count, 1)
        self.assertNotIn("SECRET_TOKEN", raw)

    def test_only_allowed_fields_and_normalized_scope(self):
        runner = Mock(side_effect=[
            response({"project_id": PROJECT.replace("-", ""), "id": "SECRET_TOKEN"}),
            response({"id": SERVER, "status": "ACTIVE", "user_data": "SECRET_USER_DATA"}),
        ])
        code, report, raw = self.invoke(RUN, runner)
        self.assertEqual(code, 0)
        self.assertEqual(report["observations"][0]["fields"], {"id": SERVER, "status": "ACTIVE"})
        self.assertNotIn("SECRET", raw)
        for call in runner.call_args_list:
            self.assertFalse(call.kwargs["shell"])
            self.assertEqual(call.kwargs["timeout"], 20)
        command = runner.call_args_list[1].args[0]
        self.assertEqual(command[:6], ["openstack", "--os-cloud", "lab", "server", "show", SERVER])

    def test_timeout_is_partial_failure_and_does_not_leak_or_skip_next_read(self):
        runner = Mock(side_effect=[
            response({"project_id": PROJECT}),
            subprocess.TimeoutExpired("openstack", 20, output="SECRET_TOKEN"),
            response({"id": VOLUME, "status": "available", "size": 1}),
        ])
        code, report, raw = self.invoke(RUN + ["--volume", VOLUME], runner)
        self.assertEqual(code, 1)
        self.assertFalse(report["all_reads_ok"])
        self.assertEqual(report["observations"][0]["error"], "cli_timeout")
        self.assertTrue(report["observations"][1]["read_ok"])
        self.assertNotIn("SECRET_TOKEN", raw)

    def test_cli_error_suppresses_raw_diagnostics(self):
        runner = Mock(return_value=response({"id": "SECRET"}, code=1, stderr="Authorization: SECRET"))
        code, report, raw = self.invoke(RUN, runner)
        self.assertEqual(code, 1)
        self.assertEqual(report["error"], "cli_failed")
        self.assertNotIn("SECRET", raw)

    def test_missing_cli_fails_without_traceback(self):
        code, report, _ = self.invoke(RUN, Mock(side_effect=FileNotFoundError("private/path")))
        self.assertEqual(code, 1)
        self.assertEqual(report["error"], "cli_unavailable")

    def test_invalid_json_and_missing_scope_fail_closed(self):
        cases = [
            (subprocess.CompletedProcess([], 0, "SECRET invalid json", ""), "invalid_json"),
            (response([]), "invalid_response_shape"),
            (response({}), "missing_field"),
            (response({"project_id": {"secret": "SECRET"}}), "invalid_field_type"),
            (response({"project_id": None}), "invalid_project_scope"),
        ]
        for reply, expected in cases:
            with self.subTest(expected=expected):
                runner = Mock(return_value=reply)
                code, report, raw = self.invoke(RUN, runner)
                self.assertEqual(code, 1)
                self.assertEqual(report["error"], expected)
                self.assertEqual(runner.call_count, 1)
                self.assertNotIn("SECRET", raw)

    def test_wrong_resource_id_is_not_reported_as_success(self):
        runner = Mock(side_effect=[response({"project_id": PROJECT}), response({"id": OTHER, "status": "ACTIVE"})])
        code, report, _ = self.invoke(RUN, runner)
        self.assertEqual(code, 1)
        self.assertEqual(report["observations"][0]["error"], "resource_id_mismatch")

    def test_environment_cannot_silently_override_named_cloud(self):
        with patch.dict(os.environ, {"OS_TOKEN": "SECRET", "OS_AUTH_URL": "wrong", "OS_PROJECT_ID": OTHER,
                                    "OS_CLIENT_CONFIG_FILE": "/private/clouds.yaml", "PATH": "bin"}, clear=True):
            env = observe.child_environment()
        self.assertEqual(env, {"OS_CLIENT_CONFIG_FILE": "/private/clouds.yaml", "PATH": "bin"})

    def test_run_validation_prevents_cli_execution(self):
        cases = [["--run"], RUN + ["--timeout", "0"], RUN + ["--timeout", "61"],
                 RUN + ["--server", "not-a-uuid"], RUN + ["--cloud", "bad;command"]]
        for args in cases:
            with self.subTest(args=args):
                runner = Mock()
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    observe.main(args, runner=runner)
                runner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
