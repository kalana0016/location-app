"""The repository contains no Flask app, so there are no Flask routes to invoke."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_API_001_confirms_flask_backend_is_absent():
    """Keep the workbook's API row explicitly Not Applicable until a backend exists."""
    app_python_files = [
        ROOT / "app.py",
        ROOT / "server.py",
        ROOT / "backend" / "app.py",
        ROOT / "backend" / "server.py",
    ]
    assert not any(path.exists() for path in app_python_files)
