#!/usr/bin/env python3
"""ساخت ویدیوی درس‌های «سؤال‌های نهایی حسابان ۱» از روی یک الگوی مشترک.

برای هر درس، سه فایل ساخته می‌شود:
  video/lessons/<slug>/scenes.py   صحنه‌های Manim (شش صحنه، همان زبان بصری درس ۱ و ۲)
  video/lessons/<slug>/build.py    خط تولید صدا/زیرنویس/خروجی (از روی build.py درس ۱)
  video/lessons/<slug>/SCRIPT.md   متن گویندگی و نقشهٔ صحنه‌ها

اجرا:  python3 scripts/make_hesaban1_video.py [slug ...]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RED = "RED"
SIENNA = "SIENNA"
TEAL = "TEAL"

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "video" / "lessons"
TEMPLATE_SLUG = "hesaban1-final-mult6-sums"

SCENES_HEAD = '''"""ویدیوی درس «{title}» — آموزش ریاضی فارسی

{question_doc}

رندر: Manim Community. گویندگی محلی و زیرنویس در build.py اضافه می‌شوند؛
بازهٔ صحنه‌ها از طول واقعی صدا می‌آید (LESSON_TIMING).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
from manim import *

PAPER = "#f6f1e7"
CREAM = "#fcf9f3"
INK = "#241f1a"
TEAL = "#2b5c59"
TEAL_SOFT = "#e3eeec"
SIENNA = "#8a4f20"
GOLD = "#d9a441"
DARK = "#12100e"
RED = "#c0392b"

config.background_color = PAPER

REPO_ROOT = Path(__file__).resolve().parents[3]
FONT_DIR = os.environ.get("INTRO_FONT_DIR", str(REPO_ROOT / "video" / "intro" / "fonts"))
FONT_NAME = os.environ.get("INTRO_FONT", "Vazirmatn")

FRAME_W = config.frame_width
FRAME_H = config.frame_height

DEFAULT_SEG = [(0.0, 7.0), (7.0, 14.0), (14.0, 21.0), (21.0, 28.0), (28.0, 35.0), (35.0, 42.0)]


def _load_timing() -> tuple[list[tuple[float, float]], float]:
    path = os.environ.get("LESSON_TIMING")
    if path:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            seg = [(float(a), float(b)) for a, b in data["seg"]]
            if seg:
                return seg, float(data.get("total", seg[-1][1]))
        except Exception as exc:  # pragma: no cover
            print(f"[warn] زمان‌بندی خوانده نشد ({{exc}})؛ پیش‌فرض استفاده می‌شود")
    return DEFAULT_SEG, DEFAULT_SEG[-1][1]


SEG, TOTAL = _load_timing()
SPEED = float(os.environ.get("LESSON_SPEED", "1") or 1)


def ramp(t: float) -> float:
    return smooth(t)


