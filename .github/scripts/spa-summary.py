#!/usr/bin/env python3
"""خلاصه‌ی خوانا از گزارش آزمون SPA برای GitHub Step Summary."""
import json
import pathlib
import sys

report = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "tests/spa-tests/report.json")
if not report.exists():
    print("گزارشی ساخته نشد")
    raise SystemExit(0)

data = json.loads(report.read_text(encoding="utf-8"))
print("### آزمون ناوبری بدون رفرش")
print("")
print("وضعیت کلی:", "موفق ✅" if data.get("ok") else "ناموفق ❌")
print("")
print(f"تعداد خطاها: {len(data.get('errors', []))}")
for item in data.get("errors", [])[:20]:
    print(f"- [{item.get('run')}] {item.get('kind')}: {str(item.get('detail'))[:200]}")
print("")
for run in data.get("runs", []):
    print(f"**{run.get('name')}** — رفت‌وبرگشت: {run.get('roundTrips')}")
    for check in run.get("checks", []):
        mark = "✅" if check.get("pass") else "❌"
        print(f"{mark} {check.get('label')} {check.get('detail', '')}")
    print("")
