import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT / "testing"
REPORTS = TESTING / "reports"
BRIDGE = TESTING / "scripts" / "ts_bridge.cjs"
RUN_ID = f"{int(time.time())}-{uuid.uuid4().hex[:8]}"


def pytest_configure(config):
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "v8-coverage" / RUN_ID).mkdir(parents=True, exist_ok=True)
    os.environ["TEST_RUN_ID"] = RUN_ID
    (REPORTS / "latest-v8-run.txt").write_text(RUN_ID, encoding="utf-8")


@pytest.fixture
def call_source():
    def call(module, export, *args, fetch=None, supabase=None, geocode=None, live=False):
        config = {
            "module": module,
            "export": export,
            "args": list(args),
            "fetch": fetch,
            "supabase": supabase,
            "geocode": geocode,
            "live": live,
        }
        environment = os.environ.copy()
        environment["NODE_V8_COVERAGE"] = str(REPORTS / "v8-coverage" / RUN_ID)
        command = ["node", str(BRIDGE)]
        if live:
            config["live"] = True
        completed = subprocess.run(
            command,
            input=json.dumps(config),
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=ROOT,
            env=environment,
            timeout=30,
            check=False,
        )
        if completed.returncode != 0:
            pytest.fail(f"TypeScript bridge failed: {completed.stderr or completed.stdout}")
        return json.loads(completed.stdout)

    return call


@pytest.fixture
def read_fixture():
    def read(name):
        return json.loads((TESTING / "test_data" / name).read_text(encoding="utf-8"))

    return read


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


def pytest_sessionfinish(session, exitstatus):
    results = {}
    for item in session.items:
        match = re.search(r"(?:^|_)(UT|IT)_(\d{3})(?:_|$)", item.name)
        if not match:
            continue
        case_id = f"{match.group(1)}-{match.group(2)}"
        reports = [
            getattr(item, f"rep_{phase}", None)
            for phase in ("setup", "call", "teardown")
        ]
        outcomes = [report.outcome for report in reports if report is not None]
        if "failed" in outcomes:
            status = "Fail"
            detail = next(
                (report.longreprtext for report in reports
                 if report is not None and report.failed),
                "Automated assertion failed.",
            )
        elif "skipped" in outcomes:
            status = "Not Run (manual)"
            detail = next(
                (str(report.longrepr) for report in reports
                 if report is not None and report.skipped),
                "Skipped by test configuration.",
            )
        else:
            status = "Pass"
            detail = "Automated assertions passed."
        results[case_id] = {"status": status, "actual": detail}
    (REPORTS / "test-results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