def register_vazirmatn() -> None:
    import subprocess

    for pattern in ("*Vazirmatn*.ttf", "*Vazir*.ttf"):
        for font in sorted(Path(FONT_DIR).glob(pattern)):
            try:
                subprocess.run(["fc-cache", "-f", str(font.parent)], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass


def place(mobject, point):
    try:
        mobject.move_to(point)
    except Exception as exc:  # pragma: no cover
        print(f"[warn] جای‌گذاری ناموفق: {{exc}}")
    return mobject


def fa_text(text: str, size: int = 40, color: str = INK, weight: str = "NORMAL") -> Text:
    """متن فارسی با فونت سایت؛ با چند حالت جایگزین برای هندسهٔ خالی Pango."""
    for candidate in (text, "\\u200f" + text + "\\u200f", text + "\\u200c", text + "  "):
        mob = Text(candidate, font=FONT_NAME, font_size=size, color=color, weight=weight)
        try:
            if mob.width > 0.001:
                return mob
        except Exception:  # pragma: no cover
            pass
    mob = Text(text, font=FONT_NAME, font_size=int(size * 2), color=color, weight=weight)
    try:
        if mob.width > 0.001:
            return mob.scale(0.5)
    except Exception:  # pragma: no cover
        pass
    print(f"[warn] متن رندر نشد: {{text!r}}")
    return Text(text, font="DejaVu Sans", font_size=size, color=color)


def fit(mob, width: float = 11.4):
    try:
        if mob.width > width:
            mob.scale_to_fit_width(width)
    except Exception as exc:  # pragma: no cover
        print(f"[warn] تنظیم عرض ناموفق: {{exc}}")
    return mob


def card(width: float, height: float, color: str = CREAM, opacity: float = 0.95,
         stroke: str | None = None, radius: float = 0.22) -> RoundedRectangle:
    return RoundedRectangle(
        corner_radius=radius, width=width, height=height,
        stroke_width=2.4 if stroke else 0,
        stroke_color=stroke or color, fill_color=color, fill_opacity=opacity,
    )


class {cls}(Scene):
    """حدود چهل ثانیه: از خواندن سؤال تا جواب، با قدم‌های نوشتاری و کارت جواب."""

    def setup(self) -> None:
        register_vazirmatn()
        self.clock = 0.0
        self.watermark_ready = False

    # ---------------------------------------------------------------- ابزارها

    def tempo(self) -> float:
        progress = min(1.0, max(0.0, self.clock / TOTAL))
        return 0.95 - 0.35 * progress

    def anim(self, *anims, run_time: float = 1.0, rate_func=None, **kwargs):
        rt = max(0.16, run_time * self.tempo() * SPEED)
        kw = dict(kwargs)
        kw["rate_func"] = ramp if rate_func is None else rate_func
        self.play(*anims, run_time=rt, **kw)
        self.clock += rt

    def wait_to(self, moment: float) -> None:
        remaining = moment - self.clock
        if remaining > 1e-3:
            self.wait(remaining)
        self.clock = max(self.clock, moment)

    def add_grid(self) -> None:
        """شبکهٔ نقطه‌ای کم‌رنگ؛ عمق می‌دهد و کارت‌ها روی آن می‌نشینند."""
        step = 0.62
        dots = VGroup()
        y = -FRAME_H / 2 + step / 2
        while y < FRAME_H / 2:
            x = -FRAME_W / 2 + step / 2
            while x < FRAME_W / 2:
                dots.add(Dot(np.array([x, y, 0.0]), radius=0.012, color=INK, fill_opacity=0.10))
                x += step
            y += step
        dots.set_z_index(-5)
        self.add(dots)

    def progress(self, index: int) -> None:
        """نوار باریک پیشرفت در پایین صفحه: از کدام صحنه تا کدام."""
        if getattr(self, "_progress", None) is None:
            track = RoundedRectangle(corner_radius=0.03, width=7.4, height=0.055,
                                     stroke_width=0, fill_color=INK, fill_opacity=0.10)
            track.move_to(np.array([0.0, -FRAME_H / 2 + 0.16, 0.0]))
            track.set_z_index(12)
            self.add(track)
            self._progress = track
            self._progress_bar = RoundedRectangle(corner_radius=0.03, width=0.001, height=0.055,
                                                  stroke_width=0, fill_color=GOLD)
            self._progress_bar.move_to(np.array([-3.7, -FRAME_H / 2 + 0.16, 0.0]))
            self._progress_bar.set_z_index(13)
            self.add(self._progress_bar)
        target = 7.4 * max(1, index) / 6
        bar = self._progress_bar
        bar.set_width(max(0.06, target))
        bar.move_to(np.array([-3.7 + target / 2, -FRAME_H / 2 + 0.16, 0.0]))

    def add_watermark(self) -> None:
        if self.watermark_ready:
            return
        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        pieces = Group()
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))
            logo.scale_to_fit_height(0.44)
            pieces.add(logo)
        name = fit(fa_text("آموزش ریاضی", size=26, color=INK, weight="BOLD"), 4.0)
        name.scale(0.62)
        url = Text(
            "raminsangsefidi89-debug.github.io/math-teach-skill",
            font=FONT_NAME,
            font_size=20,
            color=TEAL,
        ).scale(0.55)
        chip = RoundedRectangle(
            corner_radius=0.12, width=4.4, height=0.78,
            stroke_width=0, fill_color=CREAM, fill_opacity=0.86,
        )
        pieces.add(chip, name, url)
        texts = VGroup(name, url)
        texts.arrange(DOWN, buff=0.06, aligned_edge=LEFT)
        place(texts, chip.get_center())
        pieces.move_to(np.array([-FRAME_W / 2 + 2.5, -FRAME_H / 2 + 0.62, 0.0]))
        pieces.set_z_index(20)
        self.add(pieces)
        self.watermark = pieces
        self.watermark_ready = True

    def caption(self, text: str, size: int = 32) -> VGroup:
        label = fit(fa_text(text, size=size, color=INK, weight="BOLD"), 7.6)
        caption = VGroup(label).move_to(np.array([1.55, -3.42, 0.0]))
        caption.set_z_index(15)
        return caption

    def show_caption(self, text: str, previous: VGroup | None = None, size: int = 32) -> VGroup:
        new = self.caption(text, size=size)
        new.set_opacity(0)
        self.add(new)
        anims = [new.animate.set_opacity(1)]
        if previous is not None:
            anims.append(FadeOut(previous, shift=UP * 0.2))
        self.anim(*anims, run_time=0.5)
        if previous is not None:
            self.remove(previous)
        return new

    def heading(self, text: str, size: int = 40, y: float = 3.1) -> Text:
        head = fit(fa_text(text, size=size, color=INK, weight="BOLD"), 10.6)
        head.move_to(np.array([0.0, y, 0.0]))
        self.anim(FadeIn(head, shift=DOWN * 0.2), run_time=0.6)
        return head

    def tex(self, latex: str, size: int = 52, color: str = INK, width: float = 9.4) -> MathTex:
        mob = MathTex(latex, font_size=size, color=color)
        fit(mob, width)
        return mob

    def carded(self, mob, stroke: str = TEAL, pad_w: float = 1.1, pad_h: float = 0.62):
        shadow = card(mob.width + pad_w, mob.height + pad_h, DARK, 0.07, None)
        shadow.move_to(mob.get_center() + np.array([0.07, -0.09, 0.0]))
        shadow.set_z_index(-2)
        box = card(mob.width + pad_w, mob.height + pad_h, CREAM, 0.96, stroke)
        box.move_to(mob.get_center())
        self.anim(FadeIn(shadow), Create(box), run_time=0.5)
        self.anim(Write(mob), run_time=0.85)
        underline = Line(
            box.get_left() + RIGHT * 0.28, box.get_right() + LEFT * 0.28, color=GOLD, stroke_width=2.5
        )
        underline.move_to(np.array([box.get_center()[0], box.get_bottom()[1] + 0.10, 0.0]))
        self.anim(GrowFromCenter(underline), run_time=0.45)
        return VGroup(box, mob)

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self) -> Group:
        self.add_grid()
        self.add_watermark()
        self.progress(1)
        badge = fit(fa_text("{badge}", size=29, color=SIENNA, weight="BOLD"), 10.6)
        badge.move_to(np.array([0.0, 2.2, 0.0]))
        title = fit(fa_text("{title}", size=60, color=INK, weight="BOLD"), 11.0)
        title.next_to(badge, DOWN, buff=0.45)
        question = fit(fa_text("{question}", size=31, color=TEAL), 10.4)
        question.next_to(title, DOWN, buff=0.5)
        rule = Line(LEFT * 3.2, RIGHT * 3.2, color=GOLD, stroke_width=5)
        rule.next_to(question, DOWN, buff=0.45)
        group = VGroup(badge, title, question, rule)

        self.anim(FadeIn(badge, shift=DOWN * 0.25), run_time=0.7)
        self.anim(FadeIn(title, shift=DOWN * 0.35), run_time=0.9)
        self.anim(FadeIn(question, shift=UP * 0.2), run_time=0.8)
        self.anim(Create(rule), run_time=0.6)
        caption = self.show_caption("{caption1}")
        self.wait_to(SEG[0][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous: Group) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)
        self.progress(2)
        head = self.heading("{idea_title}")

        lines = VGroup()
        for text, size in ({idea_lines}):
            line = fit(fa_text(text, size=size, color=INK), 10.4)
            lines.add(line)
        lines.arrange(DOWN, buff=0.55, aligned_edge=RIGHT)
        lines.move_to(np.array([0.0, 0.55, 0.0]))
        for line in lines:
            self.anim(FadeIn(line, shift=UP * 0.15), run_time=0.45)

        formula = self.tex(r"{idea_math}", size=54, color=TEAL, width=8.2)
        formula.move_to(np.array([0.0, -1.45, 0.0]))
        boxed = self.carded(formula, TEAL)

        caption = self.show_caption("{caption2}")
        self.wait_to(SEG[1][1])
        return VGroup(head, lines, boxed, caption)

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)
        self.progress(3)
        head = self.heading("{step1_title}")

        label = fit(fa_text("{step1_label}", size=30, color=SIENNA, weight="BOLD"), 10.2)
        label.move_to(np.array([0.0, 1.55, 0.0]))
        self.anim(FadeIn(label, shift=DOWN * 0.15), run_time=0.45)

        first = self.tex(r"{step1_math}", size=60, color=INK, width=10.0)
        first.move_to(np.array([0.0, 0.15, 0.0]))
        boxed = self.carded(first, TEAL)

        note = fit(fa_text("{step1_note}", size=27, color=TEAL), 10.2)
        note.move_to(np.array([0.0, -1.5, 0.0]))
        self.anim(FadeIn(note, shift=UP * 0.12), run_time=0.45)

        caption = self.show_caption("{caption3}")
        self.wait_to(SEG[2][1])
        return VGroup(head, label, boxed, note, caption)

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)
        self.progress(4)
        head = self.heading("{step2_title}")

        label = fit(fa_text("{step2_label}", size=30, color=SIENNA, weight="BOLD"), 10.2)
        label.move_to(np.array([0.0, 1.55, 0.0]))
        self.anim(FadeIn(label, shift=DOWN * 0.15), run_time=0.45)

        second = self.tex(r"{step2_math}", size=58, color=INK, width=10.2)
        second.move_to(np.array([0.0, 0.2, 0.0]))
        self.anim(Write(second), run_time=1.0)

        note = fit(fa_text("{step2_note}", size=27, color=TEAL), 10.2)
        note.move_to(np.array([0.0, -1.55, 0.0]))
        self.anim(FadeIn(note, shift=UP * 0.12), run_time=0.45)

        caption = self.show_caption("{caption4}")
        self.wait_to(SEG[3][1])
        return VGroup(head, label, second, note, caption)

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)
        self.progress(5)
        head = self.heading("{answer_title}", y=3.15)

        answer = fit(fa_text("{answer}", size=44, color=CREAM, weight="BOLD"), 9.4)
        answer_box = card(answer.width + 1.2, answer.height + 0.75, TEAL, 0.96)
        answer_box.move_to(np.array([0.0, 0.9, 0.0]))
        answer.move_to(answer_box.get_center())
        self.anim(GrowFromCenter(answer_box), run_time=0.6)
        self.anim(FadeIn(answer, shift=UP * 0.15), run_time=0.6)
        self.anim(answer_box.animate.scale(1.04), run_time=0.3)
        self.anim(answer_box.animate.scale(1 / 1.04), run_time=0.3)
        ring = answer_box.copy().set_fill_opacity(0).set_stroke(GOLD, 3)
        self.anim(Create(ring), run_time=0.4)
        self.anim(ring.animate.scale(1.12).set_stroke_opacity(0), run_time=0.7)

        check = self.tex(r"{check_math}", size=46, color=SIENNA, width=9.6)
        check.move_to(np.array([0.0, -1.2, 0.0]))
        self.anim(Write(check), run_time=0.9)

        caption = self.show_caption("{caption5}")
        self.wait_to(SEG[4][1])
        return VGroup(head, answer_box, answer, check, caption)

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous: VGroup) -> None:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)
        self.progress(6)
        head = self.heading("{general_title}", y=3.3)

        formula = self.tex(r"{general_math}", size=54, color=INK, width=7.6)
        formula.move_to(np.array([0.0, 1.95, 0.0]))
        boxed = self.carded(formula, TEAL)

        warnings = VGroup()
        for text, color in ({warnings}):
            warnings.add(fa_text(text, size=27, color=color))
        warnings.arrange(DOWN, buff=0.3, aligned_edge=RIGHT)
        warnings.move_to(np.array([0.0, -1.25, 0.0]))
        self.anim(LaggedStart(*[FadeIn(w, shift=UP * 0.12) for w in warnings], lag_ratio=0.28),
                  run_time=0.9)

        caption = self.show_caption("{caption6}")
        self.wait_to(SEG[5][1])
