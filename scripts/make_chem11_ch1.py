#!/usr/bin/env python3
"""ساخت درس‌های «شیمی ۲ — پایهٔ یازدهم، فصل ۱: قدر هدایای زمینی را بدانیم».

متن هر درس در ``content/chem11-ch1/<slug>.html`` نوشته می‌شود و با همان نشانه‌های
درس‌های حسابان تقسیم می‌شود (``<!--explain-->``، ``<!--guide-->``، ``<!--steps-->``،
``<!--tip-->``، ``<!--practice-->``). درسنامه‌ها این‌جا از سری حسابان بلندترند:
مفهوم، چند فرمول، مثال‌های حل‌شدهٔ گام‌به‌گام، نکتهٔ کتاب و دام‌های آزمون.

اجرا:  python3 scripts/make_chem11_ch1.py [slug ...]
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "chem11-ch1"
SHELL_TOOL = ROOT / "scripts" / "make_hesaban1_ch2.py"

_spec = importlib.util.spec_from_file_location("shell_tool", SHELL_TOOL)
shell = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shell)  # ابزارهای expand_math / split_parts / ch1 shell

BADGES = (
    '<span class="badge badge--accent">شیمی ۲</span>'
    '<span class="badge">فصل ۱ — قدر هدایای زمینی را بدانیم</span>'
    '<span class="badge">پایه یازدهم ریاضی و تجربی</span>'
)
CONTROLS = [("prev", "قبلی"), ("play", "پخش"), ("next", "بعدی"), ("speed", "سرعت ۱×"), ("reset", "از ابتدا")]

META: dict[str, dict] = {
    "chem11-ch1-periodic-trends": {
        "title_short": "الگوها و روندها در جدول تناوبی",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۲): ساختار جدول تناوبی، گروه و تناوب، فلز و نافلز، "
                       "روند واکنش‌پذیری و خصلت فلزی با مثال و تمرین.",
        "h1": "جدول تناوبی: چیدمانی که رفتار عنصرها را پیش‌بینی می‌کند",
        "lead": "از چیدمان گروه‌ها و تناوب‌ها تا نتیجه‌گیری دربارهٔ خصلت فلزی؛ همراه انیمیشن جدول و اسلایدر روندها.",
        "hook": "chem11trends", "script": "chem11-ch1-periodic-trends.js",
        "graph": {"type": "chem11-trends", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "g", "out": "gval", "label": "شمارهٔ گروه", "min": "1", "max": "18", "start": "1",
                   "step": "1", "startlabel": "۱", "endlabel": "۱۸"},
        "video": {"lead": "چرا عنصرهای یک گروه رفتار مشابه دارند؟ روندها در سه دقیقه."},
    },
    "chem11-ch1-atomic-radius": {
        "title_short": "شعاع اتم و رفتار عنصرها",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۳): شعاع اتمی، روند آن در تناوب و گروه، "
                       "ارتباط با بار مؤثر هسته و پیامدهای آن در خواص.",
        "h1": "شعاع اتم: کوچک‌شدن در تناوب و بزرگ‌شدن در گروه",
        "lead": "چرا اتم‌ها در هر تناوب از چپ به راست کوچک‌تر می‌شوند؟ نمودار شعاع و مقایسه‌های آزمونی.",
        "hook": "chem11radius", "script": "chem11-ch1-atomic-radius.js",
        "graph": {"type": "chem11-radius", "xmin": "-1", "xmax": "19", "ymin": "-1", "ymax": "11"},
        "slider": {"id": "p", "out": "pval", "label": "شمارهٔ تناوب", "min": "2", "max": "4", "start": "3",
                   "step": "1", "startlabel": "۲", "endlabel": "۴"},
        "video": {"lead": "روند شعاع اتمی با نمودار؛ چرا سدیم از کلر بزرگ‌تر است."},
    },
    "chem11-ch1-d-block-colors": {
        "title_short": "دنیایی رنگی با عنصرهای دستهٔ d",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۴): فلزهای واسطه، آرایش الکترونی d، رنگ ترکیب‌ها، "
                       "کاربرد و نقش آن‌ها در زندگی.",
        "h1": "عنصرهای دستهٔ d: فلزهایی که رنگ می‌سازند",
        "lead": "از یون‌های رنگی آهن و مس تا کاربردشان در رنگدانه و کاتالیزگر؛ با جدول رنگ‌ها.",
        "hook": "chem11dblock", "script": "chem11-ch1-d-block-colors.js",
        "graph": {"type": "chem11-dblock", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "i", "out": "ival", "label": "یون نمونه", "min": "0", "max": "5", "start": "0",
                   "step": "1", "startlabel": "۱", "endlabel": "۶"},
        "video": {"lead": "چرا محلول مس سولفات آبی است؟ رنگ یون‌های دستهٔ d."},
    },
    "chem11-ch1-minerals": {
        "title_short": "عنصرها در طبیعت: کانی‌ها و استخراج",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۵): شکل وجود عنصرها در طبیعت، کانی و سنگ معدن، "
                       "نمونه‌های مهم (هماتیت، بوکسیت، کلسیت، هالیت) و روش‌های استخراج.",
        "h1": "عنصرها در طبیعت چه شکلی دارند؟",
        "lead": "کانی، سنگ معدن و مسیر رسیدن از سنگ به فلز؛ با نمودار فراوانی و مثال‌های استخراج.",
        "hook": "chem11minerals", "script": "chem11-ch1-minerals.js",
        "graph": {"type": "chem11-minerals", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "o", "out": "oval", "label": "سنگ معدن", "min": "0", "max": "4", "start": "0",
                   "step": "1", "startlabel": "۱", "endlabel": "۵"},
        "video": {"lead": "از سنگ معدن تا فلز: کانی‌ها و روش‌های استخراج."},
    },
    "chem11-ch1-reactivity": {
        "title_short": "واکنش‌پذیری فلزها و سری فعالیت",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۶): سری فعالیت فلزها، واکنش جانشینی یکگانه، "
                       "آزمایش‌های تشخیصی و پیش‌بینی انجام واکنش.",
        "h1": "کدام فلز واکنش‌پذیرتر است؟ سری فعالیت",
        "lead": "با سری فعالیت می‌توان پیش‌بینی کرد واکنش جانشینی رخ می‌دهد یا نه؛ همراه مثال‌های آزمایشگاهی.",
        "hook": "chem11react", "script": "chem11-ch1-reactivity.js",
        "graph": {"type": "chem11-reactivity", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "m", "out": "mval", "label": "فلز انتخابی", "min": "0", "max": "7", "start": "0",
                   "step": "1", "startlabel": "۱", "endlabel": "۸"},
        "video": {"lead": "سری فعالیت فلزها و پیش‌بینی واکنش جانشینی."},
    },
    "chem11-ch1-stoichiometry": {
        "title_short": "استوکیومتری واکنش‌ها",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۶): نسبت مولی، تبدیل جرم و مول، محاسبهٔ مقدار "
                       "واکنش‌دهنده و فرآورده با مثال‌های گام‌به‌گام.",
        "h1": "استوکیومتری: حساب‌وکتاب واکنش‌ها",
        "lead": "از ضریب معادله تا جرم واقعی مواد؛ مسیر سه‌گامی جرم ← مول ← نسبت ← جرم.",
        "hook": "chem11stoich", "script": "chem11-ch1-stoichiometry.js",
        "graph": {"type": "chem11-stoich", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "n", "out": "nval", "label": "مول واکنش‌دهنده", "min": "1", "max": "10", "start": "2",
                   "step": "1", "startlabel": "۰٫۱", "endlabel": "۱"},
        "video": {"lead": "نسبت مولی و محاسبهٔ جرم فرآورده در سه گام."},
    },
    "chem11-ch1-purity-yield": {
        "title_short": "درصد خلوص و بازده درصدی",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱: درصد خلوص، بازده نظری و عملی، محاسبهٔ بازده درصدی و "
                       "تشخیص اتلاف در فرایند صنعتی.",
        "h1": "درصد خلوص و بازده: واقعیت آزمایشگاه",
        "lead": "در صنعت هیچ واکنشی بازده صد درصد ندارد؛ این درس تفاوت بازده نظری و عملی و درصد خلوص را روشن می‌کند.",
        "hook": "chem11purity", "script": "chem11-ch1-purity-yield.js",
        "graph": {"type": "chem11-purity", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "y", "out": "yval", "label": "بازده عملی", "min": "0", "max": "100", "start": "80",
                   "step": "1", "startlabel": "۰", "endlabel": "۱۰۰"},
        "video": {"lead": "بازده نظری، بازده عملی و درصد خلوص با یک مثال صنعتی."},
    },
    "chem11-ch1-alkanes": {
        "title_short": "نفت و آلکان‌ها",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۷ و ۱-۸): نفت خام، هیدروکربن‌ها، ساختار و "
                       "نام‌گذاری آلکان‌ها، خواص فیزیکی و سوختن آن‌ها.",
        "h1": "آلکان‌ها: ساده‌ترین خانوادهٔ هیدروکربن‌ها",
        "lead": "فرمول عمومی، نام‌گذاری، روند نقطهٔ جوش و واکنش سوختن؛ با زنجیرهٔ کربنی که با اسلایدر رشد می‌کند.",
        "hook": "chem11alkanes", "script": "chem11-ch1-alkanes.js",
        "graph": {"type": "chem11-alkanes", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "c", "out": "cval", "label": "تعداد کربن", "min": "1", "max": "8", "start": "4",
                   "step": "1", "startlabel": "۱", "endlabel": "۸"},
        "video": {"lead": "آلکان‌ها از متان تا اکتان: فرمول، نام و سوختن."},
    },
    "chem11-ch1-alkenes-alkynes": {
        "title_short": "آلکن‌ها، آلکین‌ها و هیدروکربن‌های حلقوی",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۸): پیوند دوگانه و سه‌گانه، فرمول عمومی، "
                       "واکنش‌های افزایشی، آزمون آب برم و بنزن.",
        "h1": "پیوند چندگانه: آلکن، آلکین و حلقه‌ها",
        "lead": "تفاوت سیرشده و سیرنشده، آزمون تشخیصی آب برم و نگاهی به بنزن و هیدروکربن‌های حلقوی.",
        "hook": "chem11alkenes", "script": "chem11-ch1-alkenes-alkynes.js",
        "graph": {"type": "chem11-alkenes", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "c", "out": "cval", "label": "تعداد کربن", "min": "1", "max": "6", "start": "2",
                   "step": "1", "startlabel": "۱", "endlabel": "۶"},
        "video": {"lead": "پیوند دوگانه و سه‌گانه، آزمون آب برم و تفاوت با آلکان‌ها."},
    },
    "chem11-ch1-petroleum": {
        "title_short": "نفت، سوخت‌ها و جمع‌بندی فصل",
        "description": "درسنامهٔ بلند شیمی ۲ فصل ۱ (بخش ۱-۹): تقطیر جزء به جزء نفت خام، برش‌های مهم، "
                       "سوخت فسیلی و اثر آن بر محیط‌زیست، جمع‌بندی کل فصل.",
        "h1": "از نفت خام تا بنزین: تقطیر و برش‌ها",
        "lead": "چرا اجزای نفت در ارتفاع‌های مختلف برج تقطیر جدا می‌شوند؟ جمع‌بندی کل فصل ۱ در یک درس.",
        "hook": "chem11petro", "script": "chem11-ch1-petroleum.js",
        "graph": {"type": "chem11-petroleum", "xmin": "-6", "xmax": "6", "ymin": "-3.4", "ymax": "3.4"},
        "slider": {"id": "f", "out": "fval", "label": "برش نفتی", "min": "0", "max": "5", "start": "0",
                   "step": "1", "startlabel": "۱", "endlabel": "۶"},
        "video": {"lead": "برج تقطیر نفت: از گاز مایع تا قیر، و جمع‌بندی فصل."},
    },
}

MEDIA_KEYS = {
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
}

CATALOG_TAGS = {
    "chem11-ch1-periodic-trends": ["جدول تناوبی", "گروه و تناوب", "خصلت فلزی", "شیمی ۲"],
    "chem11-ch1-atomic-radius": ["شعاع اتمی", "روندها", "بار مؤثر هسته", "شیمی ۲"],
    "chem11-ch1-d-block-colors": ["فلزهای واسطه", "دسته d", "رنگ ترکیب‌ها", "شیمی ۲"],
    "chem11-ch1-minerals": ["کانی", "سنگ معدن", "استخراج فلز", "شیمی ۲"],
    "chem11-ch1-reactivity": ["سری فعالیت", "واکنش جانشینی", "واکنش‌پذیری", "شیمی ۲"],
    "chem11-ch1-stoichiometry": ["استوکیومتری", "نسبت مولی", "جرم مولی", "شیمی ۲"],
    "chem11-ch1-purity-yield": ["درصد خلوص", "بازده درصدی", "بازده نظری", "شیمی ۲"],
    "chem11-ch1-alkanes": ["آلکان", "هیدروکربن", "نفت خام", "شیمی ۲"],
    "chem11-ch1-alkenes-alkynes": ["آلکن", "آلکین", "آب برم", "بنزن", "شیمی ۲"],
    "chem11-ch1-petroleum": ["تقطیر جزء به جزء", "بنزین", "سوخت فسیلی", "شیمی ۲"],
}

CATALOG = ROOT / "assets" / "lessons.js"


def catalog_entry(slug: str) -> str:
    meta = META[slug]
    entry = {
        "slug": slug,
        "file": f"lessons/{slug}.html",
        "title": meta["h1"],
        "summary": meta["description"],
        "topic": "شیمی ۲ — فصل ۱: قدر هدایای زمینی را بدانیم",
        "grade": "پایه یازدهم ریاضی و تجربی",
        "lessonType": "graphing",
        "lessonTypeLabel": "درسنامه + انیمیشن",
        "hasGraph": True,
        "hasVideo": False,
        "sections": ["explain", "guide", "graph", "steps", "tip", "practice"],
        "tags": ["درسنامهٔ کامل", "شیمی یازدهم"] + CATALOG_TAGS[slug],
        "updatedAt": "۱۴۰۵/۱۰/۰۷",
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
    head = text[: text.index(anchor)].rstrip()
    if head.endswith("}"):
        text = head + ",\n" + block + "\n" + text[text.index(anchor):]
    else:
        text = text.replace(anchor, block + "\n" + anchor, 1)
    CATALOG.write_text(text, encoding="utf-8")
    print(f"فهرست درس‌ها به‌روز شد: {len(missing)} درس")


def build(slug: str) -> Path:
    meta = META[slug]
    raw = (CONTENT / f"{slug}.html").read_text(encoding="utf-8")
    parts = shell.split_parts(raw)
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
        "slider": {**meta["slider"], "start_fa": shell.to_fa(meta["slider"]["start"])},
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
    html = shell.ch1.build_page(slug, spec)
    # قالب مشترک از سری حسابان آمده است؛ عنوان و مسیر صفحه برای شیمی بازنویسی می‌شود.
    html = html.replace(
        "— سؤال امتحان نهایی حسابان ۱ | آموزش ریاضی", "— درسنامهٔ شیمی ۲ | آموزش ریاضی"
    )
    html = html.replace("<span>حسابان ۱</span>", "<span>شیمی ۲ — فصل ۱</span>")
    target = ROOT / "lessons" / f"{slug}.html"
    target.write_text(html, encoding="utf-8")
    return target


def main(argv: list[str]) -> int:
    wanted = argv[1:] or list(META)
    for slug in wanted:
        print("ساخته شد:", build(slug).relative_to(ROOT))
    sync_catalog(wanted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
