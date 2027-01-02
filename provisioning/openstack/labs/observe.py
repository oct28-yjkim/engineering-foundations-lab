"""Opt-in, bounded OpenStack CLI observations. No resource mutations."""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone


FIELDS = {
    "server": ("id", "status"),
    "network": ("id", "status", "mtu"),
    "volume": ("id", "status", "size"),
}


class ObservationError(Exception):
    """Contains only a fixed, non-sensitive error category."""


def uuid_value(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise argparse.ArgumentTypeError("expected a UUID") from exc


def cloud_value(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value):
        raise argparse.ArgumentTypeError("invalid cloud alias")
    return value


def child_environment():
    # Avoid ambient OS_TOKEN/OS_PROJECT_ID/OS_AUTH_URL overriding clouds.yaml.
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith("OS_")
        or key.upper() == "OS_CLIENT_CONFIG_FILE"
    }


def call_cli(cloud, arguments, columns, timeout, runner):
    command = ["openstack", "--os-cloud", cloud, *arguments, "-f", "json"]
    for column in columns:
        command.extend(["-c", column])
    started = time.monotonic()
    try:
        result = runner(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            env=child_environment(),
            shell=False,
        )
    except subprocess.TimeoutExpired:
        # Timeout exceptions may carry partial stdout/stderr with credentials.
        raise ObservationError("cli_timeout") from None
    except OSError:
        raise ObservationError("cli_unavailable") from None
    duration_ms = round((time.monotonic() - started) * 1000, 3)
    if result.returncode != 0:
        # Never publish raw CLI diagnostics, debug headers or token bodies.
        raise ObservationError("cli_failed")
    try:
        data = json.loads(result.stdout)
    except (json.JSONDecodeError, TypeError):
        raise ObservationError("invalid_json") from None
    if not isinstance(data, dict):
        raise ObservationError("invalid_response_shape")
    projected = {}
    for column in columns:
        if column not in data:
            raise ObservationError("missing_field")
        value = data[column]
        if not isinstance(value, (str, int, float, bool, type(None))):
            raise ObservationError("invalid_field_type")
        projected[column] = value
    return projected, duration_ms


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--run", action="store_true", help="perform authenticated reads")
    result.add_argument("--cloud", type=cloud_value)
    result.add_argument("--expect-project-id", type=uuid_value)
    result.add_argument("--timeout", type=int, default=20, help="seconds per CLI command (1-60)")
    for kind in FIELDS:
        result.add_argument("--" + kind, type=uuid_value, help="one exact resource UUID")
    return result


def main(argv=None, runner=None):
    args_parser = parser()
    args = args_parser.parse_args(argv)
    if not 1 <= args.timeout <= 60:
        args_parser.error("timeout must be between 1 and 60 seconds")
    resources = [(kind, getattr(args, kind)) for kind in FIELDS if getattr(args, kind)]
    if not args.run:
        print(json.dumps({
            "mode": "PLAN",
            "network_calls": 0,
            "resource_mutations": 0,
            "requires": ["--run", "--cloud", "--expect-project-id", "at least one resource UUID"],
            "requested": [{"kind": kind, "id": rid, "fields": list(FIELDS[kind])}
                          for kind, rid in resources],
            "note": "No authentication or OpenStack CLI execution occurred.",
        }, indent=2))
        return 0
    if not args.cloud or not args.expect_project_id or not resources:
        args_parser.error("--run requires cloud, expected project UUID, and at least one resource UUID")
    runner = runner or subprocess.run
    report = {
        "mode": "CLOUD-READ",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cloud": args.cloud,
        "expected_project_id": args.expect_project_id,
        "resource_mutations": 0,
        "observations": [],
    }
    try:
        scope, _ = call_cli(args.cloud, ["token", "issue"], ["project_id"], args.timeout, runner)
        try:
            actual_project = uuid_value(scope["project_id"])
        except argparse.ArgumentTypeError:
            raise ObservationError("invalid_project_scope") from None
        if actual_project != args.expect_project_id:
            raise ObservationError("project_mismatch")
    except ObservationError as exc:
        report["error"] = str(exc)
        print(json.dumps(report, indent=2))
        return 1
    failed = False
    for kind, rid in resources:
        observation = {"kind": kind, "requested_id": rid}
        try:
            data, duration = call_cli(
                args.cloud, [kind, "show", rid], FIELDS[kind], args.timeout, runner
            )
            try:
                actual_id = uuid_value(data["id"])
            except argparse.ArgumentTypeError:
                raise ObservationError("invalid_resource_id") from None
            if actual_id != rid:
                raise ObservationError("resource_id_mismatch")
            observation.update({"fields": data, "cli_duration_ms": duration, "read_ok": True})
        except ObservationError as exc:
            failed = True
            observation.update({"read_ok": False, "error": str(exc)})
        report["observations"].append(observation)
    report["all_reads_ok"] = not failed
    report["note"] = "Read success is not a workload, data-integrity, ownership or HA assertion."
    print(json.dumps(report, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
