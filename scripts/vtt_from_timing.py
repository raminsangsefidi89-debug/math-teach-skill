#!/usr/bin/env python3
"""ساخت زیرنویس فارسی از timing.json وقتی خود رندر زیرنویس خالی گذاشته است.

بعضی موتورهای گویندگی طول هر خط را برنمی‌گردانند و `write_vtt` قدیمی cue‌ای
نمی‌نوشت؛ نتیجه یک `.fa.vtt` هفت‌بایتی با فقط «WEBVTT» بود. این ابزار از متن
واقعی گویندگی (که در `build.py` همان درس ثبت شده) و بازه‌های `timing.json`
(که از طول واقعی صدا ساخته شده) زیرنویس درست می‌سازد.

اجرا:  python3 scripts/vtt_from_timing.py <slug> [<slug> ...]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_REF = "origin/render-artifacts"


def narration_lines(slug: str) -> list[str]:
    text = (ROOT / "video" / "lessons" / slug / "build.py").read_text(encoding="utf-8")
    block = re.search(r"NARRATION: list\[.*?\] = \[(.*?)LEAD_IN", text, re.S)
    if not block:
        raise SystemExit(f"خطوط گویندگی پیدا نشد: {slug}")
    return re.findall(r'\("s\d+", "(.*?)", (?:None|[\d.]+)\)', block.group(1))


def timing(slug: str) -> dict:
    raw = subprocess.run(
        ["git", "show", f"{ARTIFACTS_REF}:lesson-{slug}-final/timing.json"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout
    return json.loads(raw.decode("utf-8"))


def stamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def build(slug: str) -> Path:
    lines = narration_lines(slug)
    data = timing(slug)
    segments = [(float(a), float(b)) for a, b in data["seg"]]
    if len(segments) != len(lines):
        raise SystemExit(f"تعداد بازه‌ها و خط‌ها یکی نیست: {slug} ({len(segments)} ≠ {len(lines)})")
    out = ["WEBVTT", ""]
    for index, ((start, end), text) in enumerate(zip(segments, lines), start=1):
        cue_end = min(end + 0.4, end + 1.2)
        if index < len(segments):
            cue_end = min(cue_end, segments[index][0] - 0.06)
        cue_end = max(cue_end, start + 0.8)
        out.append(str(index))
        out.append(f"{stamp(start)} --> {stamp(cue_end)} line:86% position:50% align:middle")
        out.append(text)
        out.append("")
    path = ROOT / "media" / f"{slug}.fa.vtt"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"زیرنویس نوشته شد: media/{slug}.fa.vtt ({len(lines)} خط)")
    return path


def main(argv: list[str]) -> int:
    slugs = argv[1:]
    if not slugs:
        raise SystemExit(__doc__)
    for slug in slugs:
        build(slug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