'''

LESSONS: dict[str, dict] = {
    "hesaban1-final-roots-sum": {
        "cls": "RootsSum",
        "title": "مجموع ریشه‌های معادلهٔ درجه دوم",
        "question_doc": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۱-الف):\nآیا مجموع ریشه‌های معادلهٔ 4x² − 3x − 7 = 0 برابر −4/3 است؟",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۱-الف",
        "question": "آیا مجموع ریشه‌های معادلهٔ 4x² − 3x − 7 = 0 برابر منهای چهار سوم است؟",
        "caption1": "برای پاسخ، لازم نیست معادله را حل کنیم.",
        "idea_title": "فرمول ویتا",
        "idea_lines": [("در ax² + bx + c = 0 با a ≠ 0:", 30), ("مجموع ریشه‌ها و حاصل‌ضربشان از ضرایب می‌آید.", 28)],
        "idea_math": r"S = -\\frac{b}{a} \\;,\\quad P = \\frac{c}{a}",
        "caption2": "دو فرمول کوتاه جای حل کامل معادله را می‌گیرند.",
        "step1_title": "اول ضرایب را بشناسیم",
        "step1_label": "a و b و c را جدا می‌نویسیم",
        "step1_math": r"a = 4 \\;,\\; b = -3 \\;,\\; c = -7",
        "step1_note": "علامت‌ها را با خودشان بردار: b منفی است.",
        "caption3": "b منفی است؛ همین‌جا بیشترین اشتباه رخ می‌دهد.",
        "step2_title": "حالا فرمول را جای‌گذاری کنیم",
        "step2_label": "مجموع ریشه‌ها",
        "step2_math": r"S = -\\frac{-3}{4} = \\frac{3}{4}",
        "step2_note": "منفی در منفی، مثبت می‌شود: ۳/۴",
        "caption4": "پس مجموع ریشه‌ها ۳/۴ است، نه −۴/۳.",
        "answer_title": "پس گزارهٔ آزمون…",
        "answer": "گزاره نادرست است؛ مجموع ریشه‌ها سه چهارم است",
        "check_math": r"P = \\frac{-7}{4} = -\\frac{7}{4}",
        "caption5": "حاصل‌ضرب ریشه‌ها هم −۷/۴ است.",
        "general_title": "همان جواب، این‌بار با حل کامل",
        "general_math": r"\\Delta = 9 + 112 = 121 \\Rightarrow x = \\frac{7}{4},\\, -1",
        "warnings": [
            ("اشتباه رایج: گذاشتن S = b/a به‌جای −b/a", RED),
            ("پیش از جای‌گذاری، a و b و c را با علامت بنویس.", SIENNA),
            ("جمع ریشه‌ها را با حل کامل هم چک کردیم: ۷/۴ منهای ۱ می‌شود ۳/۴.", TEAL),
        ],
        "caption6": "جواب نهایی: گزاره نادرست است — S = ۳/۴",
        "narration": [
            "این سؤال از امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه، سؤال یک الف؛ می‌پرسد آیا مجموع ریشه‌های معادلهٔ چهار ایکس مربع منهای سه ایکس منهای هفت، برابر منهای چهار سوم است.",
            "برای این سؤال لازم نیست معادله را حل کنیم؛ در معادلهٔ درجه دوم، مجموع ریشه‌ها از منهای بی روی ای می‌آید و حاصل‌ضربشان از سی روی ای.",
            "اول ضرایب را با علامت می‌نویسیم: ای چهار، بی منهای سه، سی منهای هفت.",
            "پس مجموع ریشه‌ها می‌شود منهای منهای سه تقسیم بر چهار، یعنی سه چهارم؛ و حاصل‌ضرب می‌شود منهای هفت چهارم.",
            "پس گزارهٔ آزمون نادرست است؛ جواب درست سه چهارم است، نه منهای چهار سوم.",
            "با حل کامل هم چک می‌کنیم: دلتا صد و بیست و یک است، ریشه‌ها هفت چهارم و منهای یک، و جمعشان همان سه چهارم می‌شود.",
        ],
    },
    "hesaban1-final-quadratic-delta": {
        "cls": "QuadraticDelta",
        "title": "حل معادلهٔ درجه دوم با دلتا",
        "question_doc": "بر پایهٔ همان معادلهٔ سؤال ۱ آزمون نهایی خرداد ۱۴۰۳:\nریشه‌های 4x² − 3x − 7 = 0 را با فرمول حل پیدا کنید.",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۱-الف",
        "question": "ریشه‌های معادلهٔ 4x² − 3x − 7 = 0 کدام‌اند؟",
        "caption1": "همان معادله؛ این‌بار ریشه‌ها را می‌خواهیم.",
        "idea_title": "دلتا، کلید معادلهٔ درجه دوم",
        "idea_lines": [("دلتا را حساب می‌کنیم تا تعداد ریشه‌ها روشن شود.", 29), ("اگر دلتا مثبت باشد، دو ریشهٔ حقیقی متمایز داریم.", 27)],
        "idea_math": r"\\Delta = b^{2} - 4ac",
        "caption2": "علامت دلتا می‌گوید چند ریشه انتظار داشته باشیم.",
        "step1_title": "دلتا را حساب کنیم",
        "step1_label": "جای‌گذاری در فرمول دلتا",
        "step1_math": r"\\Delta = (-3)^{2} - 4(4)(-7) = 9 + 112 = 121",
        "step1_note": "دو تا منفی، مثبت می‌شود: ۴ × ۴ × ۷ = ۱۱۲",
        "caption3": "دلتا مثبت است؛ پس دو ریشهٔ حقیقی داریم.",
        "step2_title": "ریشه‌ها با فرمول حل",
        "step2_label": "ریشهٔ دلتا ۱۱ است",
        "step2_math": r"x = \\frac{-b \\pm \\sqrt{\\Delta}}{2a} = \\frac{3 \\pm 11}{8}",
        "step2_note": "پس ریشه‌ها ۷/۴ و −۱ هستند.",
        "caption4": "دو ریشه: هفت چهارم و منهای یک.",
        "answer_title": "جواب سؤال",
        "answer": "ریشه‌ها: ۷/۴ و −۱",
        "check_math": r"\\frac{7}{4} - 1 = \\frac{3}{4} \\;,\\; \\frac{7}{4} \\times (-1) = -\\frac{7}{4}",
        "caption5": "جمع و ضربشان همان فرمول ویتا را تأیید می‌کند.",
        "general_title": "فرمول کامل و دو اشتباه رایج",
        "general_math": r"x = \\frac{-b \\pm \\sqrt{b^{2}-4ac}}{2a}",
        "warnings": [
            ("اشتباه رایج: فراموش‌کردن منفیِ b در صورت کسر", RED),
            ("زیر رادیکال، دلتا می‌آید نه خودِ معادله.", SIENNA),
            ("اگر دلتا منفی شود، معادله در اعداد حقیقی ریشه ندارد.", TEAL),
        ],
        "caption6": "جواب نهایی: ۷/۴ و −۱",
        "narration": [
            "این هم همان معادلهٔ سؤال یک آزمون نهایی حسابان یک، خرداد هزار و چهارصد و سه است؛ این‌بار می‌خواهیم ریشه‌های چهار ایکس مربع منهای سه ایکس منهای هفت را پیدا کنیم.",
            "کلید حل معادلهٔ درجه دوم، دلتاست: بی مربع منهای چهار ای سی؛ علامت دلتا می‌گوید چند ریشهٔ حقیقی داریم.",
            "دلتا را حساب می‌کنیم: منهای سه به توان دو می‌شود نه، منهای چهار ضربدر چهار ضربدر منهای هفت می‌شود صد و دوازده، جمعشان صد و بیست و یک.",
            "ریشهٔ صد و بیست و یک یازده است؛ پس ایکس می‌شود منهای بی به‌علاوه یا منهای رادیکال دلتا، تقسیم بر دو ای، یعنی سه به‌علاوه یا منهای یازده تقسیم بر هشت.",
            "پس دو ریشه داریم: هفت چهارم و منهای یک.",
            "با فرمول ویتا هم چک می‌کنیم: جمعشان سه چهارم است و ضربشان منهای هفت چهارم؛ دقیقاً همان چیزی که ضرایب می‌گفتند.",
        ],
    },
    "hesaban1-final-radical": {
        "cls": "RadicalSolve",
        "title": "حل معادلهٔ گنگ",
        "question_doc": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۵):\nمعادلهٔ √(x+1) = x − 5 را حل کنید.",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۵",
        "question": "معادلهٔ √(x+1) = x − 5 را حل کنید.",
        "caption1": "رادیکال تنهاست؛ می‌توانیم دو طرف را به توان دو برسانیم.",
        "idea_title": "به توان دو رساندن، با یک شرط",
        "idea_lines": [("توان دو ممکن است جواب اضافی بسازد.", 29), ("پس هر جواب را در معادلهٔ اصلی امتحان می‌کنیم.", 27)],
        "idea_math": r"\\sqrt{x+1} = x - 5 \\;\\Rightarrow\\; x \\ge 5",
        "caption2": "سمت راست رادیکال مثبت است؛ پس x − 5 باید مثبت باشد.",
        "step1_title": "دو طرف را به توان دو برسانیم",
        "step1_label": "بسط سمت راست",
        "step1_math": r"x + 1 = (x-5)^{2} = x^{2} - 10x + 25",
        "step1_note": "معادلهٔ درجه دوم به دست می‌آید.",
        "caption3": "حالا یک معادلهٔ درجه دوم داریم.",
        "step2_title": "حل معادلهٔ درجه دوم",
        "step2_label": "همه را یک طرف بیاوریم",
        "step2_math": r"x^{2} - 11x + 24 = 0 \\Rightarrow x = 8 \\;\\text{یا}\\; x = 3",
        "step2_note": "دو جواب ظاهری: ۸ و ۳",
        "caption4": "اما هر جواب ظاهری، جواب معادله نیست.",
        "answer_title": "بررسی در معادلهٔ اصلی",
        "answer": "جواب اصلی فقط x = ۸ است",
        "check_math": r"x=3:\\; \\sqrt{4}=2 \\ne -2 \\quad x=8:\\; \\sqrt{9}=3",
        "caption5": "برای x = ۳، سمت راست منفی می‌شود؛ رد است.",
        "general_title": "قاعدهٔ طلایی معادلات گنگ",
        "general_math": r"\\sqrt{A} = B \\Rightarrow B \\ge 0 \\;,\\; A = B^{2}",
        "warnings": [
            ("اشتباه رایج: ننوشتن شرط B ≥ ۰ و پذیرفتن هر دو ریشه", RED),
            ("توان دو، معادله را عوض می‌کند؛ بررسی در معادلهٔ اصلی اجباری است.", SIENNA),
            ("x = ۳ سمت راست را منفی می‌کند، پس جواب خارجی است.", TEAL),
        ],
        "caption6": "جواب نهایی: x = ۸",
        "narration": [
            "این سؤال از امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه، سؤال پنج؛ می‌خواهد معادلهٔ رادیکال ایکس به‌علاوهٔ یک مساوی ایکس منهای پنج را حل کنیم.",
            "رادیکال تنها یک طرف است، پس می‌توانیم دو طرف را به توان دو برسانیم؛ ولی یادمان باشد توان دو ممکن است جواب اضافی بسازد.",
            "دو طرف را به توان دو می‌رسانیم: ایکس به‌علاوهٔ یک مساوی ایکس منهای پنج به توان دو، یعنی ایکس مربع منهای ده ایکس به‌علاوهٔ بیست و پنج.",
            "همه را یک طرف می‌آوریم: ایکس مربع منهای یازده ایکس به‌علاوهٔ بیست و چهار مساوی صفر، که ریشه‌هایش هشت و سه است.",
            "حالا هر دو جواب را در معادلهٔ اصلی امتحان می‌کنیم: برای سه، رادیکال چهار می‌شود دو، ولی سمت راست منهای دو است؛ پس سه جواب خارجی است.",
            "برای هشت، رادیکال نه می‌شود سه و سمت راست هم سه است؛ پس فقط ایکس مساوی هشت جواب معادله است.",
        ],
    },
    "hesaban1-final-abs-relation": {
        "cls": "AbsRelation",
        "title": "قدرمطلق و نمودار آن",
        "question_doc": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۱-ب):\nدر معادلهٔ |y| = x + 1، آیا y تابعی از x است؟",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۱-ب",
        "question": "در معادلهٔ |y| = x + 1، آیا y تابعی از x است؟",
        "caption1": "تابعبودن یعنی هر x حداکثر یک y داشته باشد.",
        "idea_title": "قدرمطلق، دو مقدار می‌سازد",
        "idea_lines": [("برای x = ۳ داریم |y| = ۴.", 30), ("پس y می‌تواند ۴ یا −۴ باشد؛ دو مقدار.", 28)],
        "idea_math": r"|y| = 4 \\Rightarrow y = 4 \\;\\text{یا}\\; y = -4",
        "caption2": "دو مقدار y برای یک x: پس رابطه تابع نیست.",
        "step1_title": "دامنهٔ رابطه",
        "step1_label": "قدرمطلق همیشه نامنفی است",
        "step1_math": r"x + 1 \\ge 0 \\Rightarrow x \\ge -1",
        "step1_note": "برای x کوچک‌تر از −۱، معادله جواب ندارد.",
        "caption3": "دامنهٔ رابطه از ۱− شروع می‌شود.",
        "step2_title": "پس y تابع x نیست",
        "step2_label": "یک x، دو y",
        "step2_math": r"(3, 4) \\;,\\; (3, -4)",
        "step2_note": "دو نقطه با ایکس یکسان؛ خلاف تعریف تابع.",
        "caption4": "همین یک مثال برای رد تابع‌بودن کافی است.",
        "answer_title": "جواب آزمون",
        "answer": "گزاره درست است: y تابعی از x نیست",
        "check_math": r"|y| = x + 1 \\Rightarrow y = \\pm (x+1)",
        "caption5": "نمودارش دو نیم‌خط است، نه یک تابع.",
        "general_title": "چطور تشخیص بدهیم؟",
        "general_math": r"y = \\pm f(x) \\Rightarrow \\text{تابع نیست}",
        "warnings": [
            ("اشتباه رایج: گرفتن ریشهٔ دوم و گفتن y = x + 1", RED),
            ("قدرمطلق دو جواب دارد؛ علامت ± را دور نریز.", SIENNA),
            ("در امتحان، یک مثال عددی ساده سؤال را تمام می‌کند.", TEAL),
        ],
        "caption6": "جواب نهایی: تابع نیست",
        "narration": [
            "این سؤال از امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه، سؤال یک ب؛ می‌پرسد در معادلهٔ قدرمطلق وای مساوی ایکس به‌علاوهٔ یک، آیا وای تابعی از ایکس است.",
            "یادمان باشد تابع یعنی هر ایکس فقط یک وای داشته باشد؛ قدرمطلق اما دو مقدار می‌سازد.",
            "برای مثال ایکس را سه بگیریم: قدرمطلق وای می‌شود چهار، پس وای می‌تواند چهار باشد یا منهای چهار.",
            "یک ایکس، دو وای؛ پس این رابطه تابع نیست و گزارهٔ آزمون درست است.",
            "دامنهٔ رابطه هم از منهای یک شروع می‌شود، چون سمت راست قدرمطلق نمی‌تواند منفی باشد.",
            "در امتحان همین مثال عددی برای رد تابع‌بودن کافی است؛ نمودار آن هم دو نیم‌خط است، نه یک تابع.",
        ],
    },
    "hesaban1-final-point-line": {
        "cls": "PointLine",
        "title": "فاصلهٔ نقطه از خط",
        "question_doc": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۶):\nفاصلهٔ نقطهٔ A(−2,4) از خط 4x − 3y + 12 = 0 را با فرمول حساب کنید.",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۶",
        "question": "فاصلهٔ A(−2,4) از خط 4x − 3y + 12 = 0 چند است؟",
        "caption1": "فاصله، همیشه عمود بر خط اندازه گرفته می‌شود.",
        "idea_title": "فرمول فاصلهٔ نقطه از خط",
        "idea_lines": [("کافی است مختصات نقطه را در معادلهٔ خط بگذاریم.", 28), ("و بر ریشهٔ مجموع مربع‌های ضرایب تقسیم کنیم.", 27)],
        "idea_math": r"d = \\frac{|ax_0 + by_0 + c|}{\\sqrt{a^{2}+b^{2}}}",
        "caption2": "قدرمطلق صورت، فاصله را نامنفی نگه می‌دارد.",
        "step1_title": "مخرج را حساب کنیم",
        "step1_label": "ریشهٔ مجموع مربع‌ها",
        "step1_math": r"\\sqrt{4^{2} + (-3)^{2}} = \\sqrt{25} = 5",
        "step1_note": "مثلث ۳ و ۴ و ۵؛ مخرج همیشه مثبت است.",
        "caption3": "مخرج ۵ می‌شود.",
        "step2_title": "صورت را حساب کنیم",
        "step2_label": "مختصات A در معادلهٔ خط",
        "step2_math": r"|4(-2) - 3(4) + 12| = |-8 - 12 + 12| = 8",
        "step2_note": "دقت کن: منهای سه ضربدر چهار، منهای دوازده است.",
        "caption4": "صورت کسر ۸ می‌شود.",
        "answer_title": "تقسیم و جواب",
        "answer": "فاصله = ۸/۵ = ۱٫۶",
        "check_math": r"d = \\frac{8}{5} = 1{,}6",
        "caption5": "فاصله ۱٫۶ واحد است؛ عددی مثبت.",
        "general_title": "فرمول و دو اشتباه رایج",
        "general_math": r"d = \\frac{|ax_0+by_0+c|}{\\sqrt{a^{2}+b^{2}}}",
        "warnings": [
            ("اشتباه رایج: جا انداختن قدرمطلق و گرفتن فاصلهٔ منفی", RED),
            ("c را هم در صورت اضافه کن؛ ۱۲ را فراموش نکن.", SIENNA),
            ("مخرج ریشهٔ a² + b² است، نه a + b.", TEAL),
        ],
        "caption6": "جواب نهایی: ۸/۵ = ۱٫۶",
        "narration": [
            "این سؤال از امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه، سؤال شش؛ فاصلهٔ نقطهٔ ای منهای دو و چهار، از خط چهار ایکس منهای سه وای به‌علاوهٔ دوازده مساوی صفر.",
            "فرمول فاصلهٔ نقطه از خط می‌گوید مختصات نقطه را در معادلهٔ خط بگذار، قدرمطلق بگیر، و بر ریشهٔ مجموع مربع‌های ضرایب تقسیم کن.",
            "مخرج می‌شود ریشهٔ چهار مربع به‌علاوهٔ منهای سه مربع، یعنی ریشهٔ بیست و پنج، که پنج است.",
            "صورت را حساب می‌کنیم: چهار ضربدر منهای دو می‌شود منهای هشت، منهای سه ضربدر چهار می‌شود منهای دوازده، به‌علاوهٔ دوازده؛ قدرمطلقش هشت است.",
            "پس فاصله می‌شود هشت پنجم، یعنی یک و شش دهم.",
            "دو اشتباه رایج: جا انداختن قدرمطلق، و فراموش‌کردن عدد دوازده در صورت کسر.",
        ],
    },
    "hesaban1-final-abs-distance": {
        "cls": "AbsDistance",
        "title": "قدرمطلق به‌معنای فاصله",
        "question_doc": "سؤال امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳، سؤال ۲-الف):\nنمایش عبارت «فاصلهٔ بین x و ۳ برابر ۷ است» با نماد قدرمطلق، و حل آن.",
        "badge": "امتحان نهایی حسابان ۱ — خرداد ۱۴۰۳، سؤال ۲-الف",
        "question": "«فاصلهٔ بین x و ۳ برابر ۷ است» را با قدرمطلق بنویس و حل کن.",
        "caption1": "قدرمطلق یعنی فاصله؛ علامتش هم همین را می‌گوید.",
        "idea_title": "فاصله، دو طرف دارد",
        "idea_lines": [("فاصلهٔ x از ۳ برابر ۷ است.", 29), ("پس x یا ۷ واحد راست‌تر است یا ۷ واحد چپ‌تر.", 27)],
        "idea_math": r"|x - 3| = 7",
        "caption2": "همین یک خط، کل صورت سؤال است.",
        "step1_title": "دو حالت را بنویسیم",
        "step1_label": "قدرمطلق را باز می‌کنیم",
        "step1_math": r"x - 3 = 7 \\quad\\text{یا}\\quad x - 3 = -7",
        "step1_note": "چون فاصله می‌تواند از هر دو طرف باشد.",
        "caption3": "دو معادلهٔ سادهٔ خطی.",
        "step2_title": "حل هر حالت",
        "step2_label": "۳ را به طرف دیگر می‌بریم",
        "step2_math": r"x = 10 \\quad\\text{یا}\\quad x = -4",
        "step2_note": "دو جواب: ۱۰ و −۴",
        "caption4": "هر دو جواب درست‌اند؛ فاصله هر دو از ۳ می‌شود ۷.",
        "answer_title": "جواب سؤال",
        "answer": "|x − 3| = ۷ با جواب‌های ۱۰ و −۴",
        "check_math": r"|10-3| = 7 \\;,\\; |-4-3| = 7",
        "caption5": "بررسی هر دو جواب، در یک خط.",
        "general_title": "الگوی کلی",
        "general_math": r"|x - a| = b \\Rightarrow x = a \\pm b",
        "warnings": [
            ("اشتباه رایج: نوشتن |x| − |3| و از دست دادن جواب دوم", RED),
            ("فاصله همیشه مثبت است؛ b منفی جواب ندارد.", SIENNA),
            ("روی محور اعداد، دو نقطه به یک اندازه از ۳ دورند.", TEAL),
        ],
        "caption6": "جواب نهایی: x = ۱۰ و x = −۴",
        "narration": [
            "این سؤال از امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه، سؤال دو الف؛ می‌خواهد عبارت «فاصلهٔ بین ایکس و سه برابر هفت است» را با نماد قدرمطلق بنویسیم.",
            "قدرمطلق همان فاصله است: قدرمطلق ایکس منهای سه، فاصلهٔ ایکس از سه را نشان می‌دهد؛ پس می‌نویسیم قدرمطلق ایکس منهای سه مساوی هفت.",
            "این معادله دو حالت دارد: ایکس منهای سه مساوی هفت، یا ایکس منهای سه مساوی منهای هفت.",
            "حالت اول می‌دهد ایکس مساوی ده، و حالت دوم می‌دهد ایکس مساوی منهای چهار.",
            "هر دو جواب را چک می‌کنیم: فاصلهٔ ده از سه هفت است و فاصلهٔ منهای چهار از سه هم هفت است.",
            "الگوی کلی هم همین است: قدرمطلق ایکس منهای ای مساوی بی، دو جواب دارد: ای به‌علاوهٔ بی و ای منهای بی.",
        ],
    },

    "hesaban1-final-abs-inequality": {
        "cls": "AbsInequality",
        "title": "نامعادلهٔ قدرمطلق",
        "question_doc": "تمرین هم‌خانوادهٔ سؤال ۲-الف امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳):\nنامعادلهٔ |x − 3| < 7 را حل کنید و جواب را روی محور نشان دهید.",
        "badge": "تمرین هم‌خانوادهٔ سؤال نهایی — خرداد ۱۴۰۳، سؤال ۲-الف",
        "question": "نامعادلهٔ |x − 3| < 7 را حل کنید.",
        "caption1": "این‌بار به‌جای مساوی، «کمتر از» داریم.",
        "idea_title": "فاصلهٔ کمتر از ۷",
        "idea_lines": [("قدرمطلق کمتر از ۷ یعنی فاصله کمتر از ۷.", 28), ("پس x بین دو عدد قرار می‌گیرد، نه روی دو نقطه.", 27)],
        "idea_math": r"|A| < b \iff -b < A < b",
        "caption2": "قدرمطلق کوچک‌تر، به یک بازه تبدیل می‌شود.",
        "step1_title": "کران بالا",
        "step1_label": "حالت مثبت",
        "step1_math": r"x - 3 < 7 \Rightarrow x < 10",
        "step1_note": "بزرگ‌ترین حد از سمت راست ۱۰ است.",
        "caption3": "یک سر بازه، ۱۰ است.",
        "step2_title": "کران پایین",
        "step2_label": "حالت منفی",
        "step2_math": r"x - 3 > -7 \Rightarrow x > -4",
        "step2_note": "توجه: علامت نامعادله با منفی برمی‌گردد.",
        "caption4": "سر دیگر بازه، −۴ است.",
        "answer_title": "جواب نامعادله",
        "answer": "−۴ < x < ۱۰",
        "check_math": r"x = 0:\; |0-3| = 3 < 7 \;\checkmark",
        "caption5": "هر عددی بین −۴ و ۱۰ جواب است؛ مثلاً صفر.",
        "general_title": "دو الگوی قدرمطلق",
        "general_math": r"|A| < b \Rightarrow -b < A < b",
        "warnings": [
            ("اشتباه رایج: نوشتن x < ۱۰ یا x < −۴ به‌جای «و»", RED),
            ("اگر نماد ≤ باشد، بازه دو طرف بسته می‌شود.", SIENNA),
            ("قدرمطلق بزرگ‌تر از b، برعکس، دو بازهٔ جدا می‌دهد.", TEAL),
        ],
        "caption6": "جواب نهایی: −۴ < x < ۱۰",
        "narration": [
            "این مسئله تمرین هم‌خانوادهٔ سؤال دو الف امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه؛ این‌بار به‌جای مساوی، نامعادلهٔ قدرمطلق ایکس منهای سه کوچک‌تر از هفت را حل می‌کنیم.",
            "قدرمطلق کوچک‌تر از هفت یعنی فاصلهٔ ایکس از سه کمتر از هفت است؛ پس جواب یک بازه است، نه دو نقطه.",
            "قاعده می‌گوید قدرمطلق ای کوچک‌تر از بی، معادل است با منهای بی کوچک‌تر از ای و ای کوچک‌تر از بی.",
            "کران بالا: ایکس منهای سه کوچک‌تر از هفت، پس ایکس کوچک‌تر از ده.",
            "کران پایین: ایکس منهای سه بزرگ‌تر از منهای هفت، پس ایکس بزرگ‌تر از منهای چهار؛ دقت کن علامت با منفی برمی‌گردد.",
            "جواب نهایی بازهٔ باز منهای چهار تا ده است؛ هر عددی مثل صفر را امتحان کن، فاصله‌اش از سه سه است و کوچک‌تر از هفت.",
        ],
    },
    "hesaban1-final-roots-equation": {
        "cls": "RootsEquation",
        "title": "تشکیل معادله از ریشه‌ها",
        "question_doc": "تمرین وارونِ سؤال ۱-الف امتحان نهایی حسابان ۱ (خرداد ۱۴۰۳):\nمعادلهٔ درجه دومی بنویسید که ریشه‌هایش ۲ و −۳ باشند.",
        "badge": "تمرین وارونِ سؤال نهایی — خرداد ۱۴۰۳، سؤال ۱-الف",
        "question": "معادلهٔ درجه دومی بساز که ریشه‌هایش ۲ و −۳ باشند.",
        "caption1": "همان فرمول ویتا، این‌بار برعکس.",
        "idea_title": "از ریشه به ضریب",
        "idea_lines": [("اول مجموع و حاصل‌ضرب ریشه‌ها را حساب کن.", 28), ("بعد در x² − Sx + P = 0 بگذار.", 27)],
        "idea_math": r"x^{2} - Sx + P = 0",
        "caption2": "دو عدد کافی است تا معادله ساخته شود.",
        "step1_title": "مجموع و حاصل‌ضرب",
        "step1_label": "ریشه‌ها: ۲ و −۳",
        "step1_math": r"S = 2 + (-3) = -1 \;,\; P = 2(-3) = -6",
        "step1_note": "جمع دو عدد با علامت مخالف، منفی می‌شود.",
        "caption3": "S = −۱ و P = −۶",
        "step2_title": "جای‌گذاری در الگو",
        "step2_label": "منفی در منفی مثبت می‌شود",
        "step2_math": r"x^{2} - (-1)x + (-6) = 0",
        "step2_note": "پس معادله می‌شود x² + x − 6 = 0",
        "caption4": "علامت‌ها را با دقت بنویس.",
        "answer_title": "معادلهٔ نهایی",
        "answer": "x² + x − 6 = 0",
        "check_math": r"(x-2)(x+3) = x^{2} + x - 6",
        "caption5": "با تجزیه هم همین معادله به دست می‌آید.",
        "general_title": "الگوی کلی",
        "general_math": r"(x - x_1)(x - x_2) = 0",
        "warnings": [
            ("اشتباه رایج: گذاشتن S با علامت مثبت: x² + Sx + P", RED),
            ("حاصل‌ضرب دو عدد با علامت مخالف، منفی است.", SIENNA),
            ("همیشه با تجزیه یا حل، جواب را چک کن.", TEAL),
        ],
        "caption6": "جواب نهایی: x² + x − 6 = 0",
        "narration": [
            "این یکی تمرین وارونِ سؤال یک الف امتحان نهایی حسابان یک است، خرداد هزار و چهارصد و سه؛ می‌خواهیم معادلهٔ درجه دومی بسازیم که ریشه‌هایش دو و منهای سه باشند.",
            "همان فرمول ویتا، این‌بار برعکس: اگر مجموع و حاصل‌ضرب ریشه‌ها را داشته باشیم، معادله را می‌سازیم.",
            "مجموع ریشه‌ها می‌شود دو به‌علاوهٔ منهای سه، یعنی منهای یک؛ و حاصل‌ضربشان می‌شود منهای شش.",
            "در الگوی ایکس مربع منهای اس ایکس به‌علاوهٔ پی مساوی صفر جای‌گذاری می‌کنیم: منهای منهای یک می‌شود مثبت یک، و پی منهای شش می‌شود منهای شش.",
            "پس معادلهٔ ایکس مربع به‌علاوهٔ ایکس منهای شش مساوی صفر به دست می‌آید.",
            "با تجزیه هم چک می‌کنیم: ایکس منهای دو ضربدر ایکس به‌علاوهٔ سه، همان ایکس مربع به‌علاوهٔ ایکس منهای شش می‌شود.",
        ],
    },
}


BUILD_NARRATION_TMPL = '''NARRATION: list[tuple[str, str, float | None]] = [
{lines}]'''


def tex_clean(value: str) -> str:
    """بک‌اسلش دوتایی در رشته‌های ریاضی، در LaTeX یعنی «خط جدید» و خطای dvi می‌دهد.

    بعضی رشته‌های این فایل با یک بک‌اسلش و بعضی با دو تا نوشته شده‌اند؛
    همه پیش از نوشتن در scenes.py یکدست می‌شوند.
    """
    while chr(92) * 2 in value:
        value = value.replace(chr(92) * 2, chr(92))
    # «	ext{یا}» داخل ریاضی با فونت لاتک رندر نمی‌شود؛ جای آن نماد منطقی \lor می‌نشیند.
    value = re.sub(r"\\text\{[^}]*[\u0600-\u06FF][^}]*\}", r"\\lor", value)
    return value


def write_video(slug: str, spec: dict, pauses: dict[str, float] | None = None) -> None:
    spec = dict(spec)
    for key in ("idea_math", "step1_math", "step2_math", "check_math", "general_math"):
        if isinstance(spec.get(key), str):
            spec[key] = tex_clean(spec[key])
    out_dir = VIDEO_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    idea_lines = ",\n            ".join(f'("{text}", {size})' for text, size in spec["idea_lines"])
    warnings = ",\n            ".join(f'("{text}", {color})' for text, color in spec["warnings"])

    scenes = SCENES_HEAD.format(
        title=spec["title"],
        question_doc=spec["question_doc"],
        cls=spec["cls"],
        badge=spec["badge"],
        question=spec["question"],
        caption1=spec["caption1"],
        idea_title=spec["idea_title"],
        idea_lines=idea_lines,
        idea_math=spec["idea_math"],
        caption2=spec["caption2"],
        step1_title=spec["step1_title"],
        step1_label=spec["step1_label"],
        step1_math=spec["step1_math"],
        step1_note=spec["step1_note"],
        caption3=spec["caption3"],
        step2_title=spec["step2_title"],
        step2_label=spec["step2_label"],
        step2_math=spec["step2_math"],
        step2_note=spec["step2_note"],
        caption4=spec["caption4"],
        answer_title=spec["answer_title"],
        answer=spec["answer"],
        check_math=spec["check_math"],
        caption5=spec["caption5"],
        general_title=spec["general_title"],
        general_math=spec["general_math"],
        warnings=warnings,
        caption6=spec["caption6"],
    )
    scenes += '''
    # ---------------------------------------------------------------- اجرای صحنه‌ها

    def construct(self) -> None:
        p1 = self.part_one()
        p2 = self.part_two(p1)
        p3 = self.part_three(p2)
        p4 = self.part_four(p3)
        p5 = self.part_five(p4)
        self.part_six(p5)
