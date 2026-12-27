"""ویدیوی درس «نیمه‌عمر و جرم باقی‌مانده» — آموزش ریاضی فارسی

سؤال امتحان نهایی حسابان ۱ (فصل ۱ — دنبالهٔ هندسی): نیمه‌عمر ۳۰ سال،
نمونهٔ ۱۲۸ میلی‌گرمی، جرم باقی‌مانده پس از ۳۰۰ سال.
میله‌های نصف‌شونده، شمارش نیمه‌عمرها روی محور زمان، دنبالهٔ هندسی،
توان ۱۰ و در پایان فرمول و هشدار اشتباه رایج.

رندر: Manim Community. گویندگی محلی (پیش‌فرض Chatterbox فارسی، صدای voice1)
و زیرنویس در build.py اضافه می‌شوند؛ بازهٔ صحنه‌ها از طول واقعی صدا می‌آید.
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

DEFAULT_SEG = [(0.0, 6.8), (6.8, 14.0), (14.0, 21.0), (21.0, 28.0), (28.0, 35.0), (35.0, 42.0)]


def _load_timing() -> tuple[list[tuple[float, float]], float]:
    path = os.environ.get("LESSON_TIMING")
    if path:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            seg = [(float(a), float(b)) for a, b in data["seg"]]
            if seg:
                return seg, float(data.get("total", seg[-1][1]))
        except Exception as exc:  # pragma: no cover
            print(f"[warn] زمان‌بندی خوانده نشد ({exc})؛ پیش‌فرض استفاده می‌شود")
    return DEFAULT_SEG, DEFAULT_SEG[-1][1]


SEG, TOTAL = _load_timing()
SPEED = float(os.environ.get("LESSON_SPEED", "1") or 1)

# داده‌های سؤال
HALF_LIFE = 30          # سال
START_MASS = 128        # میلی‌گرم
ELAPSED = 300           # سال
HALVINGS = ELAPSED // HALF_LIFE      # ۱۰
FINAL_MASS = START_MASS / (2 ** HALVINGS)   # ۰٫۱۲۵
MASSES = [START_MASS / (2 ** k) for k in range(HALVINGS + 1)]
BAR_COLORS = ["#2b5c59", "#2e7d6e", "#3d8f7a", "#4f9e86", "#66ac91", "#7fb99d",
              "#98c6a9", "#b0d2b6", "#c6dcc2", "#dbe6ce", "#efe9d6"]

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"


def fa_num(value) -> str:
    text = f"{value:g}" if isinstance(value, float) else str(value)
    text = text.replace(".", "٫")
    return "".join(FA_DIGITS[int(ch)] if ch.isdigit() else ch for ch in text)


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
        print(f"[warn] جای‌گذاری ناموفق: {exc}")
    return mobject


def fa_text(text: str, size: int = 40, color: str = INK, weight: str = "NORMAL") -> Text:
    """متن فارسی با فونت سایت؛ با چند حالت جایگزین برای هندسهٔ خالی Pango."""
    for candidate in (text, "\u200f" + text + "\u200f", text + "\u200c", text + "  "):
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
    print(f"[warn] متن رندر نشد: {text!r}")
    return Text(text, font="DejaVu Sans", font_size=size, color=color)


def fit(mob, width: float = 11.4):
    try:
        if mob.width > width:
            mob.scale_to_fit_width(width)
    except Exception as exc:  # pragma: no cover
        print(f"[warn] تنظیم عرض ناموفق: {exc}")
    return mob


def card(width: float, height: float, color: str = CREAM, opacity: float = 0.92,
         stroke: str | None = None) -> RoundedRectangle:
    return RoundedRectangle(
        corner_radius=0.22, width=width, height=height, stroke_width=2.4 if stroke else 0,
        stroke_color=stroke or color, fill_color=color, fill_opacity=opacity,
    )


class HalfLife(Scene):
    """حدود چهل ثانیه: از خواندن سؤال تا ۰٫۱۲۵ میلی‌گرم، با میله‌های نصف‌شونده."""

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

    def bars(self) -> tuple[VGroup, VGroup]:
        """یازده میله که هر کدام دقیقاً نصفِ میلهٔ قبلی است."""
        bars = VGroup()
        numbers = VGroup()
        tallest = 4.0
        for index, mass in enumerate(MASSES):
            height = max(0.1, tallest * mass / START_MASS)
            color = GOLD if index == HALVINGS else BAR_COLORS[index]
            bar = RoundedRectangle(
                corner_radius=0.05, width=0.62, height=height,
                stroke_width=0, fill_color=color, fill_opacity=0.94,
            )
            bar.align_to(np.array([0.0, -1.45, 0.0]), DOWN)
            bars.add(bar)
            label = fa_text(fa_num(mass), size=20, color=INK, weight="BOLD")
            label.next_to(bar, DOWN, buff=0.14)
            numbers.add(label)
        bars.arrange(RIGHT, buff=0.2)
        bars.move_to(np.array([0.0, 0.35, 0.0]))
        for index, bar in enumerate(bars):
            numbers[index].next_to(bar, DOWN, buff=0.14)
        return bars, numbers

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self) -> Group:
        self.add_watermark()
        badge = fit(fa_text("امتحان نهایی حسابان ۱ — فصل ۱: جبر و معادله", size=30,
                            color=SIENNA, weight="BOLD"), 10.6)
        badge.move_to(np.array([0.0, 2.1, 0.0]))
        title = fit(fa_text("نیمه‌عمر و جرم باقی‌مانده", size=62, color=INK, weight="BOLD"), 11.0)
        title.next_to(badge, DOWN, buff=0.5)
        question = fit(
            fa_text("نیمه‌عمر ماده‌ای ۳۰ سال است؛ از ۱۲۸ میلی‌گرم، پس از ۳۰۰ سال چقدر می‌ماند؟",
                    size=32, color=TEAL),
            10.4,
        )
        question.next_to(title, DOWN, buff=0.55)
        rule = Line(LEFT * 3.2, RIGHT * 3.2, color=GOLD, stroke_width=5)
        rule.next_to(question, DOWN, buff=0.5)
        group = VGroup(badge, title, question, rule)

        self.anim(FadeIn(badge, shift=DOWN * 0.25), run_time=0.7)
        self.anim(FadeIn(title, shift=DOWN * 0.35), run_time=0.9)
        self.anim(FadeIn(question, shift=UP * 0.2), run_time=0.8)
        self.anim(Create(rule), run_time=0.6)
        caption = self.show_caption("هر ۳۰ سال، جرم نصف می‌شود.")
        self.wait_to(SEG[0][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous: Group) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        heading = fit(fa_text("هر نیمه‌عمر، جرم را نصف می‌کند", size=40, color=INK, weight="BOLD"), 10.6)
        heading.move_to(np.array([0.0, 2.85, 0.0]))
        self.anim(FadeIn(heading, shift=DOWN * 0.2), run_time=0.6)

        bars, numbers = self.bars()
        group = VGroup(bars, numbers)
        self.anim(FadeIn(bars, shift=UP * 0.12), run_time=0.8, lag_ratio=0.12)
        self.anim(FadeIn(numbers), run_time=0.5, lag_ratio=0.08)

        zero_label = fa_text("۰ نیمه‌عمر", size=22, color=TEAL, weight="BOLD")
        zero_label.move_to(bars[0].get_bottom() + DOWN * 0.62)
        end_label = fa_text("۱۰ نیمه‌عمر", size=22, color=SIENNA, weight="BOLD")
        end_label.move_to(bars[-1].get_bottom() + DOWN * 0.62)
        self.anim(FadeIn(zero_label), run_time=0.4)
        self.anim(FadeIn(end_label), run_time=0.4)
        group.add(heading, zero_label, end_label)

        caption = self.show_caption("۱۲۸ → ۶۴ → ۳۲ → … هر بار دقیقاً نصف.")
        self.wait_to(SEG[1][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        heading = fit(fa_text("۳۰۰ سال چند نیمه‌عمر است؟", size=40, color=INK, weight="BOLD"), 10.6)
        heading.move_to(np.array([0.0, 2.85, 0.0]))
        self.anim(FadeIn(heading, shift=DOWN * 0.2), run_time=0.6)

        axis = Line(np.array([-4.6, -0.35, 0.0]), np.array([4.6, -0.35, 0.0]),
                    color=INK, stroke_width=2.6)
        self.anim(Create(axis), run_time=0.6)

        ticks = VGroup()
        labels = VGroup()
        points = []
        for index in range(HALVINGS + 1):
            x = -4.5 + index * (9.0 / HALVINGS)
            point = np.array([x, -0.35, 0.0])
            points.append(point)
            tick = Line(point + DOWN * 0.13, point + UP * 0.13, color=INK, stroke_width=2.2)
            ticks.add(tick)
            if index in (0, 5, HALVINGS):
                label = fa_text(fa_num(index * HALF_LIFE), size=22, color=TEAL, weight="BOLD")
                label.next_to(point, DOWN, buff=0.28)
                labels.add(label)
        self.anim(Create(ticks), run_time=0.7, lag_ratio=0.1)
        self.anim(FadeIn(labels), run_time=0.4)

        brace = Brace(Line(points[0], points[-1]), DOWN, color=GOLD, buff=0.75)
        brace_label = fa_text("۱۰ نیمه‌عمر × ۳۰ سال", size=26, color=SIENNA, weight="BOLD")
        brace_label.next_to(brace, DOWN, buff=0.16)
        self.anim(GrowFromCenter(brace), run_time=0.6)
        self.anim(FadeIn(brace_label), run_time=0.5)

        equation = fit(
            fa_text("۳۰۰ ÷ ۳۰ = ۱۰", size=52, color=TEAL, weight="BOLD"), 7.0,
        )
        equation.move_to(np.array([0.0, 1.15, 0.0]))
        box = card(equation.width + 0.9, equation.height + 0.5, CREAM, 0.95, GOLD)
        box.move_to(equation.get_center())
        self.anim(Create(box), run_time=0.5)
        self.anim(Write(equation), run_time=0.8)

        group = VGroup(heading, axis, ticks, labels, brace, brace_label, box, equation)
        caption = self.show_caption("ده بار نصف‌شدن، نه ده جملهٔ اضافه.")
        self.wait_to(SEG[2][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        heading = fit(fa_text("دنبالهٔ هندسی: نسبت ۱/۲", size=40, color=INK, weight="BOLD"), 10.6)
        heading.move_to(np.array([0.0, 2.75, 0.0]))
        self.anim(FadeIn(heading, shift=DOWN * 0.2), run_time=0.6)

        general = MathTex(r"a_n = a_1 \, r^{\,n-1}", font_size=64, color=INK)
        fit(general, 6.4)
        general.move_to(np.array([0.0, 1.62, 0.0]))
        general_box = card(general.width + 1.2, general.height + 0.7, CREAM, 0.95, TEAL)
        general_box.move_to(general.get_center())
        self.anim(Create(general_box), run_time=0.5)
        self.anim(Write(general), run_time=0.8)

        a1 = MathTex(r"a_1 = 128", font_size=46, color=TEAL)
        ratio = MathTex(r"r = \tfrac{1}{2}", font_size=46, color=SIENNA)
        pair = VGroup(a1, ratio).arrange(RIGHT, buff=1.4)
        pair.move_to(np.array([0.0, 0.28, 0.0]))
        self.anim(FadeIn(a1, shift=DOWN * 0.15), run_time=0.5)
        self.anim(FadeIn(ratio, shift=DOWN * 0.15), run_time=0.5)

        terms = VGroup(*[
            MathTex(t, font_size=40, color=INK)
            for t in (r"128", r"64", r"32", r"16", r"\dots", r"\frac{1}{8} = 0{,}125")
        ])
        terms.arrange(RIGHT, buff=0.42)
        fit(terms, 10.4)
        terms.move_to(np.array([0.0, -1.25, 0.0]))
        self.anim(FadeIn(terms), run_time=0.9, lag_ratio=0.14)

        note = fit(
            fa_text("از لحظهٔ صفر شروع می‌کنیم، پس ده نصف‌شدن یعنی توان ۱۰.", size=26, color=TEAL),
            9.6,
        )
        note.next_to(terms, DOWN, buff=0.5)
        self.anim(FadeIn(note, shift=UP * 0.15), run_time=0.5)

        group = VGroup(heading, general_box, general, pair, terms, note)
        caption = self.show_caption("جملهٔ اول ۱۲۸ و هر جمله نصف جملهٔ قبلی.")
        self.wait_to(SEG[3][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous: VGroup) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        power = MathTex(r"2^{10} = 1024", font_size=56, color=TEAL)
        fit(power, 6.6)
        power.move_to(np.array([0.0, 2.35, 0.0]))
        self.anim(Write(power), run_time=0.8)

        chain = MathTex(
            r"m = 128 \times \left(\tfrac{1}{2}\right)^{10}"
            r" = \frac{128}{1024} = 0{,}125",
            font_size=54, color=INK,
        )
        fit(chain, 10.6)
        chain.move_to(np.array([0.0, 1.0, 0.0]))
        self.anim(Write(chain), run_time=1.0)

        answer = fit(fa_text("۰٫۱۲۵ میلی‌گرم باقی می‌ماند", size=44, color=CREAM, weight="BOLD"), 8.6)
        answer_box = card(answer.width + 1.1, answer.height + 0.7, TEAL, 0.96)
        answer_box.move_to(np.array([0.0, -1.15, 0.0]))
        answer.move_to(answer_box.get_center())
        self.anim(GrowFromCenter(answer_box), run_time=0.6)
        self.anim(FadeIn(answer, shift=UP * 0.15), run_time=0.6)
        self.anim(answer_box.animate.scale(1.04), run_time=0.3)
        self.anim(answer_box.animate.scale(1 / 1.04), run_time=0.3)

        group = VGroup(power, chain, answer_box, answer)
        caption = self.show_caption("۱۲۸ تقسیم بر ۱۰۲۴ می‌شود یک‌هشتم.")
        self.wait_to(SEG[4][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous: VGroup) -> None:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        heading = fit(fa_text("همان جواب، این‌بار با فرمول", size=40, color=INK, weight="BOLD"), 10.6)
        heading.move_to(np.array([0.0, 2.8, 0.0]))
        self.anim(FadeIn(heading, shift=DOWN * 0.2), run_time=0.6)

        formula = MathTex(
            r"m = a_1 \left(\tfrac{1}{2}\right)^{\,t / T}",
            font_size=58, color=INK,
        )
        fit(formula, 7.4)
        formula.move_to(np.array([0.0, 1.85, 0.0]))
        formula_box = card(formula.width + 1.2, formula.height + 0.62, CREAM, 0.95, TEAL)
        formula_box.move_to(formula.get_center())
        self.anim(Create(formula_box), run_time=0.5)
        self.anim(Write(formula), run_time=0.8)

        plug = MathTex(
            r"m = 128 \left(\tfrac{1}{2}\right)^{300/30}"
            r" = 128 \left(\tfrac{1}{2}\right)^{10} = 0{,}125",
            font_size=46, color=TEAL,
        )
        fit(plug, 10.4)
        plug.move_to(np.array([0.0, 0.45, 0.0]))
        self.anim(Write(plug), run_time=0.9)

        warn = fit(
            fa_text("توان ۹ بنویسیم، جواب ۰٫۲۵ می‌شود؛ دو برابرِ جواب درست.", size=26, color=RED),
            10.0,
        )
        warn.move_to(np.array([0.0, -0.95, 0.0]))
        unit = fit(
            fa_text("واحد را هم جا نگذاریم: ۰٫۱۲۵ میلی‌گرم، نه گرم.", size=26, color=SIENNA),
            10.0,
        )
        unit.move_to(np.array([0.0, -1.65, 0.0]))
        self.anim(FadeIn(warn, shift=UP * 0.1), run_time=0.5)
        self.anim(FadeIn(unit, shift=UP * 0.1), run_time=0.5)

        final_caption = self.show_caption("جواب نهایی: ۰٫۱۲۵ میلی‌گرم")
        self.wait_to(SEG[5][1])

    # ---------------------------------------------------------------- اجرای صحنه‌ها

    def construct(self) -> None:
        p1 = self.part_one()
        p2 = self.part_two(p1)
        p3 = self.part_three(p2)
        p4 = self.part_four(p3)
        p5 = self.part_five(p4)
        self.part_six(p5)
