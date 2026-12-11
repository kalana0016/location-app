#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/../.."
mkdir -p testing/reports
export COVERAGE_FILE=testing/reports/.coverage
python -m pip install -r testing/requirements-test.txt
python -m pytest -c testing/pytest.ini testing \
  --cov=testing --cov-report=html:testing/reports/python-coverage \
  --html=testing/reports/pytest-report.html --self-contained-html \
  --junitxml=testing/reports/junit.xml -vv || TEST_EXIT=$?
python testing/scripts/report_coverage.py
python testing/scripts/generate_excel.py
if [ -n "${TEST_EXIT:-}" ]; then
  exit "$TEST_EXIT"
fi
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open testing/reports/pytest-report.html >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then
  open testing/reports/pytest-report.html >/dev/null 2>&1 || true
fi
