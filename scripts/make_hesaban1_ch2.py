#!/usr/bin/env python3
"""ساخت صفحه‌های «حسابان ۱ — فصل ۲: تابع» از روی متن درسنامه‌های خام.

متن هر درس در `content/hesaban1-ch2/<slug>.html` نوشته می‌شود (بدون نیاز به
فرار دادن بک‌اسلش‌های LaTeX) و با نشانه‌های زیر به بخش‌های صفحه تقسیم می‌شود:

    <!--explain-->   توضیح کوتاه بالای صفحه
    <!--guide-->     درسنامهٔ کامل (تعریف، فرمول، مثال حل‌شده، نکته، دام‌ها)
    <!--steps-->     حل گام‌به‌گام
    <!--tip-->       اشتباه رایج
    <!--practice-->  تمرین با پاسخ

میان‌بر ریاضی: `{{tex}}` ریاضی درون‌خطی و `{{{tex}}}` ریاضی بلوکی می‌سازد تا
هیچ تگ تکراری‌ای دستی نوشته نشود.

اجرا:  python3 scripts/make_hesaban1_ch2.py [slug ...]
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "hesaban1-ch2"
CH1 = ROOT / "scripts" / "make_hesaban1_lesson.py"

_spec = importlib.util.spec_from_file_location("make_hesaban1_lesson", CH1)
ch1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ch1)

BADGES = (
    '<span class="badge badge--accent">حسابان ۱</span>'
    '<span class="badge">فصل ۲ — تابع</span>'
    '<span class="badge">پایه یازدهم ریاضی</span>'
)
CONTROLS = [("prev", "قبلی"), ("play", "پخش"), ("next", "بعدی"), ("speed", "سرعت ۱×"), ("reset", "از ابتدا")]

META: dict[str, dict] = {
    "hesaban1-ch2-function": {
        "title_short": "تابع چیست؟ دامنه، برد و برابری دو تابع",
        "description": "درسنامهٔ کامل تابع در حسابان ۱ فصل ۲: تعریف تابع، دامنه و برد، آزمون خط عمودی، "
                       "برابری دو تابع و حل سؤال ۲-ب امتحان نهایی خرداد ۱۴۰۳.",
        "h1": "تابع چیست و دو تابع چه وقت برابرند؟",
        "lead": "از تعریف زوج مرتب تا سه شرط برابری دو تابع؛ همراه با مثال نقضی که سؤال ۲-ب نهایی خرداد ۱۴۰۳ را حل می‌کند.",
        "hook": "ch2func", "script": "hesaban1-ch2-function.js",
        "graph": {"type": "ch2-function", "xmin": "0", "xmax": "1.2", "ymin": "0", "ymax": "1.2"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "0", "max": "100", "start": "50",
                   "step": "1", "startlabel": "۰", "endlabel": "۱"},
        "video": {"lead": "از تعریف تابع تا رد کردن برابری با یک مثال نقض: کل سؤال ۲-ب نهایی در هفتاد ثانیه."},
    },
    "hesaban1-ch2-piecewise": {
        "title_short": "توابع چندضابطه‌ای",
        "description": "درسنامهٔ کامل توابع چندضابطه‌ای در حسابان ۱ فصل ۲: رسم نمودار، دامنه و برد، "
                       "نقطهٔ توپر و توخالی و حل سؤال ۶ امتحان نهایی خرداد ۱۴۰۳.",
        "h1": "تابع چندضابطه‌ای: نمودار، دامنه و برد",
        "lead": "تابعی که با دو ضابطهٔ متفاوت تعریف شده است؛ هر تکه را روی دامنهٔ خودش رسم می‌کنیم و دامنه و برد را از اجتماع می‌خوانیم.",
        "hook": "ch2piece", "script": "hesaban1-ch2-piecewise.js",
        "graph": {"type": "ch2-piecewise", "xmin": "-2.4", "xmax": "2.4", "ymin": "-0.6", "ymax": "2.4"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "-2", "max": "2", "start": "-1",
                   "step": "0.1", "startlabel": "−۲", "endlabel": "۲"},
        "video": {"lead": "رسم دو تکه، خواندن دامنه و برد و مدیریت نقطهٔ مرزی — کل سؤال ۶ نهایی."},
    },
    "hesaban1-ch2-floor": {
        "title_short": "تابع جزء صحیح و نمودار پلکانی",
        "description": "درسنامهٔ کامل تابع جزء صحیح: تعریف، نمودار پلکانی، رفتار با اعداد منفی، دامنه و برد و تمرین‌های آزمونی.",
        "h1": "تابع جزء صحیح: پله‌های نمودار و دام‌های علامت منفی",
        "lead": "جزء صحیح ساده‌ترین تابع پلکانی است؛ اما علامت منفی و مرز پله‌ها بیشترین خطا را می‌سازد.",
        "hook": "ch2floor", "script": "hesaban1-ch2-floor.js",
        "graph": {"type": "ch2-floor", "xmin": "-3.2", "xmax": "3.2", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "-30", "max": "30", "start": "-12",
                   "step": "1", "startlabel": "−۳", "endlabel": "۳"},
        "video": {"lead": "چرا [−۱٫۲] می‌شود −۲؟ پله‌ها، مرزها و برد جزء صحیح در یک ویدیوی کوتاه."},
    },
    "hesaban1-ch2-one-to-one": {
        "title_short": "تابع یک‌به‌یک",
        "description": "درسنامهٔ کامل تابع یک‌به‌یک: تعریف جبری، آزمون خط افقی، اثر دامنه و حل سؤال ۷-الف "
                       "امتحان نهایی خرداد ۱۴۰۳.",
        "h1": "تابع یک‌به‌یک: تعریف، آزمون خط افقی و اثر دامنه",
        "lead": "یک‌به‌یک بودن شرط وجود وارون است؛ با یک مثال نهایی می‌بینیم دامنه چطور حکم را عوض می‌کند.",
        "hook": "ch2oneone", "script": "hesaban1-ch2-one-to-one.js",
        "graph": {"type": "ch2-one-to-one", "xmin": "-1", "xmax": "7.5", "ymin": "-1", "ymax": "12"},
        "slider": {"id": "y", "out": "yval", "label": "ارتفاع خط افقی", "min": "0", "max": "25", "start": "4",
                   "step": "1", "startlabel": "۰", "endlabel": "۱۲٫۵"},
        "video": {"lead": "آزمون خط افقی در عمل: چرا x² روی دامنهٔ مشخص یک‌به‌یک نیست و کجا می‌شود."},
    },
    "hesaban1-ch2-inverse": {
        "title_short": "وارون تابع و محاسبهٔ آن",
        "description": "درسنامهٔ کامل وارون تابع: شرط وجود، روش سه‌گامی، دامنه و برد وارون و حل سؤال ۷-ب "
                       "امتحان نهایی خرداد ۱۴۰۳.",
        "h1": "وارون تابع: از شرط وجود تا ضابطهٔ نهایی",
        "lead": "وارون‌گیری یک روش سه‌گامی است؛ اما بدون نوشتن دامنه، پاسخ ناقص است.",
        "hook": "ch2inv", "script": "hesaban1-ch2-inverse.js",
        "graph": {"type": "ch2-inverse", "xmin": "-1", "xmax": "6", "ymin": "-1", "ymax": "6"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "1", "max": "30", "start": "6",
                   "step": "1", "startlabel": "۰٫۱", "endlabel": "۳"},
        "video": {"lead": "ساده‌سازی قدر مطلق، جابه‌جایی x و y و بررسی با ترکیب — کل سؤال ۷-ب."},
    },
    "hesaban1-ch2-inverse-graph": {
        "title_short": "نمودار وارون و تقارن نسبت به y = x",
        "description": "درسنامهٔ کامل نمودار وارون: جابه‌جایی نقاط، تقارن نسبت به نیم‌ساز، رابطهٔ شیب‌ها و دامنه و برد وارون.",
        "h1": "نمودار وارون: آینه‌ای نسبت به خط y = x",
        "lead": "وارون، همان تابع با نقش‌های جابه‌جاشده است؛ پس نمودارش قرینهٔ نمودار اصلی نسبت به نیم‌ساز است.",
        "hook": "ch2invg", "script": "hesaban1-ch2-inverse-graph.js",
        "graph": {"type": "ch2-inverse-graph", "xmin": "-3", "xmax": "5", "ymin": "-3", "ymax": "5"},
        "slider": {"id": "a", "out": "aval", "label": "مقدار x", "min": "-2", "max": "2", "start": "0",
                   "step": "0.25", "startlabel": "−۲", "endlabel": "۲"},
        "video": {"lead": "آینهٔ y=x: چرا نمودار وارون این‌قدر ساده رسم می‌شود و شیب‌ها چه رابطه‌ای دارند."},
    },
    "hesaban1-ch2-composition": {
        "title_short": "ترکیب توابع",
        "description": "درسنامهٔ کامل ترکیب توابع: معنی fog، ترتیب عمل، دامنهٔ ترکیب و حل سؤال ۸-ب امتحان نهایی "
                       "خرداد ۱۴۰۳ با زوج‌های مرتب.",
        "h1": "ترکیب توابع: fog یعنی اول g، بعد f",
        "lead": "در ترکیب، ترتیب همه‌چیز است؛ و هر مسیری که به دامنهٔ تابع بیرونی نرسد، حذف می‌شود.",
        "hook": "ch2comp", "script": "hesaban1-ch2-composition.js",
        "graph": {"type": "ch2-composition", "xmin": "-1", "xmax": "9", "ymin": "-3", "ymax": "8"},
        "slider": {"id": "i", "out": "ival", "label": "مسیر", "min": "0", "max": "2", "start": "0",
                   "step": "1", "startlabel": "۱", "endlabel": "۳"},
        "video": {"lead": "کدام مسیرها حذف می‌شوند؟ ترکیب دو مجموعه زوج مرتب، گام‌به‌گام."},
    },
    "hesaban1-ch2-composition-domain": {
        "title_short": "دامنهٔ تابع مرکب",
        "description": "درسنامهٔ کامل دامنهٔ ترکیب: دو شرط دامنه، نامعادلهٔ حاصل، اشتراک و حل سؤال ۸-الف "
                       "امتحان نهایی خرداد ۱۴۰۳.",
        "h1": "دامنهٔ تابع مرکب: دو شرط، یک بازه",
        "lead": "دامنهٔ fog، دامنهٔ g نیست؛ باید خروجی g هم در دامنهٔ f بیفتد.",
        "hook": "ch2compd", "script": "hesaban1-ch2-composition-domain.js",
        "graph": {"type": "ch2-composition-domain", "xmin": "-4", "xmax": "4", "ymin": "-4", "ymax": "6"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "-40", "max": "40", "start": "0",
                   "step": "1", "startlabel": "−۴", "endlabel": "۴"},
        "video": {"lead": "دو شرط دامنهٔ مرکب و حل نامعادلهٔ رادیکالی — کل سؤال ۸-الف."},
    },
    "hesaban1-ch2-even-odd": {
        "title_short": "توابع زوج و فرد",
        "description": "درسنامهٔ کامل توابع زوج و فرد: تعریف، تقارن نمودار، خواص جمع و ضرب و مثال‌های آزمونی.",
        "h1": "توابع زوج و فرد: تقارن به زبان جبر",
        "lead": "یک جای‌گذاری ساده (x ← −x) کل حکم را روشن می‌کند؛ به شرطی که دامنه متقارن باشد.",
        "hook": "ch2even", "script": "hesaban1-ch2-even-odd.js",
        "graph": {"type": "ch2-even-odd", "xmin": "-3", "xmax": "3", "ymin": "-6", "ymax": "8"},
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "10", "max": "20", "start": "15",
                   "step": "1", "startlabel": "۱", "endlabel": "۲"},
        "video": {"lead": "جای‌گذاری x ← −x و خواندن تقارن از نمودار: زوج و فرد در سه دقیقه."},
    },
    "hesaban1-ch2-transformations": {
        "title_short": "تبدیل نمودارها",
        "description": "درسنامهٔ کامل تبدیل نمودار: انتقال افقی و عمودی، کشش، بازتاب و رسم سریع نمودارهای مرکب.",
        "h1": "تبدیل نمودارها: انتقال، کشش و بازتاب",
        "lead": "با چهار قاعدهٔ ساده می‌توان هر نمودار آشنا را جابه‌جا، کشیده یا بازتاب کرد — بدون جدول نقطه.",
        "hook": "ch2trans", "script": "hesaban1-ch2-transformations.js",
        "graph": {"type": "ch2-transformations", "xmin": "-3", "xmax": "4", "ymin": "-8", "ymax": "8"},
        "slider": {"id": "k", "out": "kval", "label": "جابه‌جایی عمودی", "min": "-3", "max": "3", "start": "3",
                   "step": "1", "startlabel": "−۳", "endlabel": "۳"},
        "video": {"lead": "چهار تبدیل، یک نمودار: ساخت y=−۲(x−۱)²+۳ از سهمی ساده."},
    },
    "hesaban1-ch2-graph-reading": {
        "title_short": "نمودارخوانی: دامنه، برد، یک‌به‌یک و وارون",
        "description": "درسنامهٔ کامل نمودارخوانی: خواندن دامنه و برد از نمودار، آزمون خط افقی، تشخیص وارون و "
                       "دام‌های نقطهٔ توخالی.",
        "h1": "نمودارخوانی: سه پرسش همیشگی آزمون",
        "lead": "دامنه، برد و یک‌به‌یک بودن — هر سه از یک تصویر خوانده می‌شوند، اگر روش خواندن را بلد باشی.",
        "hook": "ch2read", "script": "hesaban1-ch2-graph-reading.js",
        "graph": {"type": "ch2-graph-reading", "xmin": "-4", "xmax": "5", "ymin": "-2", "ymax": "6"},
        "slider": {"id": "y", "out": "yval", "label": "ارتفاع خط افقی", "min": "-10", "max": "50", "start": "30",
                   "step": "1", "startlabel": "−۱", "endlabel": "۵"},
        "video": {"lead": "سه پرسش همیشگی نمودارخوانی و روش سریع پاسخ‌دادن به آن‌ها."},
    },
}

MEDIA_KEYS = {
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
}


PART_MARKERS = ("explain", "guide", "steps", "tip", "practice")
DIGITS = str.maketrans("0123456789.-", "۰۱۲۳۴۵۶۷۸۹٫−")


def to_fa(value: str) -> str:
    """رقم‌های لاتین را به فارسی برمی‌گرداند."""
    return str(value).translate(DIGITS)


def expand_math(text: str) -> str:
    """نشانه‌ها را به تگ‌های ریاضی تبدیل می‌کند.

    `{{{tex}}}` ریاضی بلوکی و `{{tex}}` ریاضی درون‌خطی است. اسکنر، آکولادهای
    LaTeX را می‌شمارد تا نشانه با `}`های خودِ فرمول (مثل [[D_{f^{-1}}]]) قاطی نشود.
    """
    out: list[str] = []
    i = 0
    while i < len(text):
        kind = None
        if text.startswith("{{{", i):
            kind = "block"
        elif text.startswith("{{", i):
            kind = "inline"
        if kind is None:
            out.append(text[i])
            i += 1
            continue
        olen = 3 if kind == "block" else 2
        closer = "}}}" if kind == "block" else "}}"
        j = i + olen
        depth = 0
        buf: list[str] = []
        while j < len(text):
            ch = text[j]
            if ch == "{":
                depth += 1
                buf.append(ch)
                j += 1
                continue
            if ch == "}":
                if depth > 0:
                    depth -= 1
                    buf.append(ch)
                    j += 1
                    continue
                if text.startswith(closer, j):
                    break
                buf.append(ch)
                j += 1
                continue
            buf.append(ch)
            j += 1
        tex = "".join(buf).strip()
        if kind == "block":
            out.append(f'<span class="math-block" dir="ltr" data-math="{tex}">{tex}</span>')
        else:
            out.append(f'<bdi dir="ltr" class="math-inline" data-math="{tex}">{tex}</bdi>')
        i = j + len(closer)
    return "".join(out)


def split_parts(raw: str) -> dict[str, str]:
    parts: dict[str, str] = {}
    current = None
    buffer: list[str] = []
    for line in raw.splitlines(keepends=True):
        stripped = line.strip()
        matched = next((name for name in PART_MARKERS if stripped == f"<!--{name}-->"), None)
        if matched:
            if current:
                parts[current] = "".join(buffer).strip()
            current, buffer = matched, []
            continue
        if current:
            buffer.append(line)
    if current:
        parts[current] = "".join(buffer).strip()
    missing = [name for name in PART_MARKERS if name not in parts]
    if missing:
        raise SystemExit(f"بخش‌های غایب در متن درس: {missing}")
    return {name: expand_math(value) for name, value in parts.items()}


def build(slug: str) -> Path:
    meta = META[slug]
    raw = (CONTENT / f"{slug}.html").read_text(encoding="utf-8")
    parts = split_parts(raw)
    spec = {
        "title_short": meta["title_short"],
        "description": meta["description"],
        "lesson_type": "graphing",
        "h1": meta["h1"],
        "lead": meta["lead"],
        "badges": BADGES,
        "hook": meta["hook"],
        "script": meta["script"],
        "graph": meta["graph"],
        "controls": CONTROLS,
        "slider": {**meta["slider"], "start_fa": to_fa(meta["slider"]["start"])},
        "explain": parts["explain"],
        "extra_sections": [{"id": "guide", "title": "درسنامهٔ کامل", "html": parts["guide"]}],
        "steps": parts["steps"],
        "tip": parts["tip"],
        "practice": parts["practice"],
        "video": {
            **meta["video"],
            "media_key": MEDIA_KEYS[slug],
            "aria": f"ویدیوی درس {meta['title_short']}",
        },
    }
    html = ch1.build_page(slug, spec)
    target = ROOT / "lessons" / f"{slug}.html"
    target.write_text(html, encoding="utf-8")
    return target


CATALOG = ROOT / "assets" / "lessons.js"
CATALOG_TAGS = {
    "hesaban1-ch2-function": ["تابع", "دامنه و برد", "برابری توابع", "حسابان ۱", "خرداد ۱۴۰۳"],
    "hesaban1-ch2-piecewise": ["چندضابطه‌ای", "دامنه", "برد", "حسابان ۱", "خرداد ۱۴۰۳"],
    "hesaban1-ch2-floor": ["جزء صحیح", "نمودار پلکانی", "دامنه و برد", "حسابان ۱"],
    "hesaban1-ch2-one-to-one": ["یک‌به‌یک", "آزمون خط افقی", "حسابان ۱", "خرداد ۱۴۰۳"],
    "hesaban1-ch2-inverse": ["وارون تابع", "دامنهٔ وارون", "حسابان ۱", "خرداد ۱۴۰۳"],
    "hesaban1-ch2-inverse-graph": ["نمودار وارون", "تقارن", "شیب", "حسابان ۱"],
    "hesaban1-ch2-composition": ["ترکیب توابع", "fog", "دامنه", "حسابان ۱", "خرداد ۱۴۰۳"],
    "hesaban1-ch2-composition-domain": ["دامنهٔ مرکب", "نامعادله", "رادیکال", "حسابان ۱"],
    "hesaban1-ch2-even-odd": ["زوج و فرد", "تقارن", "حسابان ۱"],
    "hesaban1-ch2-transformations": ["تبدیل نمودار", "انتقال", "کشش", "بازتاب", "حسابان ۱"],
    "hesaban1-ch2-graph-reading": ["نمودارخوانی", "دامنه و برد", "یک‌به‌یک", "حسابان ۱"],
}


def catalog_entry(slug: str) -> str:
    meta = META[slug]
    entry = {
        "slug": slug,
        "file": f"lessons/{slug}.html",
        "title": meta["h1"],
        "summary": meta["description"],
        "topic": "حسابان ۱ — فصل ۲: تابع",
        "grade": "پایه یازدهم ریاضی و فیزیک",
        "lessonType": "graphing",
        "lessonTypeLabel": "نموداری و جبری",
        "hasGraph": True,
        "hasVideo": False,
        "sections": ["explain", "guide", "graph", "steps", "tip", "practice"],
        "tags": ["درسنامهٔ کامل", "فصل ۲ تابع"] + CATALOG_TAGS[slug],
        "updatedAt": "۱۴۰۵/۱۰/۰۶",
    }
    lines = ["    {"]
    for key, value in entry.items():
        if isinstance(value, list):
            rendered = ", ".join(json.dumps(item, ensure_ascii=False) for item in value)
            lines.append(f"      {key}: [{rendered}],")
        elif isinstance(value, bool):
            lines.append(f"      {key}: {'true' if value else 'false'},")
        else:
            lines.append(f"      {key}: {json.dumps(value, ensure_ascii=False)},")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("    },")
    return "\n".join(lines)


def sync_catalog(slugs: list[str]) -> None:
    text = CATALOG.read_text(encoding="utf-8")
    missing = [slug for slug in slugs if f'slug: "{slug}"' not in text]
    if not missing:
        return
    block = "\n".join(catalog_entry(slug) for slug in missing)
    anchor = "  ];"
    if anchor not in text:
        raise SystemExit("پایان آرایهٔ MATH_LESSONS پیدا نشد")
    head = text[: text.index(anchor)].rstrip()
    if head.endswith("}"):
        text = head + ",\n" + block + "\n" + text[text.index(anchor):]
    else:
        text = text.replace(anchor, block + "\n" + anchor, 1)
    CATALOG.write_text(text, encoding="utf-8")
    print(f"فهرست درس‌ها به‌روز شد: {len(missing)} درس")


def main(argv: list[str]) -> int:
    wanted = argv[1:] or list(META)
    for slug in wanted:
        print("ساخته شد:", build(slug).relative_to(ROOT))
    sync_catalog(wanted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
