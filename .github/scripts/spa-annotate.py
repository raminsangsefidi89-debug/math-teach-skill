#!/usr/bin/env python3
"""خطاهای آزمون SPA را به‌صورت annotation برای بازبینی بیرون می‌دهد."""
import json
import pathlib
import sys

report = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "tests/spa-tests/report.json")
if not report.exists():
    print("::error title=spa-report::گزارش آزمون ساخته نشد")
    raise SystemExit(0)

data = json.loads(report.read_text(encoding="utf-8"))
seen = set()
emitted = 0
for item in data.get("errors", []):
    key = (item.get("kind"), str(item.get("detail"))[:120])
    if key in seen:
        continue
    seen.add(key)
    message = f"[{item.get('run')}] {item.get('kind')}: {item.get('detail')}"
    message = message.replace("\n", " | ").replace("%", "%25")[:800]
    print(f"::error title=spa-{item.get('kind')}-{emitted}::{message}")
    emitted += 1
    if emitted >= 9:
        break

for run in data.get("runs", []):
    for check in run.get("checks", []):
        if not check.get("pass"):
            message = f"{check.get('label')} {check.get('detail', '')}".replace("\n", " | ")[:400]
            print(f"::error title=check-{run.get('name')}::{message}")
