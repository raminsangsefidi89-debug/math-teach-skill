#!/usr/bin/env python3
"""ساخت صفحهٔ درس‌های «۱۰ سؤال نهایی حسابان ۱» از روی پوستهٔ درس ۱.

هر درس در دیکشنری LESSONS توصیف شده است: عنوان، توضیح، اسلاگ، نوع نمودار،
بخش‌های آموزشی و ویدیو. اسکریپت پوستهٔ مشترک (هدر/پاورقی/پنجرهٔ حالت راحتی)
را از صفحهٔ درس ۱ برمی‌دارد و فقط محتوای درس را جای آن می‌گذارد تا هیچ CSS
اختصاصی یا تگ style در صفحه‌ها نیاید.

اجرا:  python3 scripts/make_hesaban1_lesson.py [slug ...]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSONS_DIR = ROOT / "lessons"
SHELL_SOURCE = LESSONS_DIR / "hesaban1-final-mult6-sums.html"

VIDEO_TEMPLATE = """    <!-- ویدیوی آموزشی: یک فایل، با گویندگی و زیرنویس فارسی -->
    <section class="lesson-video" aria-labelledby="lesson-video-title">
      <div class="lesson-video__head">
        <span class="lesson-video__eyebrow">
          <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="2.5" y="5.5" width="19" height="13" rx="3"></rect>
            <path d="M10 9.5l5 2.5-5 2.5z" fill="currentColor" stroke="none"></path>
          </svg>
          ویدیوی آموزشی فارسی
        </span>
        <h2 id="lesson-video-title" class="lesson-video__title">کل سؤال در یک ویدیو</h2>
        <p class="lesson-video__lead">
          {lead}
        </p>
      </div>

      <div class="lesson-video__frame" data-video-player>
        <video
          class="lesson-video__media"
          data-manifest="../media/manifest.json"
          data-media-key="{media_key}"
          data-note-unavailable="ویدیوی این درس هنوز منتشر نشده است؛ به‌زودی همین‌جا پخش می‌شود."
          poster="../media/{slug}-poster.webp"
          controlslist="nodownload"
          playsinline
          preload="none"
          aria-label="{aria}"
        >
          <source data-src="../media/{slug}.webm" type="video/webm">
          <source data-src="../media/{slug}.mp4" type="video/mp4">
          <track kind="subtitles" data-src="../media/{slug}.fa.vtt" srclang="fa" label="فارسی">
        </video>
      </div>

    </section>

