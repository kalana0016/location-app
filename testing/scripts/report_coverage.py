import html
import json
import os
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "testing" / "reports"


def source_path(url):
    parsed = urlparse(url)
    if parsed.scheme != "file":
        return None
    raw = unquote(parsed.path)
    if os.name == "nt" and raw.startswith("/") and len(raw) > 2 and raw[2] == ":":
        raw = raw[1:]
    path = Path(raw)
    try:
        resolved = path.resolve()
        resolved.relative_to((ROOT / "src").resolve())
    except (OSError, ValueError):
        return None
    return resolved


def collect_coverage(run_dir):
    functions = {}
    modules = {}
    for report_path in run_dir.glob("*.json"):
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        files = report.get("result", [])
        if isinstance(files, dict):
            files = files.get("files", [])
        for file in files:
            source = source_path(file.get("url", ""))
            if source is None or source.suffix != ".ts":
                continue
            relative = source.relative_to(ROOT).as_posix()
            modules.setdefault(relative, set())
            for function in file.get("functions", []):
                ranges = function.get("ranges", [])
                if not ranges:
                    continue
                first = ranges[0]
                key = (relative, function.get("functionName", ""), first["startOffset"], first["endOffset"])
                functions[key] = max(functions.get(key, 0), first.get("count", 0))
                modules[relative].add(key)

    module_rows = []
    for module, keys in sorted(modules.items()):
        covered = sum(functions[key] > 0 for key in keys)
        total = len(keys)
        module_rows.append({
            "module": module,
            "covered": covered,
            "total": total,
            "percent": round(covered * 100 / total, 1) if total else 0.0,
        })
    covered_total = sum(row["covered"] for row in module_rows)
    function_total = sum(row["total"] for row in module_rows)
    percent = round(covered_total * 100 / function_total, 1) if function_total else 0.0
    return {
        "metric": "V8 function coverage for TypeScript modules loaded by automated tests",
        "covered_functions": covered_total,
        "total_functions": function_total,
        "percent": percent,
        "modules": module_rows,
    }


def main():
    run_id_path = REPORTS / "latest-v8-run.txt"
    if not run_id_path.exists():
        raise SystemExit("No V8 coverage run found. Run pytest before generating coverage.")
    run_id = run_id_path.read_text(encoding="utf-8").strip()
    run_dir = REPORTS / "v8-coverage" / run_id
    summary = collect_coverage(run_dir)
    (REPORTS / "coverage-summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    coverage_dir = REPORTS / "coverage"
    coverage_dir.mkdir(parents=True, exist_ok=True)
    rows = "".join(
        "<tr><td>{}</td><td>{}/{}</td><td>{:.1f}%</td></tr>".format(
            html.escape(row["module"]), row["covered"], row["total"], row["percent"]
        )
        for row in summary["modules"]
    )
    page = f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>TypeScript function coverage</title>
<style>body{{font:16px Segoe UI,Arial;margin:2rem;color:#222}}table{{border-collapse:collapse}}
th,td{{border:1px solid #bbb;padding:.5rem;text-align:left}}th{{background:#1f4e3d;color:#fff}}
.note{{max-width:70rem;background:#fff8dc;padding:.8rem}}</style>
<h1>TypeScript function coverage</h1>
<p>{summary["covered_functions"]}/{summary["total_functions"]} functions hit:
<strong>{summary["percent"]:.1f}%</strong></p>
<p class="note">This is V8 function coverage for TypeScript modules loaded by the
automated tests, not whole-app statement or branch coverage. UI modules not loaded
by the test bridge are excluded.</p>
<table><thead><tr><th>Module</th><th>Functions hit / total</th><th>Coverage</th></tr></thead>
<tbody>{rows}</tbody></table></html>"""
    (coverage_dir / "index.html").write_text(page, encoding="utf-8")
    cleanup_failures = []
    for generated_file in run_dir.iterdir():
        if generated_file.is_file() and generated_file.suffix == ".json":
            try:
                generated_file.unlink()
            except PermissionError as error:
                cleanup_failures.append((generated_file.name, str(error)))
    if not cleanup_failures:
        run_dir.rmdir()
    else:
        print(
            "V8 raw data retained for files locked by another process: "
            + ", ".join(name for name, _ in cleanup_failures)
        )
    print(f"TypeScript function coverage: {summary['percent']:.1f}%")


if __name__ == "__main__":
    main()
