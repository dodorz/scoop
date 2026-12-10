#!/usr/bin/env python3
"""Merge weekly install-sweep results into one markdown report.

Exit codes: 0 = all passed, 2 = at least one failure, 1 = report error.
"""
import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        print("usage: install-sweep-report.py <results-dir> <output.md>", file=sys.stderr)
        return 1

    results_dir = Path(sys.argv[1])
    output = Path(sys.argv[2])
    records = []
    for path in sorted(results_dir.rglob("results-*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as error:
            print(f"cannot read {path}: {error}", file=sys.stderr)
            return 1
        if isinstance(data, list):
            records.extend(data)
        elif isinstance(data, dict):
            records.append(data)

    failures = [r for r in records if r.get("status") != "pass"]
    lines = [
        "# Weekly install sweep",
        "",
        f"Checked {len(records)} manifest(s), {len(failures)} failure(s).",
        "",
        "| Manifest | Mode | Result | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for record in records:
        detail = str(record.get("detail", "")).replace("|", "\\|").replace("\n", " ")
        lines.append(
            "| {name} | {mode} | {status} | {detail} |".format(
                name=str(record.get("manifest", "")).replace("|", "\\|"),
                mode=str(record.get("mode", "")),
                status=str(record.get("status", "")),
                detail=detail,
            )
        )

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