"""


def section_body(spec: dict) -> str:
    hook = spec["hook"]
    graph = spec["graph"]
    controls = spec["controls"]
    slider = ""
    if spec.get("slider"):
        s = spec["slider"]
        slider = (
            '<div class="slider-field"><div class="slider-field__head">'
            f'<label for="{hook}-{s["id"]}">{s["label"]}</label>'
            f'<span class="slider-field__val" id="{hook}-{s["out"]}">{s["start_fa"]}</span></div>'
            f'<input id="{hook}-{s["id"]}" type="range" min="{s["min"]}" max="{s["max"]}" value="{s["start"]}"></div>'
        )
    buttons = " ".join(
        f'<button type="button" class="btn btn--sm{" btn--subtle" if label in ("از ابتدا",) else ""}" data-{hook}="{act}">{label}</button>'
        for act, label in controls
    )
    return "".join(
        [
            '<div class="lesson-body">\n',
            '<section id="explain" class="lesson-section" data-module="explain" data-title="ایده">',
            '<div class="lesson-section__head"><h2 class="lesson-section__title">ایده</h2></div>',
            f'<div class="lesson-section__content">{spec["explain"]}</div></section>\n',
            *[
                f'<section id="{extra["id"]}" class="lesson-section" data-module="guide" data-title="{extra["title"]}">'
                f'<div class="lesson-section__head"><h2 class="lesson-section__title">{extra["title"]}</h2></div>'
                f'<div class="lesson-section__content">{extra["html"]}</div></section>\n'
                for extra in spec.get("extra_sections", [])
            ],
            '<section id="graph" class="lesson-section" data-module="graph" data-title="انیمیشن">',
            '<div class="lesson-section__head"><h2 class="lesson-section__title">انیمیشن</h2></div>',
            '<div class="lesson-section__content"><figure class="graph-figure"><div class="graph-stage-wrap">',
            f'<div id="lesson-graph-board" class="graph-stage" data-graph data-graph-type="{graph["type"]}" '
            f'data-xmin="{graph["xmin"]}" data-xmax="{graph["xmax"]}" data-ymin="{graph["ymin"]}" data-ymax="{graph["ymax"]}"></div>',
            '<div class="graph-loading">در حال آماده‌سازی نمودار...</div></div>',
            f'<div class="graph-controls"><div class="graph-controls__actions">{buttons}</div>{slider}</div>',
            f'<p class="graph-caption">مرحلهٔ <span id="{hook}-stepnum">۱ / ۶</span></p>',
            f'<figcaption class="graph-caption" id="{hook}-caption" aria-live="polite"></figcaption></figure></div></section>\n',
            '<section id="steps" class="lesson-section" data-module="steps" data-title="حل">',
            '<div class="lesson-section__head"><h2 class="lesson-section__title">حل</h2></div>',
            f'<div class="lesson-section__content">{spec["steps"]}</div></section>\n',
            '<section id="tip" class="lesson-section" data-module="tip" data-title="اشتباه رایج">',
            '<div class="lesson-section__head"><h2 class="lesson-section__title">اشتباه رایج</h2></div>',
            f'<div class="lesson-section__content">{spec["tip"]}</div></section>\n',
            '<section id="practice" class="lesson-section" data-module="practice" data-title="تمرین">',
            '<div class="lesson-section__head"><h2 class="lesson-section__title">تمرین</h2></div>',
            f'<div class="lesson-section__content">{spec["practice"]}</div></section>\n',
        ]
    )


def build_page(slug: str, spec: dict) -> str:
    shell = SHELL_SOURCE.read_text(encoding="utf-8")
    head_end = shell.index("    <!-- ویدیوی آموزشی")
    body_start = shell.index('<div class="lesson-body">')
    tail_start = shell.index('    </div>\n\n    <section id="related-lessons"')
    head_shell = shell[:head_end]
    tail = shell[tail_start:]

    head_shell = head_shell.replace(
        "<title>مجموع اعداد دو رقمی مضرب ۶ — سؤال امتحان نهایی حسابان ۱ | آموزش ریاضی</title>",
        f"<title>{spec['title_short']} — سؤال امتحان نهایی حسابان ۱ | آموزش ریاضی</title>",
    )
    head_shell = re.sub(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{spec["description"]}">',
        head_shell,
        count=1,
    )
    head_shell = head_shell.replace(
        'data-lesson-type="graphing"', f'data-lesson-type="{spec.get("lesson_type", "graphing")}"'
    )
    head_shell = head_shell.replace(
        'data-lesson-slug="hesaban1-final-mult6-sums"', f'data-lesson-slug="{slug}"'
    )
    head_shell = head_shell.replace(
        '<h1 class="lesson-header__title">مجموع اعداد دو رقمی مضرب ۶ چند است؟</h1>',
        f'<h1 class="lesson-header__title">{spec["h1"]}</h1>',
    )
    head_shell = re.sub(
        r'<p class="lesson-header__lead">[^<]*</p>',
        f'<p class="lesson-header__lead">{spec["lead"]}</p>',
        head_shell,
        count=1,
    )
    if spec.get("badges"):
        head_shell = re.sub(
            r'<div class="lesson-header__meta">.*?</div>',
            '<div class="lesson-header__meta">' + spec["badges"] + "</div>",
            head_shell,
            count=1,
            flags=re.S,
        )

    video = ""
    media_ready = (ROOT / "media" / f"{slug}.webm").exists() and (ROOT / "media" / f"{slug}.fa.vtt").exists()
    if spec.get("video") and media_ready:
        v = spec["video"]
        video = VIDEO_TEMPLATE.format(
            lead=v["lead"], media_key=v["media_key"], slug=slug, aria=v["aria"]
        )

    tail = tail.replace(
        '<script src="../assets/hesaban1-mult6-sums.js" defer></script>',
        '<script src="../assets/hesaban1-stage.js" defer></script>\n'
        f'    <script src="../assets/{spec["script"]}" defer></script>',
    )
    return head_shell + video + section_body(spec) + tail


LESSONS: dict[str, dict] = {
    "hesaban1-final-half-life": {
        "title_short": "جرم باقی‌مانده با نیمه‌عمر",
        "description": "حل گام‌به‌گام سؤال امتحان نهایی حسابان ۱: نیمه‌عمر ۳۰ سال، نمونهٔ ۱۲۸ میلی‌گرمی، جرم باقی‌مانده پس از ۳۰۰ سال با دنبالهٔ هندسی",
        "lesson_type": "graphing",
        "h1": "بعد از ۳۰۰ سال چقدر از ماده باقی می‌ماند؟",
        "lead": "سؤال دنبالهٔ هندسی از امتحان نهایی حسابان ۱ (نوبت خرداد ۱۴۰۳): هر نیمه‌عمر، جرم را نصف می‌کند؛ پس ۱۰ بار نصف‌شدن یعنی تقسیم بر ۱۰۲۴.",
        "badges": '<span class="badge badge--accent">حسابان ۱</span><span class="badge">پایه یازدهم ریاضی</span><span class="badge badge--warm">امتحان نهایی خرداد ۱۴۰۳ · سؤال ۹</span>',
        "hook": "halflife",
        "script": "hesaban1-half-life.js",
        "graph": {"type": "half-life", "xmin": "-0.8", "xmax": "11.6", "ymin": "-14", "ymax": "146"},
        "controls": [
            ("prev", "قبلی"),
            ("play", "پخش"),
            ("next", "بعدی"),
            ("speed", "سرعت ۱×"),
            ("reset", "از ابتدا"),
        ],
        "slider": {"id": "steps", "out": "count", "label": "چند نیمه‌عمر گذشته؟", "min": "0", "max": "10", "start": "10", "start_fa": "۱۰"},
        "explain": (
            "<p>نیمه‌عمر یعنی «هر ۳۰ سال، جرم نصف می‌شود». پس جرم‌ها یک <b>دنبالهٔ هندسی</b> می‌سازند: "
            '<bdi dir="ltr" class="math-inline" data-math="128,\\; 64,\\; 32,\\; 16,\\; \\dots">128,\\; 64,\\; 32,\\; 16,\\; \\dots</bdi> '
            "که جملهٔ اولش ۱۲۸ و نسبتش <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"r=\\frac{1}{2}\">r=\\frac{1}{2}</bdi> است. "
            "فقط باید بشماریم ۳۰۰ سال چند نیمه‌عمر است.</p>"
        ),
        "steps": (
            '<p>۱) تعداد نیمه‌عمرها:</p>'
            '<div class="math-block" dir="ltr"><span data-math-display="\\frac{300}{30}=10">\\frac{300}{30}=10</span></div>'
            "<p>۲) جملهٔ عمومی دنبالهٔ هندسی: جملهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"n\">n</bdi>‌ام با "
            '<bdi dir="ltr" class="math-inline" data-math="a_n=a_1 r^{\\,n-1}">a_n=a_1 r^{\\,n-1}</bdi> به دست می‌آید. '
            "ابتدای کار «صفر نیمه‌عمر» است، پس ۱۰ بار نصف‌شدن یعنی توان ۱۰:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="m=128\\times\\left(\\frac{1}{2}\\right)^{10}">m=128\\times\\left(\\frac{1}{2}\\right)^{10}</span></div>'
            '<p>۳) مقدار توان: <bdi dir="ltr" class="math-inline" data-math="2^{10}=1024">2^{10}=1024</bdi> پس </p>'
            '<div class="math-block" dir="ltr"><span data-math-display="128\\times\\frac{1}{1024}=\\frac{128}{1024}=0{,}125">128\\times\\frac{1}{1024}=\\frac{128}{1024}=0{,}125</span></div>'
            "<p>۴) جواب: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"0{,}125\">0{,}125</bdi> میلی‌گرم، یعنی یک‌هشتم گرم.</p>"
            "<p>منبع سؤال: امتحان نهایی حسابان ۱، رشتهٔ ریاضی و فیزیک — نوبت خرداد ۱۴۰۳، سؤال ۹.</p>"
        ),
        "tip": (
            "<p>دو اشتباه رایج: (۱) شمردن ۳۰۰ ÷ ۳۰ به‌عنوان «تعداد جمله» و گذاشتن توان ۹ به‌جای ۱۰ — چون از لحظهٔ صفر شروع می‌کنیم، "
            "۱۰ نصف‌شدن یعنی توان ۱۰؛ با توان ۹ جواب ۰٫۲۵ درمی‌آید که دو برابرِ جواب درست است. "
            "(۲) فراموش‌کردن واحد: جواب ۰٫۱۲۵ <b>میلی‌گرم</b> است، نه ۰٫۱۲۵ گرم. یک راه کنترل: نصف‌کردن پشت‌سرهم ۱۲۸ تا ۰٫۱۲۵ دقیقاً ۱۰ بار طول می‌کشد.</p>"
        ),
        "practice": (
            "<p>نیمه‌عمر یک مادهٔ دیگر ۲۰ سال است و ۶۴ گرم از آن داریم. پس از ۱۰۰ سال چند گرم باقی می‌ماند؟</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>۱۰۰ ÷ ۲۰ = ۵ نیمه‌عمر، پس '
            '<bdi dir="ltr" class="math-inline" data-math="64\\times\\left(\\frac{1}{2}\\right)^{5}=\\frac{64}{32}=2">64\\times\\left(\\frac{1}{2}\\right)^{5}=\\frac{64}{32}=2</bdi>'
            " گرم باقی می‌ماند.</p></div>"
        ),
        "video": {
            "lead": "از تعریف نیمه‌عمر تا جواب ۰٫۱۲۵ میلی‌گرم: چرا توان ۱۰ است و نه ۹، و چطور نصف‌کردن پشت‌سرهم را به یک فرمول کوتاه تبدیل می‌کنیم. گویندگی فارسی و زیرنویس همراه ویدیو است.",
            "media_key": "hesaban1HalfLife",
            "aria": "ویدیوی آموزش جرم باقی‌مانده با نیمه‌عمر و دنبالهٔ هندسی",
        },
    },
}

SOURCE_KHORDAD = "امتحان نهایی خرداد ۱۴۰۳"


def _badge(source: str) -> str:
    return (
        '<span class="badge badge--accent">حسابان ۱</span>'
        '<span class="badge">پایه یازدهم ریاضی</span>'
        f'<span class="badge badge--warm">{source}</span>'
    )


CONTROLS_STD = [
    ("prev", "قبلی"),
    ("play", "پخش"),
    ("next", "بعدی"),
    ("speed", "سرعت ۱×"),
    ("reset", "از ابتدا"),
]

LESSONS.update({
    "hesaban1-final-roots-sum": {
        "title_short": "مجموع ریشه‌های معادلهٔ درجه دوم",
        "description": "حل گام‌به‌گام سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۱-الف): مجموع ریشه‌های 4x²−3x−7 با فرمول ویتا؛ گزارهٔ −۴/۳ نادرست است و جواب ۳/۴ است",
        "lesson_type": "graphing",
        "h1": "مجموع ریشه‌های 4x² − 3x − 7 برابر −۴/۳ است؟",
        "lead": "سؤال صحیح/غلط از امتحان نهایی حسابان ۱ (نوبت خرداد ۱۴۰۳، سؤال ۱-الف): با فرمول ویتا مجموع ریشه‌ها ۳/۴ است، پس گزاره نادرست است.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۱-الف"),
        "hook": "rootssum",
        "script": "hesaban1-roots-sum.js",
        "graph": {"type": "roots-sum", "xmin": "-3", "xmax": "4", "ymin": "-14", "ymax": "14"},
        "controls": CONTROLS_STD,
        "slider": {"id": "a", "out": "aval", "label": "ضریب a", "min": "1", "max": "6", "start": "4", "start_fa": "a = ۴"},
        "explain": (
            "<p>در معادلهٔ درجه دوم <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"ax^2+bx+c=0\">ax^2+bx+c=0</bdi> "
            "دو فرمول کوتاه داریم که بدون حل معادله، رابطهٔ ریشه‌ها را می‌دهند: "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"S=-\\frac{b}{a}\">S=-\\frac{b}{a}</bdi> و "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"P=\\frac{c}{a}\">P=\\frac{c}{a}</bdi>. "
            "برای همین سؤال کافی است ضرایب را با علامت درست جای‌گذاری کنیم.</p>"
        ),
        "steps": (
            "<p>۱) ضرایب را با علامت می‌نویسیم: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"a=4,\\;b=-3,\\;c=-7\">a=4,\\;b=-3,\\;c=-7</bdi></p>"
            "<p>۲) مجموع ریشه‌ها:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="S=-\\frac{b}{a}=-\\frac{-3}{4}=\\frac{3}{4}">S=-\\frac{b}{a}=\\frac{3}{4}</span></div>'
            "<p>۳) حاصل‌ضرب ریشه‌ها:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="P=\\frac{c}{a}=\\frac{-7}{4}=-\\frac{7}{4}">P=-\\frac{7}{4}</span></div>'
            "<p>۴) پس گزارهٔ آزمون («−۴/۳») نادرست است؛ جواب درست <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"S=\\frac{3}{4}\">S=\\frac{3}{4}</bdi> است. "
            "کنترل با حل کامل: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"\\Delta=121\">\\Delta=121</bdi> و ریشه‌های ۷/۴ و −۱ که جمعشان ۳/۴ است.</p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، رشتهٔ ریاضی و فیزیک — سؤال ۱-الف.</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: نوشتن <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"S=\\frac{b}{a}\">S=\\frac{b}{a}</bdi> به‌جای "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"-\\frac{b}{a}\">-\\frac{b}{a}</bdi> — با این اشتباه جواب −۳/۴ درمی‌آید. "
            "خطای دوم: برداشتن علامت منفیِ b هنگام جای‌گذاری. عادت خوب: اول a و b و c را با علامت بنویس، بعد فرمول را پر کن.</p>"
        ),
        "practice": (
            "<p>برای معادلهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"2x^2-5x+3=0\">2x^2-5x+3=0</bdi> مجموع و حاصل‌ضرب ریشه‌ها را پیدا کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>a = ۲، b = −۵، c = ۳؛ پس '
            '<bdi dir="ltr" class="math-inline" data-math="S=\\frac{5}{2}">S=\\frac{5}{2}</bdi> و '
            '<bdi dir="ltr" class="math-inline" data-math="P=\\frac{3}{2}">P=\\frac{3}{2}</bdi> '
            "(ریشه‌ها ۱ و ۳/۲ هستند).</p></div>"
        ),
        "video": {
            "lead": "از خواندن سؤال تا رد کردن گزاره: چرا مجموع ریشه‌ها ۳/۴ است و کجا علامت منفی گم می‌شود.",
            "media_key": "hesaban1RootsSum",
            "aria": "ویدیوی آموزش مجموع ریشه‌های معادلهٔ درجه دوم با فرمول ویتا",
        },
    },
    "hesaban1-final-quadratic-delta": {
        "title_short": "حل معادلهٔ درجه دوم با دلتا",
        "description": "حل گام‌به‌گام 4x²−3x−7=0 با فرمول دلتا: Δ=121 و ریشه‌های ۷/۴ و −۱ — بر پایهٔ سؤال ۱-الف امتحان نهایی حسابان ۱ خرداد ۱۴۰۳",
        "lesson_type": "graphing",
        "h1": "ریشه‌های 4x² − 3x − 7 کدام‌اند؟",
        "lead": "همان معادلهٔ سؤال ۱ آزمون حسابان ۱ (خرداد ۱۴۰۳)، این‌بار برای پیدا کردن ریشه‌ها: Δ=۱۲۱ و ریشه‌های ۷/۴ و −۱.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۱-الف"),
        "hook": "delta",
        "script": "hesaban1-quadratic-delta.js",
        "graph": {"type": "quadratic-delta", "xmin": "-3", "xmax": "4", "ymin": "-8", "ymax": "16"},
        "controls": CONTROLS_STD,
        "slider": {"id": "a", "out": "aval", "label": "ضریب a", "min": "1", "max": "6", "start": "4", "start_fa": "a = ۴"},
        "explain": (
            "<p>فرمول حل معادلهٔ درجه دوم با دلتا کار می‌کند: "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"\\Delta=b^2-4ac\">\\Delta=b^2-4ac</bdi> و سپس "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=\\frac{-b\\pm\\sqrt{\\Delta}}{2a}\">x=\\frac{-b\\pm\\sqrt{\\Delta}}{2a}</bdi>. "
            "علامت دلتا تعداد ریشه‌های حقیقی را می‌گوید و نمودار سهمی همان را نشان می‌دهد.</p>"
        ),
        "steps": (
            "<p>۱) دلتا:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="\\Delta=(-3)^2-4(4)(-7)=9+112=121">\\Delta=121</span></div>'
            "<p>۲) ریشهٔ دلتا ۱۱ است؛ جای‌گذاری در فرمول:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="x=\\frac{3\\pm 11}{8}">x=\\frac{3\\pm 11}{8}</span></div>'
            "<p>۳) دو ریشه: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=\\frac{7}{4}\">x=\\frac{7}{4}</bdi> و "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=-1\">x=-1</bdi></p>"
            "<p>۴) بررسی با ویتا: جمع ۳/۴ و ضرب −۷/۴ — همان چیزی که ضرایب می‌گفتند.</p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، سؤال ۱-الف (همان معادله، پرسش ریشه‌ها).</p>"
        ),
        "tip": (
            "<p>دو اشتباه رایج: (۱) فراموش‌کردن منفیِ b در صورت کسر — باید ۳ باشد نه −۳. "
            "(۲) اشتباه در علامت جملهٔ ۴ac وقتی c منفی است: ۴×۴×(−۷) می‌شود −۱۱۲ و با منفیِ فرمول، مثبت می‌شود. "
            "کنترل سریع: حاصل‌ضرب ریشه‌ها باید c/a باشد.</p>"
        ),
        "practice": (
            "<p>معادلهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x^2-6x+5=0\">x^2-6x+5=0</bdi> را با دلتا حل کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>Δ = ۳۶ − ۲۰ = ۱۶ و √Δ = ۴؛ پس x = (۶ ± ۴)/۲ یعنی ۵ و ۱.</p></div>'
        ),
        "video": {
            "lead": "دلتا از صفر تا جواب: چرا ۱۲۱ می‌شود، چرا دو ریشه داریم و ریشه‌ها چطور با ویتا چک می‌شوند.",
            "media_key": "hesaban1QuadraticDelta",
            "aria": "ویدیوی آموزش حل معادلهٔ درجه دوم با دلتا",
        },
    },
    "hesaban1-final-radical": {
        "title_short": "حل معادلهٔ گنگ",
        "description": "حل گام‌به‌گام معادلهٔ گنگ √(x+1)=x−5 از امتحان نهایی حسابان ۱ خرداد ۱۴۰۳ (سؤال ۵): جواب x=۸ و رد شدن جواب خارجی x=۳",
        "lesson_type": "graphing",
        "h1": "معادلهٔ √(x+1) = x − 5 را حل کن",
        "lead": "سؤال ۵ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳): توان دو دو جواب ظاهری می‌دهد، اما فقط x=۸ در معادلهٔ اصلی درست است.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۵"),
        "hook": "radical",
        "script": "hesaban1-radical.js",
        "graph": {"type": "radical", "xmin": "-2", "xmax": "12", "ymin": "-8", "ymax": "10"},
        "controls": CONTROLS_STD,
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "0", "max": "12", "start": "3", "start_fa": "x = ۳"},
        "explain": (
            "<p>در معادلهٔ گنگ، رادیکال را تنها می‌کنیم و دو طرف را به توان دو می‌رسانیم. "
            "این کار معادله را عوض می‌کند، بنابراین هر جواب باید در <b>معادلهٔ اصلی</b> امتحان شود. "
            "شرط پنهان هم این است که سمت راست رادیکال نامنفی باشد: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x-5\\ge 0\">x-5\\ge 0</bdi>.</p>"
        ),
        "steps": (
            "<p>۱) توان دو دو طرف:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="x+1=(x-5)^2=x^2-10x+25">x+1=x^2-10x+25</span></div>'
            "<p>۲) مرتب‌کردن:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="x^2-11x+24=0\\;\\Longrightarrow\\;x=8\\;\\text{یا}\\;x=3">x^2-11x+24=0</span></div>'
            "<p>۳) بررسی در معادلهٔ اصلی: برای x=۳ رادیکال ۲ می‌شود ولی سمت راست −۲ است ⇒ خارجی. "
            "برای x=۸ رادیکال ۹ می‌شود ۳ و سمت راست هم ۳ ⇒ درست.</p>"
            "<p>۴) جواب: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=8\">x=8</bdi></p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، سؤال ۵.</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: پذیرفتن هر دو ریشهٔ معادلهٔ توان‌دوداده. توان دو، معادلهٔ جدید می‌سازد و جواب اضافی تولید می‌کند. "
            "نوشتن شرط <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x\\ge 5\">x\\ge 5</bdi> پیش از حل، جواب خارجی را از همان اول حذف می‌کند.</p>"
        ),
        "practice": (
            "<p>معادلهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"\\sqrt{x+5}=x-1\">\\sqrt{x+5}=x-1</bdi> را حل کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>توان دو: x+5 = x²−۲x+۱ ⇒ x²−۳x−۴ = ۰ ⇒ x = ۴ یا x = −۱. '
            "بررسی: x=4 درست است (۳=۳) ولی x=−۱ سمت راست منفی می‌دهد؛ جواب فقط x=۴.</p></div>"
        ),
        "video": {
            "lead": "چرا این معادله دو جواب ظاهری دارد ولی یک جواب واقعی: نقش شرط x−5 ≥ ۰ و بررسی در معادلهٔ اصلی.",
            "media_key": "hesaban1Radical",
            "aria": "ویدیوی آموزش حل معادلهٔ گنگ و حذف جواب خارجی",
        },
    },
    "hesaban1-final-abs-relation": {
        "title_short": "قدرمطلق و تابع‌بودن",
        "description": "پاسخ سؤال ۱-ب امتحان نهایی حسابان ۱ خرداد ۱۴۰۳: در رابطهٔ |y|=x+1 هر x دو y دارد، پس y تابعی از x نیست",
        "lesson_type": "graphing",
        "h1": "در |y| = x + 1، آیا y تابعی از x است؟",
        "lead": "سؤال صحیح/غلط ۱-ب آزمون حسابان ۱ (خرداد ۱۴۰۳): قدرمطلق دو مقدار می‌سازد، پس یک x دو y دارد و رابطه تابع نیست.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۱-ب"),
        "hook": "absrel",
        "script": "hesaban1-abs-relation.js",
        "graph": {"type": "abs-relation", "xmin": "-2", "xmax": "7", "ymin": "-9", "ymax": "9"},
        "controls": CONTROLS_STD,
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "-1", "max": "6", "start": "3", "start_fa": "x = ۳"},
        "explain": (
            "<p>تعریف تابع می‌گوید هر عضو دامنه فقط یک تصویر داشته باشد. در رابطهٔ "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|y|=x+1\">|y|=x+1</bdi> اگر قدرمطلق را باز کنیم، "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"y=\\pm(x+1)\">y=\\pm(x+1)</bdi> به دست می‌آید؛ "
            "یعنی برای هر x دو مقدار y — نمودارش دو نیم‌خط است، نه یک تابع.</p>"
        ),
        "steps": (
            "<p>۱) دامنهٔ رابطه: سمت راست قدرمطلق نامنفی است، پس <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x+1\\ge 0\">x+1\\ge 0</bdi> یعنی x ≥ −۱.</p>"
            "<p>۲) یک مثال عددی: برای x = ۳ داریم |y| = ۴، پس y = ۴ یا y = −۴.</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="(3,4)\\;,\\;(3,-4)">(3,4)\\;,\\;(3,-4)</span></div>'
            "<p>۳) دو نقطه با x یکسان؛ خلاف تعریف تابع ⇒ y تابعی از x نیست و گزارهٔ آزمون <b>درست</b> است.</p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، سؤال ۱-ب.</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: گرفتن ریشهٔ دوم و نوشتن y = x + 1. قدرمطلق را دست‌کم نگیر: "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|y|=k\Rightarrow y=\\pm k\">|y|=k\\Rightarrow y=\\pm k</bdi>. "
            "در امتحان، یک مثال عددی ساده برای رد کردن تابع‌بودن کافی است.</p>"
        ),
        "practice": (
            "<p>آیا رابطهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=y^2+1\">x=y^2+1</bdi>، y را تابعی از x می‌کند؟</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>خیر. با حل برحسب y داریم y = ±√(x−۱)؛ برای x = ۵ دو مقدار y = ۲ و y = −۲ به دست می‌آید.</p></div>'
        ),
        "video": {
            "lead": "قدرمطلق چطور یک رابطه را از تابع‌بودن خارج می‌کند: نمای دو نیم‌خط و یک مثال عددی قاطع.",
            "media_key": "hesaban1AbsRelation",
            "aria": "ویدیوی آموزش قدرمطلق و تشخیص تابع‌بودن رابطه",
        },
    },
    "hesaban1-final-point-line": {
        "title_short": "فاصلهٔ نقطه از خط",
        "description": "حل گام‌به‌گام سؤال ۶ امتحان نهایی حسابان ۱ خرداد ۱۴۰۳: فاصلهٔ A(−2,4) از خط 4x−3y+12=0 برابر ۸/۵",
        "lesson_type": "graphing",
        "h1": "فاصلهٔ A(−2,4) از خط 4x − 3y + 12 = 0 چقدر است؟",
        "lead": "سؤال ۶ امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳): با فرمول فاصله، صورت ۸ و مخرج ۵ می‌شود؛ جواب ۸/۵ = ۱٫۶.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۶"),
        "hook": "pointline",
        "script": "hesaban1-point-line.js",
        "graph": {"type": "point-line", "xmin": "-6", "xmax": "5", "ymin": "-4", "ymax": "9"},
        "controls": CONTROLS_STD,
        "slider": {"id": "x", "out": "xval", "label": "طول نقطهٔ A", "min": "-6", "max": "4", "start": "-2", "start_fa": "x₀ = −۲"},
        "explain": (
            "<p>کوتاه‌ترین فاصلهٔ یک نقطه از یک خط، پارهٔ عمود بر خط است. با فرمول "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"d=\\frac{|ax_0+by_0+c|}{\\sqrt{a^2+b^2}}\">d=\\frac{|ax_0+by_0+c|}{\\sqrt{a^2+b^2}}</bdi> "
            "بدون رسم هم می‌شود آن را حساب کرد.</p>"
        ),
        "steps": (
            "<p>۱) مخرج: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"\\sqrt{4^2+(-3)^2}=5\">\\sqrt{4^2+(-3)^2}=5</bdi></p>"
            "<p>۲) صورت با مختصات A(−۲، ۴):</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="|4(-2)-3(4)+12|=|-8-12+12|=8">|4(-2)-3(4)+12|=8</span></div>'
            "<p>۳) تقسیم:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="d=\\frac{8}{5}=1{,}6">d=\\frac{8}{5}=1{,}6</span></div>'
            "<p>۴) جواب: فاصله ۸/۵ یا ۱٫۶ واحد.</p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، سؤال ۶.</p>"
        ),
        "tip": (
            "<p>سه اشتباه رایج: جا انداختن قدرمطلق (و گرفتن فاصلهٔ منفی)، فراموش‌کردن جملهٔ ثابت c = ۱۲، "
            "و نوشتن <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"a+b\">a+b</bdi> در مخرج به‌جای "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"\\sqrt{a^2+b^2}\">\\sqrt{a^2+b^2}</bdi>.</p>"
        ),
        "practice": (
            "<p>فاصلهٔ نقطهٔ B(۱، −۲) از خط <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"3x+4y-5=0\">3x+4y-5=0</bdi> را حساب کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>صورت: |۳ + ۴(−۲) − ۵| = |−۱۰| = ۱۰ و مخرج ۵؛ پس فاصله ۲ است.</p></div>'
        ),
        "video": {
            "lead": "فرمول فاصلهٔ نقطه از خط با یک مثال کامل نهایی: صورت، مخرج، و پارهٔ عمودی که روی نمودار می‌بینی.",
            "media_key": "hesaban1PointLine",
            "aria": "ویدیوی آموزش فاصلهٔ نقطه از خط با فرمول",
        },
    },
    "hesaban1-final-abs-distance": {
        "title_short": "قدرمطلق به‌معنای فاصله",
        "description": "پاسخ سؤال ۲-الف امتحان نهایی حسابان ۱ خرداد ۱۴۰۳: «فاصلهٔ بین x و ۳ برابر ۷ است» یعنی |x−3|=7 و جواب‌ها ۱۰ و −۴",
        "lesson_type": "graphing",
        "h1": "«فاصلهٔ بین x و ۳ برابر ۷ است» را با قدرمطلق بنویس",
        "lead": "سؤال جای خالی ۲-الف آزمون حسابان ۱ (خرداد ۱۴۰۳): قدرمطلق یعنی فاصله؛ پس |x−3|=7 و دو جواب ۱۰ و −۴ داریم.",
        "badges": _badge("امتحان نهایی خرداد ۱۴۰۳ · سؤال ۲-الف"),
        "hook": "absdist",
        "script": "hesaban1-abs-distance.js",
        "graph": {"type": "abs-distance", "xmin": "-8", "xmax": "13", "ymin": "-3", "ymax": "3"},
        "controls": CONTROLS_STD,
        "slider": {"id": "b", "out": "bval", "label": "اندازهٔ فاصله", "min": "1", "max": "9", "start": "7", "start_fa": "فاصله = ۷"},
        "explain": (
            "<p><bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x-a|\">|x-a|</bdi> فاصلهٔ نقطهٔ x از نقطهٔ a روی محور اعداد است. "
            "پس عبارت «فاصلهٔ بین x و ۳ برابر ۷ است» می‌شود "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x-3|=7\">|x-3|=7</bdi> — و روی محور، دو نقطه به یک اندازه از ۳ دورند.</p>"
        ),
        "steps": (
            "<p>۱) نوشتن رابطه: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x-3|=7\">|x-3|=7</bdi></p>"
            "<p>۲) دو حالت:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="x-3=7\\;\\text{یا}\\;x-3=-7">x-3=7\\;\\text{یا}\\;x-3=-7</span></div>'
            "<p>۳) حل: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=10\">x=10</bdi> یا "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x=-4\">x=-4</bdi></p>"
            "<p>۴) بررسی: |۱۰−۳|=۷ و |−۴−۳|=۷؛ هر دو درست.</p>"
            "<p>منبع سؤال: " + SOURCE_KHORDAD + "، سؤال ۲-الف.</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: باز کردن قدرمطلق به‌شکل <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x|-|3|\">|x|-|3|</bdi> و از دست دادن جواب دوم. "
            "یادت باشد <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x-a|=b\">|x-a|=b</bdi> با b مثبت همیشه <b>دو</b> جواب دارد؛ "
            "اگر b منفی باشد هیچ جوابی ندارد.</p>"
        ),
        "practice": (
            "<p>معادلهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x+2|=5\">|x+2|=5</bdi> را حل کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>x+2 = ۵ ⇒ x = ۳ و x+2 = −۵ ⇒ x = −۷؛ دو جواب ۳ و −۷.</p></div>'
        ),
        "video": {
            "lead": "قدرمطلق به‌زبان فاصله: چرا یک معادله دو جواب دارد و چطور روی محور اعداد ببینیمشان.",
            "media_key": "hesaban1AbsDistance",
            "aria": "ویدیوی آموزش قدرمطلق به‌معنای فاصله و حل معادلهٔ قدرمطلق",
        },
    },
    "hesaban1-final-abs-inequality": {
        "title_short": "نامعادلهٔ قدرمطلق",
        "description": "حل نامعادلهٔ قدرمطلق |x−3|<7 با بازهٔ (−4,10) — تمرین هم‌خانوادهٔ سؤال ۲-الف امتحان نهایی حسابان ۱ خرداد ۱۴۰۳",
        "lesson_type": "graphing",
        "h1": "نامعادلهٔ |x − 3| < 7 را حل کن",
        "lead": "تمرین هم‌خانوادهٔ سؤال ۲-الف آزمون حسابان ۱ (خرداد ۱۴۰۳): این‌بار «کمتر از» داریم، پس جواب یک بازه است: −۴ < x < ۱۰.",
        "badges": _badge("تمرین هم‌خانوادهٔ سؤال ۲-الف · خرداد ۱۴۰۳"),
        "hook": "absineq",
        "script": "hesaban1-abs-inequality.js",
        "graph": {"type": "abs-inequality", "xmin": "-9", "xmax": "13", "ymin": "-3", "ymax": "3"},
        "controls": CONTROLS_STD,
        "slider": {"id": "x", "out": "xval", "label": "مقدار x", "min": "-8", "max": "12", "start": "0", "start_fa": "x = ۰"},
        "explain": (
            "<p>قاعدهٔ قدرمطلق: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|A|<b\\iff -b<A<b\">|A|<b\\iff -b<A<b</bdi>. "
            "یعنی «فاصلهٔ کمتر از b» به یک بازه تبدیل می‌شود، برخلاف حالت مساوی که دو نقطه می‌داد. "
            "برای <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|A|>b\">|A|>b</bdi> جواب دو بازهٔ جدا است.</p>"
        ),
        "steps": (
            "<p>۱) باز کردن نامعادله: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"-7<x-3<7\">-7<x-3<7</bdi></p>"
            "<p>۲) کران بالا: x − 3 &lt; 7 ⇒ x &lt; 10</p>"
            "<p>۳) کران پایین: x − 3 &gt; −۷ ⇒ x &gt; −۴ (با منفی، جهت نامعادله برمی‌گردد)</p>"
            "<p>۴) جواب: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"-4<x<10\">-4<x<10</bdi>؛ دو سر بازه خودشان جواب نیستند.</p>"
            "<p>منبع: تمرین هم‌خانوادهٔ " + SOURCE_KHORDAD + "، سؤال ۲-الف (سؤال آزمون، حالت مساوی بود).</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: نوشتن جواب به‌صورت «x &lt; ۱۰ <b>یا</b> x &lt; −۴». این دو کران باید با «و» ترکیب شوند و بازه بسازند. "
            "همچنین اگر نماد ≤ باشد، دو سر بازه بسته می‌شوند و جواب [−۴، ۱۰] است.</p>"
        ),
        "practice": (
            "<p>نامعادلهٔ <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"|x-1|\\le 4\">|x-1|\\le 4</bdi> را حل کن.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>−۴ ≤ x−۱ ≤ ۴ ⇒ −۳ ≤ x ≤ ۵؛ بازهٔ بستهٔ [−۳، ۵].</p></div>'
        ),
        "video": {
            "lead": "تفاوت معادله و نامعادلهٔ قدرمطلق: چرا جواب از دو نقطه به یک بازه تبدیل می‌شود.",
            "media_key": "hesaban1AbsInequality",
            "aria": "ویدیوی آموزش حل نامعادلهٔ قدرمطلق",
        },
    },
    "hesaban1-final-roots-equation": {
        "title_short": "تشکیل معادله از ریشه‌ها",
        "description": "ساخت معادلهٔ درجه دوم با ریشه‌های ۲ و −۳ به کمک ویتا — تمرین وارونِ سؤال ۱-الف امتحان نهایی حسابان ۱ خرداد ۱۴۰۳",
        "lesson_type": "graphing",
        "h1": "معادله‌ای بساز که ریشه‌هایش ۲ و −۳ باشند",
        "lead": "تمرین وارونِ سؤال ۱-الف آزمون حسابان ۱ (خرداد ۱۴۰۳): از مجموع و حاصل‌ضرب ریشه‌ها به معادلهٔ x² + x − 6 = 0 می‌رسیم.",
        "badges": _badge("تمرین وارونِ سؤال ۱-الف · خرداد ۱۴۰۳"),
        "hook": "rootseq",
        "script": "hesaban1-roots-equation.js",
        "graph": {"type": "roots-equation", "xmin": "-6", "xmax": "5", "ymin": "-10", "ymax": "8"},
        "controls": CONTROLS_STD,
        "slider": {"id": "x2", "out": "x2val", "label": "ریشهٔ دوم", "min": "0", "max": "5", "start": "2", "start_fa": "ریشهٔ دوم = ۲"},
        "explain": (
            "<p>الگوی ویتا را برعکس می‌خوانیم: اگر <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"S\">S</bdi> مجموع و "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"P\">P</bdi> حاصل‌ضرب ریشه‌ها باشد، معادلهٔ درجه دوم "
            "<bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x^2-Sx+P=0\">x^2-Sx+P=0</bdi> ریشه‌های مورد نظر را دارد "
            "(همان بسط <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"(x-x_1)(x-x_2)=0\">(x-x_1)(x-x_2)=0</bdi>).</p>"
        ),
        "steps": (
            "<p>۱) مجموع: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"S=2+(-3)=-1\">S=2+(-3)=-1</bdi></p>"
            "<p>۲) حاصل‌ضرب: <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"P=2\\times(-3)=-6\">P=2\\times(-3)=-6</bdi></p>"
            "<p>۳) جای‌گذاری در الگو:</p>"
            '<div class="math-block" dir="ltr"><span data-math-display="x^2-(-1)x+(-6)=0\\;\\Longrightarrow\\;x^2+x-6=0">x^2+x-6=0</span></div>'
            "<p>۴) بررسی با تجزیه: (x−۲)(x+۳) = x² + x − ۶؛ درست است.</p>"
            "<p>منبع: تمرین وارونِ " + SOURCE_KHORDAD + "، سؤال ۱-الف.</p>"
        ),
        "tip": (
            "<p>اشتباه رایج: نوشتن <bdi dir=\"ltr\" class=\"math-inline\" data-math=\"x^2+Sx+P=0\">x^2+Sx+P=0</bdi> با علامت مثبتِ S؛ "
            "چون S = −۱ است، جملهٔ خطی می‌شود +x. خطای دوم: علامت P وقتی ریشه‌ها علامت مخالف دارند (حاصل‌ضرب منفی است).</p>"
        ),
        "practice": (
            "<p>معادلهٔ درجه دومی بنویس که ریشه‌هایش −۱ و ۴ باشند.</p>"
            '<button type="button" class="btn btn--sm btn--subtle" data-reveal-toggle="a1" data-label-closed="مشاهده پاسخ" data-label-open="پنهان کردن پاسخ">مشاهده پاسخ</button>'
            '<div id="a1" class="reveal-box" hidden><p>S = ۳ و P = −۴؛ پس x² − ۳x − ۴ = 0 که همان (x+۱)(x−۴) = 0 است.</p></div>'
        ),
        "video": {
            "lead": "از ریشه به ضریب: چطور با مجموع و حاصل‌ضرب، معادلهٔ درجه دوم را در چند ثانیه بسازیم.",
            "media_key": "hesaban1RootsEquation",
            "aria": "ویدیوی آموزش تشکیل معادلهٔ درجه دوم از ریشه‌ها",
        },
    },
})


def main(argv: list[str]) -> int:
    wanted = argv[1:] or list(LESSONS)
    for slug in wanted:
        spec = LESSONS[slug]
        html = build_page(slug, spec)
        out = LESSONS_DIR / f"{slug}.html"
        out.write_text(html, encoding="utf-8")
        print(f"نوشته شد: {out.relative_to(ROOT)} ({len(html.splitlines())} خط)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
