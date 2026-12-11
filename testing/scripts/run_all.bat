@echo off
setlocal
cd /d "%~dp0\..\.."
if not exist testing\reports mkdir testing\reports
set COVERAGE_FILE=testing\reports\.coverage
python -m pip install -r testing\requirements-test.txt
if errorlevel 1 exit /b %errorlevel%
python -m pytest -c testing\pytest.ini testing --cov=testing --cov-report=html:testing/reports/python-coverage --html=testing/reports/pytest-report.html --self-contained-html --junitxml=testing/reports/junit.xml -vv
set TEST_EXIT=%ERRORLEVEL%
python testing\scripts\report_coverage.py
if errorlevel 1 exit /b %errorlevel%
python testing\scripts\generate_excel.py
if errorlevel 1 exit /b %errorlevel%
start "" "%CD%\testing\reports\pytest-report.html"
if not "%TEST_EXIT%"=="0" exit /b %TEST_EXIT%
endlocal
