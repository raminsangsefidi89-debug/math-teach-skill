"""ویدیوی درس «مجموع اعداد دو رقمی مضرب ۶» — آموزش ریاضی فارسی

سؤال امتحان نهایی حسابان ۱ (فصل ۱): مجموع همهٔ اعداد طبیعی دو رقمی مضرب ۶.
یک خط عدد، پانزده میله، جفت‌کردن دو سر و در پایان فرمول مجموع دنبالهٔ حسابی.
همان زبان بصری ویدیوهای قبلی: کاغذ گرم، سبز-آبی، اُخرایی و نقطهٔ طلایی.

رندر: Manim Community. گویندگی محلی (پیش‌فرض Chatterbox فارسی، صدای voice1) و
زیرنویس در build.py اضافه می‌شوند؛ بازهٔ صحنه‌ها از طول واقعی صدا می‌آید.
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

# بازهٔ صحنه‌ها (ثانیه) — build.py زمان واقعی گویندگی را در LESSON_TIMING می‌دهد
DEFAULT_SEG = [(0.0, 7.0), (7.0, 14.5), (14.5, 22.0), (22.0, 29.5), (29.5, 36.0), (36.0, 44.0)]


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

# دنبالهٔ سؤال
FIRST = 12
STEP = 6
COUNT = 15
TERMS = [FIRST + STEP * i for i in range(COUNT)]  # ۱۲ … ۹۶
TOTAL_SUM = COUNT * (FIRST + TERMS[-1]) // 2        # ۸۱۰

PAIR_COLORS = ["#b7791f", "#2b5c59", "#8a4f20", "#2e8b57", "#6b4c9a", "#c0392b", "#1f6f8b"]
CENTER_COLOR = GOLD
FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"


def fa_num(value: int) -> str:
    return "".join(FA_DIGITS[int(char)] for char in str(value))


def ramp(t: float) -> float:
    """آرام شروع، تند در پایان (هم‌خوان با ویدیوی معرفی)."""
    return float(np.clip(t, 0.0, 1.0)) ** 1.8


def register_vazirmatn() -> None:
    try:
        from manimpango import register_font
    except Exception:  # pragma: no cover
        return
    folder = Path(FONT_DIR)
    if not folder.exists():
        print(f"[warn] پوشهٔ فونت نیست: {folder}")
        return
    for path in sorted(folder.glob("*.ttf")):
        try:
            register_font(str(path))
        except Exception as exc:  # pragma: no cover
            print(f"[warn] ثبت فونت ناموفق {path.name}: {exc}")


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


class Mult6Sums(Scene):
    """حدود چهل ثانیه: از خواندن سؤال تا مجموع ۸۱۰ با سه روشِ دیدنِ همان جواب."""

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

    def bar_row(self) -> tuple[VGroup, list, list]:
        """پانزده میلهٔ هم‌قد با رنگ جفت‌ها و عدد زیر هر کدام."""
        bars = VGroup()
        for index, value in enumerate(TERMS):
            pair = min(index + 1, COUNT - index)
            color = CENTER_COLOR if pair == 8 else PAIR_COLORS[pair - 1]
            bar = RoundedRectangle(
                corner_radius=0.08, width=0.46, height=1.9,
                stroke_width=0, fill_color=color, fill_opacity=0.92,
            )
            bars.add(bar)
        bars.arrange(RIGHT, buff=0.14)
        bars.move_to(np.array([0.0, -0.15, 0.0]))

        numbers = VGroup()
        for index, value in enumerate(TERMS):
            number = fa_text(fa_num(value), size=22, color=INK, weight="BOLD")
            number.next_to(bars[index], DOWN, buff=0.16)
            numbers.add(number)
        return bars, list(bars), list(numbers)

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self) -> Group:
        self.add_watermark()
        badge = fit(fa_text("امتحان نهایی حسابان ۱ — فصل ۱: جبر و معادله", size=30,
                            color=SIENNA, weight="BOLD"), 10.6)
        badge.move_to(np.array([0.0, 2.1, 0.0]))
        title = fit(fa_text("مجموع اعداد دو رقمی مضرب ۶", size=64, color=INK, weight="BOLD"), 11.0)
        title.next_to(badge, DOWN, buff=0.5)
        question = fit(
            fa_text("مجموع همهٔ اعداد طبیعی دو رقمی که مضرب ۶ هستند چند است؟",
                    size=34, color=TEAL),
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
        caption = self.show_caption("«دو رقمی» یعنی از ۱۰ به بالا؛ ۶ جزء دنباله نیست.")
        self.wait_to(SEG[0][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous: Group) -> VGroup:
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)

        axis_y = -0.8
        axis = Line(LEFT * 5.9 + UP * axis_y, RIGHT * 5.9 + UP * axis_y, color=INK, stroke_width=3)
        self.anim(Create(axis), run_time=0.7)

        def x_of(value: int) -> float:
            return -5.9 + 11.8 * value / 100.0

        ticks = VGroup()
        for value in (0, 50, 100):
            tick = Line(UP * 0.12, DOWN * 0.12, color=INK, stroke_width=3)
            tick.move_to(np.array([x_of(value), axis_y, 0.0]))
            label = fa_text(fa_num(value), size=24, color=INK)
            label.next_to(tick, DOWN, buff=0.18)
            ticks.add(VGroup(tick, label))
        self.anim(FadeIn(ticks), run_time=0.6)

        single = Dot(np.array([x_of(STEP), axis_y, 0.0]), radius=0.11, color=RED)
        single_label = fa_text(fa_num(STEP), size=26, color=RED, weight="BOLD")
        single_label.next_to(single, UP, buff=0.22)
        strike = Line(LEFT * 0.34 + RIGHT * 0.34, color=RED, stroke_width=5)
        strike.move_to(single_label.get_center())
        note = fa_text("۶ یک رقمی است", size=26, color=RED, weight="BOLD")
        note.next_to(strike, UP, buff=0.24)

        self.anim(FadeIn(single), FadeIn(single_label), run_time=0.6)
        self.anim(Create(strike), FadeIn(note), run_time=0.6)
        caption = self.show_caption("دنبالهٔ ما از ۱۲ شروع می‌شود و هر بار ۶ تا جلو می‌رود.")
        self.wait_to(SEG[1][1])

        dots = VGroup()
        for value in TERMS:
            dot = Dot(np.array([x_of(value), axis_y, 0.0]), radius=0.13, color=TEAL)
            dots.add(dot)
        self.anim(
            FadeOut(VGroup(single, single_label, strike, note)),
            LaggedStart(*[GrowFromCenter(dot) for dot in dots], lag_ratio=0.07),
            run_time=2.0,
        )
        ends = VGroup()
        for value in (FIRST, TERMS[-1]):
            label = fa_text(fa_num(value), size=28, color=SIENNA, weight="BOLD")
            label.next_to(np.array([x_of(value), axis_y, 0.0]), UP, buff=0.3)
            ends.add(label)
        self.anim(FadeIn(ends), run_time=0.6)
        caption2 = self.show_caption("پس جملهٔ اول ۱۲ و جملهٔ آخر ۹۶ است.", caption)
        return VGroup(axis, ticks, dots, ends, caption2, single_label)

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous: VGroup) -> tuple[VGroup, list, list, VGroup]:
        self.anim(FadeOut(previous, shift=DOWN * 0.25), run_time=0.6)

        bars, bar_list, numbers = self.bar_row()
        self.anim(
            LaggedStart(*[GrowFromEdge(bar, DOWN) for bar in bar_list], lag_ratio=0.08),
            run_time=2.2,
        )
        self.anim(LaggedStart(*[FadeIn(number, shift=UP * 0.1) for number in numbers], lag_ratio=0.06),
                  run_time=1.4)

        caption = self.show_caption("پانزده میله: هر میله یک جملهٔ دنباله.")
        self.wait_to(SEG[2][1])

        formula = MathTex(
            r"a_n = a_1 + (n-1)d \;\Longrightarrow\; 96 = 12 + (n-1)\times 6",
            color=INK,
        ).scale(0.62)
        formula.move_to(np.array([0.0, 1.05, 0.0]))
        n_box = RoundedRectangle(corner_radius=0.14, width=3.0, height=0.85,
                                 stroke_width=0, fill_color=TEAL_SOFT, fill_opacity=0.95)
        n_text = fa_text("پس n = ۱۵", size=34, color=TEAL, weight="BOLD")
        n_box.move_to(np.array([0.0, 1.95, 0.0]))
        n_text.move_to(n_box.get_center())
        self.anim(Write(formula), run_time=1.4)
        self.anim(FadeIn(n_box), FadeIn(n_text, scale=1.15), run_time=0.8)
        caption2 = self.show_caption("تعداد جمله‌ها شد ۱۵؛ حالا فقط باید جمعشان کنیم.", caption)
        return bars, bar_list, numbers, VGroup(formula, n_box, n_text, caption2)

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous: tuple[VGroup, list, list, VGroup]) -> tuple[VGroup, VGroup]:
        bars, bar_list, numbers, extras = previous
        self.anim(FadeOut(extras, shift=UP * 0.2), run_time=0.6)

        arcs = VGroup()
        sums = VGroup()
        for pair in range(1, 8):
            left = bar_list[pair - 1]
            right = bar_list[COUNT - pair]
            arc = ArcBetweenPoints(
                left.get_top() + UP * 0.05,
                right.get_top() + UP * 0.05,
                angle=-PI / 2.2,
                color=PAIR_COLORS[pair - 1],
                stroke_width=4,
            )
            arcs.add(arc)
        caption = self.show_caption("دو سر را جفت می‌کنیم: ۱۲ + ۹۶ = ۱۰۸")
        self.anim(Create(arcs[0]), run_time=1.1)

        first_pair = VGroup(
            fa_text("۱۲ + ۹۶ = ۱۰۸", size=30, color=PAIR_COLORS[0], weight="BOLD"),
            fa_text("۱۸ + ۹۰ = ۱۰۸", size=30, color=PAIR_COLORS[1], weight="BOLD"),
        ).arrange(DOWN, buff=0.22, aligned_edge=RIGHT)
        first_pair.move_to(np.array([0.0, 2.6, 0.0]))
        self.anim(FadeIn(first_pair, shift=DOWN * 0.2), run_time=0.9)
        self.wait_to(SEG[3][1])

        self.anim(
            LaggedStart(*[Create(arc) for arc in arcs[1:]], lag_ratio=0.16),
            run_time=2.4,
        )
        for pair in range(1, 8):
            label = fa_text("۱۰۸", size=24, color=PAIR_COLORS[pair - 1], weight="BOLD")
            label.move_to(arcs[pair - 1].point_from_proportion(0.5) + UP * 0.22)
            sums.add(label)
        self.anim(LaggedStart(*[FadeIn(sum_) for sum_ in sums], lag_ratio=0.1), run_time=1.4)

        center = fa_text("۵۴", size=26, color=CENTER_COLOR, weight="BOLD")
        center.move_to(bar_list[7].get_top() + UP * 0.55)
        center_note = fa_text("جملهٔ وسط، جفت ندارد", size=24, color=SIENNA, weight="BOLD")
        center_note.move_to(np.array([0.0, -2.75, 0.0]))
        self.anim(FadeIn(center), FadeIn(center_note), run_time=0.8)
        caption2 = self.show_caption("هفت جفت ۱۰۸ و یک جملهٔ وسط ۵۴.", caption)
        return VGroup(arcs, sums, center, center_note, caption2), bars

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous: tuple[VGroup, VGroup]) -> VGroup:
        extras, bars = previous
        self.anim(FadeOut(extras, shift=UP * 0.2), run_time=0.6)

        total = fa_text("۷ × ۱۰۸ + ۵۴ = ۷۵۶ + ۵۴", size=44, color=INK, weight="BOLD")
        total.move_to(np.array([0.0, 2.35, 0.0]))
        answer_box = RoundedRectangle(corner_radius=0.18, width=6.4, height=1.35,
                                     stroke_width=0, fill_color=TEAL_SOFT, fill_opacity=0.95)
        answer_box.move_to(np.array([0.0, -1.95, 0.0]))
        answer = fa_text("مجموع = ۸۱۰", size=52, color=TEAL, weight="BOLD")
        answer.move_to(answer_box.get_center())
        self.anim(Write(total), run_time=1.5)
        caption = self.show_caption("هفت‌صد و پنجاه‌وشش به‌علاوهٔ پنجاه‌وچهار…")
        self.anim(FadeIn(answer_box), FadeIn(answer, scale=1.2), run_time=1.0)
        pulse = VGroup(answer_box, answer)
        self.anim(pulse.animate.scale(1.06), run_time=0.4)
        self.anim(pulse.animate.scale(1 / 1.06), run_time=0.4)
        caption2 = self.show_caption("مجموع ۱۵ جمله شد ۸۱۰.", caption)
        self.wait_to(SEG[4][1])
        return VGroup(total, answer_box, answer, caption2)

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous: VGroup) -> None:
        self.anim(FadeOut(previous, shift=UP * 0.25), run_time=0.6)

        formula = MathTex(r"S_n = \frac{n\,(a_1 + a_n)}{2}", color=INK).scale(1.15)
        formula.move_to(np.array([0.0, 1.9, 0.0]))
        values = MathTex(r"S_{15} = \frac{15\,(12 + 96)}{2} = \frac{15 \times 108}{2} = 810",
                         color=TEAL).scale(0.8)
        values.move_to(np.array([0.0, 0.55, 0.0]))
        self.anim(Write(formula), run_time=1.3)
        self.anim(Write(values), run_time=1.8)

        tip = fit(fa_text("همان جواب، این‌بار با فرمول مجموع دنبالهٔ حسابی.", size=30,
                          color=SIENNA, weight="BOLD"), 10.6)
        tip.move_to(np.array([0.0, -0.95, 0.0]))
        warn = fit(fa_text("اگر ۶ را هم بشماریم، ۱۶ جمله و ۸۱۶ می‌شود — اشتباه است.", size=28,
                           color=RED), 10.6)
        warn.move_to(np.array([0.0, -2.0, 0.0]))
        self.anim(FadeIn(tip, shift=UP * 0.2), run_time=0.8)
        self.anim(FadeIn(warn, shift=UP * 0.2), run_time=0.9)
        self.show_caption("جواب نهایی: ۸۱۰")
        self.wait_to(SEG[5][1])

    # ---------------------------------------------------------------- اجرا

    def construct(self) -> None:
        p1 = self.part_one()
        p2 = self.part_two(p1)
        p3 = self.part_three(p2)
        p4, bars = self.part_four(p3)
        p5 = self.part_five((p4, bars))
        self.part_six(p5)