'''
    (out_dir / "scenes.py").write_text(scenes, encoding="utf-8")

    template = (VIDEO_DIR / TEMPLATE_SLUG / "build.py").read_text(encoding="utf-8")
    build = template.replace("hesaban1-final-mult6-sums", slug).replace("Mult6Sums", spec["cls"])
    start = build.index("NARRATION: list[tuple[str, str, float | None]] = [")
    closing = build.find("\n]\n", start)
    if closing == -1:
        raise SystemExit(f"پایان بلوک NARRATION پیدا نشد: {slug}")
    end = closing + 2
    narration = BUILD_NARRATION_TMPL.format(
        lines="\n".join(f'    ("s{i + 1}", "{text}", None),' for i, text in enumerate(spec["narration"]))
    )
    build = build[:start] + narration + build[end:]
    pause_lines = "".join(f'    "{key}": {float(value)},\n' for key, value in sorted((pauses or {}).items()))
    if pause_lines:
        build = build.replace("PAUSES: dict[str, float] = {}", "PAUSES: dict[str, float] = {\n" + pause_lines + "}")
    build = build.replace("MAX_TOTAL = 42.5", "MAX_TOTAL = 50.0")
    build = build.replace(
        "STORYBOARD_TIMES: list[float] = [4.0, 10.5, 17.0, 23.5, 30.0, 37.0]",
        "STORYBOARD_TIMES: list[float] = [4.0, 11.0, 18.5, 26.0, 33.5, 41.0]",
    )
    (out_dir / "build.py").write_text(build, encoding="utf-8")

    script = [f'# ویدیوی «{spec["title"]}»', "", spec["question_doc"].replace("\n", " "), ""]
    script.append("## گویندگی (۶ خط، هر خط یک صحنه)")
    script.append("")
    for i, text in enumerate(spec["narration"], start=1):
        script.append(f"{i}. {text}")
    script.append("")
    script.append("## صحنه‌ها")
    script.append("")
    script.append("| # | صحنه | چه چیزی حرکت می‌کند |")
    script.append("|---|---|---|")
    script.append(f"| ۱ | کارت سؤال | نشان آزمون، عنوان «{spec['title']}»، صورت سؤال و خط طلایی |")
    script.append(f"| ۲ | {spec['idea_title']} | دو خط توضیح و کادر فرمول کلیدی |")
    script.append(f"| ۳ | {spec['step1_title']} | کادر محاسبهٔ اول و یک نکتهٔ فارسی |")
    script.append(f"| ۴ | {spec['step2_title']} | محاسبهٔ دوم که نوشته می‌شود |")
    script.append(f"| ۵ | {spec['answer_title']} | کارت جواب با ضربان کوتاه و خط بررسی |")
    script.append(f"| ۶ | {spec['general_title']} | فرمول کلی و سه خط هشدار |")
    script.append("")
    script.append("## خروجی")
    script.append("")
    script.append(f"- رندر: `python video/lessons/{slug}/build.py --stage final --out out`")
    script.append(f"- خروجی: `{slug}.mp4` (۱۰۸۰p)، `{slug}.webm` + mp4 سبک برای `media/`، کاور و `{slug}.fa.vtt`.")
    (out_dir / "SCRIPT.md").write_text("\n".join(script) + "\n", encoding="utf-8")
    print(f"ساخته شد: video/lessons/{slug}/ (scenes.py، build.py، SCRIPT.md)")


def main(argv: list[str]) -> int:
    wanted = argv[1:] or list(LESSONS)
    for slug in wanted:
        write_video(slug, LESSONS[slug])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
