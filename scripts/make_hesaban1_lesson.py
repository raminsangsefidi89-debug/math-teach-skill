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
        f'<script src="../assets/{spec["script"]}" defer></script>',
    )
    return head_shell + video + section_body(spec) + tail


LESSONS: dict[str, dict] = {
    "hesaban1-final-half-life": {
        "title_short": "جرم باقی‌مانده با نیمه‌عمر",
        "description": "حل گام‌به‌گام سؤال امتحان نهایی حسابان ۱: نیمه‌عمر ۳۰ سال، نمونهٔ ۱۲۸ میلی‌گرمی، جرم باقی‌مانده پس از ۳۰۰ سال با دنبالهٔ هندسی",
        "lesson_type": "graphing",
        "h1": "بعد از ۳۰۰ سال چقدر از ماده باقی می‌ماند؟",
        "lead": "سؤال دنبالهٔ هندسی از امتحان نهایی حسابان ۱ (نوبت شهریور ۱۴۰۳): هر نیمه‌عمر، جرم را نصف می‌کند؛ پس ۱۰ بار نصف‌شدن یعنی تقسیم بر ۱۰۲۴.",
        "badges": '<span class="badge badge--accent">حسابان ۱</span><span class="badge">پایه یازدهم ریاضی</span><span class="badge badge--warm">امتحان نهایی شهریور ۱۴۰۳ · سؤال ۳</span>',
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
            "<p>منبع سؤال: امتحان نهایی حسابان ۱، رشتهٔ ریاضی و فیزیک — نوبت شهریور ۱۴۰۳، سؤال ۳.</p>"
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
