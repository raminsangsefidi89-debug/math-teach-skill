#!/usr/bin/env python3
"""انتشار ویدیوی درس‌های حسابان ۱ در سایت.

برای هر اسلاگ:
  ۱) فایل‌های آرتیفکت را از شاخهٔ `render-artifacts` در `media/` می‌نویسد،
  ۲) مسیرها را در `.gitignore` سفید می‌کند (تلهٔ همیشگی: فایل روی دیسک باشد ولی کامیت نشود،
     یعنی ۴۰۴ در CI),
  ۳) کلید درس را در `media/manifest.json` می‌سازد،
  ۴) `hasVideo` را در `assets/lessons.js` روشن می‌کند،
  ۵) صفحهٔ درس را دوباره می‌سازد تا پلیر ظاهر شود.

اجرا:  python3 scripts/publish_hesaban1_media.py <slug> [<slug> ...]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
ARTIFACTS_REF = "origin/render-artifacts"
GEN = ROOT / "scripts" / "make_hesaban1_lesson.py"
GEN_CH2 = ROOT / "scripts" / "make_hesaban1_ch2.py"
GEN_CHEM = ROOT / "scripts" / "make_chem11_ch1.py"

MANIFEST_KEYS = {
    "hesaban1-final-mult6-sums": "hesaban1Mult6Sums",
    "hesaban1-final-half-life": "hesaban1HalfLife",
    "hesaban1-final-roots-sum": "hesaban1RootsSum",
    "hesaban1-final-quadratic-delta": "hesaban1QuadraticDelta",
    "hesaban1-final-radical": "hesaban1Radical",
    "hesaban1-final-abs-relation": "hesaban1AbsRelation",
    "hesaban1-final-point-line": "hesaban1PointLine",
    "hesaban1-final-abs-distance": "hesaban1AbsDistance",
    "hesaban1-final-abs-inequality": "hesaban1AbsInequality",
    "hesaban1-final-roots-equation": "hesaban1RootsEquation",
    "hesaban1-ch2-function": "hesaban1Ch2Function",
    "hesaban1-ch2-piecewise": "hesaban1Ch2Piecewise",
    "hesaban1-ch2-floor": "hesaban1Ch2Floor",
    "hesaban1-ch2-one-to-one": "hesaban1Ch2OneToOne",
    "hesaban1-ch2-inverse": "hesaban1Ch2Inverse",
    "hesaban1-ch2-inverse-graph": "hesaban1Ch2InverseGraph",
    "hesaban1-ch2-composition": "hesaban1Ch2Composition",
    "hesaban1-ch2-composition-domain": "hesaban1Ch2CompositionDomain",
    "hesaban1-ch2-even-odd": "hesaban1Ch2EvenOdd",
    "hesaban1-ch2-transformations": "hesaban1Ch2Transformations",
    "hesaban1-ch2-graph-reading": "hesaban1Ch2GraphReading",
    "chem11-ch1-periodic-trends": "chem11Ch1PeriodicTrends",
    "chem11-ch1-atomic-radius": "chem11Ch1AtomicRadius",
    "chem11-ch1-d-block-colors": "chem11Ch1DBlockColors",
    "chem11-ch1-minerals": "chem11Ch1Minerals",
    "chem11-ch1-reactivity": "chem11Ch1Reactivity",
    "chem11-ch1-stoichiometry": "chem11Ch1Stoichiometry",
    "chem11-ch1-purity-yield": "chem11Ch1PurityYield",
    "chem11-ch1-alkanes": "chem11Ch1Alkanes",
    "chem11-ch1-alkenes-alkynes": "chem11Ch1AlkenesAlkynes",
    "chem11-ch1-petroleum": "chem11Ch1Petroleum",
    "chem11-ch2-jame": "chem11Ch2Jame",
}

NOTES = {
    "hesaban1-final-mult6-sums": "سؤال ۳ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — مجموع اعداد دو رقمی مضرب ۶ با دنبالهٔ حسابی.",
    "hesaban1-final-half-life": "سؤال ۹ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — نیمه‌عمر و دنبالهٔ هندسی.",
    "hesaban1-final-roots-sum": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۱-الف) — مجموع ریشه‌ها با فرمول ویتا.",
    "hesaban1-final-quadratic-delta": "همان معادلهٔ سؤال ۱-الف (خرداد ۱۴۰۳) — حل با دلتا و ریشه‌های ۷/۴ و −۱.",
    "hesaban1-final-radical": "سؤال ۵ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — معادلهٔ گنگ و حذف جواب خارجی.",
    "hesaban1-final-abs-relation": "سؤال ۱-ب امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — قدرمطلق و تابع‌بودن.",
    "hesaban1-final-point-line": "سؤال ۶ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — فاصلهٔ نقطه از خط.",
    "hesaban1-final-abs-distance": "سؤال ۲-الف امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳) — قدرمطلق به‌معنای فاصله.",
    "hesaban1-final-abs-inequality": "تمرین هم‌خانوادهٔ سؤال ۲-الف (خرداد ۱۴۰۳) — نامعادلهٔ قدرمطلق.",
    "hesaban1-final-roots-equation": "تمرین وارونِ سؤال ۱-الف (خرداد ۱۴۰۳) — تشکیل معادله از ریشه‌ها.",
    "hesaban1-ch2-function": "فصل ۲ (تابع) — برابری دو تابع؛ سؤال جای خالی ۲-ب خرداد ۱۴۰۳.",
    "hesaban1-ch2-piecewise": "فصل ۲ (تابع) — تابع چندضابطه‌ای؛ سؤال ۶ خرداد ۱۴۰۳.",
    "hesaban1-ch2-floor": "فصل ۲ (تابع) — تابع جزء صحیح و نمودار پلکانی.",
    "hesaban1-ch2-one-to-one": "فصل ۲ (تابع) — تابع یک‌به‌یک؛ سؤال ۷-الف خرداد ۱۴۰۳.",
    "hesaban1-ch2-inverse": "فصل ۲ (تابع) — وارون تابع؛ سؤال ۷-ب خرداد ۱۴۰۳.",
    "hesaban1-ch2-inverse-graph": "فصل ۲ (تابع) — نمودار وارون و تقارن نسبت به y = x.",
    "hesaban1-ch2-composition": "فصل ۲ (تابع) — ترکیب توابع؛ سؤال ۸-ب خرداد ۱۴۰۳.",
    "hesaban1-ch2-composition-domain": "فصل ۲ (تابع) — دامنهٔ تابع مرکب؛ سؤال ۸-الف خرداد ۱۴۰۳.",
    "hesaban1-ch2-even-odd": "فصل ۲ (تابع) — توابع زوج و فرد.",
    "hesaban1-ch2-transformations": "فصل ۲ (تابع) — تبدیل نمودارها.",
    "hesaban1-ch2-graph-reading": "فصل ۲ (تابع) — نمودارخوانی و جمع‌بندی فصل.",
    "chem11-ch1-periodic-trends": "شیمی ۲ یازدهم، فصل ۱ (۱-۲) — گروه، تناوب و روند خصلت فلزی.",
    "chem11-ch1-atomic-radius": "شیمی ۲ یازدهم، فصل ۱ (۱-۳) — شعاع اتم و مقایسهٔ یون‌ها.",
    "chem11-ch1-d-block-colors": "شیمی ۲ یازدهم، فصل ۱ (۱-۴) — فلزهای واسطه و رنگ ترکیب‌ها.",
    "chem11-ch1-minerals": "شیمی ۲ یازدهم، فصل ۱ (۱-۵) — کانی، سنگ معدن و استخراج فلز.",
    "chem11-ch1-reactivity": "شیمی ۲ یازدهم، فصل ۱ (۱-۶) — سری فعالیت و واکنش جانشینی.",
    "chem11-ch1-stoichiometry": "شیمی ۲ یازدهم، فصل ۱ (۱-۶) — نسبت مولی و محاسبهٔ جرم فرآورده.",
    "chem11-ch1-purity-yield": "شیمی ۲ یازدهم، فصل ۱ (۱-۶) — درصد خلوص و بازده درصدی.",
    "chem11-ch1-alkanes": "شیمی ۲ یازدهم، فصل ۱ (۱-۷ و ۱-۸) — آلکان‌ها، نقطهٔ جوش و سوختن.",
    "chem11-ch1-alkenes-alkynes": "شیمی ۲ یازدهم، فصل ۱ (۱-۸) — آلکن، آلکین و آزمون آب برم.",
    "chem11-ch1-petroleum": "شیمی ۲ یازدهم، فصل ۱ (۱-۹) — تقطیر جزء به جزء و برش‌های نفت.",
    "chem11-ch2-jame": "شیمی ۲ یازدهم، فصل ۲ (۲-۱ تا ۲-۶) — درس جامع: ترموشیمی، آنتالپی، قانون هس، سرعت واکنش و ردپای غذا.",
}

ASSET_NAMES = [
    "{slug}.mp4",
    "{slug}.webm",
    "{slug}.fa.vtt",
    "{slug}-poster.webp",
]


def sync_artifacts() -> None:
    subprocess.run(
        ["git", "fetch", "-q", "origin", f"refs/heads/render-artifacts:refs/remotes/{ARTIFACTS_REF}"],
        cwd=ROOT, check=True,
    )


def git_show(path: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"{ARTIFACTS_REF}:{path}"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout


def human_size(total: int) -> str:
    return f"{total / (1024 * 1024):.1f}MB"


def publish(slug: str) -> None:
    folder = f"lesson-{slug}-final"
    MEDIA.mkdir(exist_ok=True)
    for pattern in ASSET_NAMES:
        name = pattern.format(slug=slug)
        source = name if not name.endswith("-poster.webp") else "poster.webp"
        data = git_show(f"{folder}/{source}")
        floor = 1024 if name.endswith((".mp4", ".webm", ".webp")) else 16
        if len(data) < floor and name.endswith(".fa.vtt"):
            # زیرنویس خالی: از متن گویندگی و timing.json ساخته می‌شود
            subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "vtt_from_timing.py"), slug], cwd=ROOT, check=True
            )
            continue
        if len(data) < floor:
            raise SystemExit(f"فایل آرتیفکت خیلی کوچک است: {folder}/{source}")
        (MEDIA / name).write_bytes(data)
        print(f"  نوشته شد media/{name} ({human_size(len(data))})")

    timing = json.loads(git_show(f"{folder}/timing.json").decode("utf-8"))
    total = float(timing.get("total") or 0)
    voice = git_show(f"{folder}/voice.txt").decode("utf-8").strip() or "audio8:voice1"
    engine, _, voice_name = voice.partition(":")
    engine_label = {
        "chatterbox": "Chatterbox فارسی",
        "audio8": "Audio8 فارسی",
        "piper": "Piper فارسی",
    }.get(engine, engine)

    mp4 = (MEDIA / f"{slug}.mp4").stat().st_size
    webm = (MEDIA / f"{slug}.webm").stat().st_size

    # ۱) سفیدکردن مسیرها در gitignore
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    lines = []
    for pattern in ASSET_NAMES:
        name = pattern.format(slug=slug)
        lines.append(f"!media/{name}")
    missing = [line for line in lines if line not in ignore.splitlines()]
    if missing:
        anchor = "!media/hesaban1-final-half-life.fa.vtt"
        if anchor not in ignore:
            tail = "\n".join(
                line for line in ignore.splitlines() if line.startswith("!media/hesaban1-final-")
            )
            anchor = tail.splitlines()[-1] if tail else ""
        ignore = ignore.rstrip("\n") + "\n" + "\n".join(missing) + "\n"
        (ROOT / ".gitignore").write_text(ignore, encoding="utf-8")
        print(f"  gitignore: {len(missing)} مسیر سفید شد")

    # ۲) کلید manifest
    manifest_path = MEDIA / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tool = "Pillow" if slug.startswith("chem11-ch2-") else "Manim"
    manifest[MANIFEST_KEYS[slug]] = {
        "available": True,
        "webm": f"./media/{slug}.webm",
        "mp4": f"./media/{slug}.mp4",
        "vtt": f"./media/{slug}.fa.vtt",
        "poster": f"./media/{slug}-poster.webp",
        "siteFile": f"./media/{slug}.mp4",
        "duration": f"{int(total // 60)}:{int(round(total % 60)):02d}",
        "size": f"{human_size(mp4)} (mp4) + {human_size(webm)} (webm)",
        "language": "fa",
        "voice": f"{engine}:{voice_name} ({engine_label} — ساخته‌شده با {tool} در GitHub Actions)",
        "note": NOTES.get(slug, "درسنامهٔ ویدیویی سایت آموزش ریاضی."),
    }
    manifest["updated"] = "2026-12-27"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"  manifest: {MANIFEST_KEYS[slug]} ({manifest[MANIFEST_KEYS[slug]]['duration']})")

    # ۳) hasVideo در فهرست درس‌ها
    lessons_js = (ROOT / "assets" / "lessons.js").read_text(encoding="utf-8")
    pattern = re.compile(
        r'(slug: "' + re.escape(slug) + r'",[\s\S]*?hasVideo: )(false|true)'
    )
    updated, count = pattern.subn(r"\1true", lessons_js, count=1)
    if count == 0:
        raise SystemExit(f"درس در lessons.js پیدا نشد: {slug}")
    (ROOT / "assets" / "lessons.js").write_text(updated, encoding="utf-8")
    print("  lessons.js: hasVideo = true")


def main(argv: list[str]) -> int:
    slugs = argv[1:]
    if not slugs:
        raise SystemExit(__doc__)
    sync_artifacts()
    for slug in slugs:
        print(f"== {slug}")
        publish(slug)
    chem = [slug for slug in slugs if slug.startswith("chem11-ch1-")]
    ch1 = [
        slug
        for slug in slugs
        if slug in MANIFEST_KEYS and not slug.startswith(("hesaban1-ch2-", "chem11-ch1-", "chem11-ch2-"))
    ]
    ch2 = [slug for slug in slugs if slug.startswith("hesaban1-ch2-")]
    if ch1:
        subprocess.run([sys.executable, str(GEN)] + ch1, cwd=ROOT, check=True)
    if ch2:
        subprocess.run([sys.executable, str(GEN_CH2)] + ch2, cwd=ROOT, check=True)
    if chem:
        subprocess.run([sys.executable, str(GEN_CHEM)] + chem, cwd=ROOT, check=True)
    subprocess.run(["node", "--check", "assets/lessons.js"], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
