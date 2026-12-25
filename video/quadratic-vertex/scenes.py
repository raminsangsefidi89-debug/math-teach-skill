"""ویدیوی «معادله درجه دوم و رأس سهمی» — آموزش ریاضی فارسی.

ساخت همه‌ی ویدیوها با Manim Community اجباری است (AGENTS.md بخش ۳)؛ این
فایل مسیر تصویریِ بی‌صدای فیلم‌نامه (SCRIPT.md) است و build.py گویندگی و
زیرنویس را روی همین صحنه‌ها سوار می‌کند.

رندر: Manim Community. متن فارسی با Text و فونت وزیرمتن، فرمول‌ها با MathTex.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from manim import *

# ---------------------------------------------------------------------------
# رنگ‌ها و فونت خود سایت (هم‌خانواده‌ی video/intro/scenes.py)
# ---------------------------------------------------------------------------

PAPER = "#f6f1e7"      # --bg-canvas
CREAM = "#fcf9f3"      # --bg-surface
INK = "#241f1a"        # --text-primary
INK_SOFT = "#5a5148"
TEAL = "#2b5c59"       # --accent-primary
TEAL_SOFT = "#e3eeec"
SIENNA = "#8a4f20"     # --warm-accent
GOLD = "#d9a441"
DARK = "#12100e"
GRID = "#ddd3bf"

config.background_color = PAPER

REPO_ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FONT_DIR = os.environ.get("QUADRATIC_FONT_DIR", str(HERE / "fonts"))
FONT_NAME = os.environ.get("QUADRATIC_FONT", "Vazirmatn")


def register_vazirmatn() -> None:
    """فونت وزیرمتن را به Pango معرفی می‌کند (TTFها را build.py می‌سازد)."""
    try:
        import manimpango
    except Exception as exc:  # pragma: no cover
        print(f"[warn] manimpango در دسترس نیست: {exc}")
        return
    directory = Path(FONT_DIR)
    if not directory.is_dir():
        print(f"[warn] پوشه‌ی فونت پیدا نشد: {directory}")
        return
    count = 0
    for pattern in ("*.ttf", "*.otf"):
        for font_path in sorted(directory.glob(pattern)):
            try:
                manimpango.register_font(str(font_path))
                count += 1
            except Exception as exc:  # pragma: no cover
                print(f"[warn] ثبت فونت ناموفق {font_path}: {exc}")
    print(f"[info] {count} فونت ثبت شد از {directory}")


register_vazirmatn()


def fa_text(text: str, size: int = 36, color: str = INK, weight: str = "NORMAL") -> Text:
    """متن فارسی با فونت سایت؛ چند حالت جایگزین برای خالی‌برنگشتن Pango."""
    variants = [
        text,
        "\u200f" + text + "\u200f",
        text + "\u200c",
        "\u200f" + text + " \u200f",
        text + "  ",
    ]
    for candidate in variants:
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


def math_tex(tex: str, size: int = 42, color: str = INK) -> MathTex:
    return MathTex(tex, font_size=size, color=color)


def num_text(value: str, size: int = 26, color: str = INK_SOFT) -> Text:
    try:
        return Text(value, font=FONT_NAME, font_size=size, color=color)
    except Exception:  # pragma: no cover
        return Text(value, font="DejaVu Sans", font_size=size, color=color)


# ---------------------------------------------------------------------------
# پایه‌ی مشترک همه‌ی صحنه‌ها
# ---------------------------------------------------------------------------


class QuadraticBase(Scene):
    def setup(self) -> None:
        self.watermark_ready = False

    # -- واترمارک: لوگو و آدرس سایت، کوچک و همیشگی پایین چپ ----------------
    def add_watermark(self) -> None:
        if self.watermark_ready:
            return
        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        pieces = Group()
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))
            logo.scale_to_fit_height(0.44)
            pieces.add(logo)
        labels = VGroup(
            fa_text("آموزش ریاضی", size=17, color=CREAM, weight="BOLD"),
            Text(
                "raminsangsefidi89-debug.github.io/math-teach-skill",
                font=FONT_NAME,
                font_size=11,
                color="#cfc4b2",
            ),
        )
        labels.arrange(DOWN, buff=0.06, aligned_edge=RIGHT)
        pieces.add(labels)
        pieces.arrange(RIGHT, buff=0.18, aligned_edge=DOWN)
        chip = RoundedRectangle(
            corner_radius=0.12,
            width=pieces.width + 0.34,
            height=pieces.height + 0.24,
            stroke_color=GOLD,
            stroke_width=1.2,
            stroke_opacity=0.35,
            fill_color=DARK,
            fill_opacity=0.55,
        )
        chip.move_to(pieces.get_center())
        watermark = Group(chip, pieces)
        watermark.to_corner(DL, buff=0.26).set_z_index(20)
        self.add(watermark)
        self.watermark_ready = True

    def title(self, text: str) -> Text:
        mob = fa_text(text, size=44, weight="BOLD")
        mob.to_edge(UP, buff=0.42)
        self.add_watermark()
        return mob

    # -- دستگاه مختصات مشترک ---------------------------------------------
    def make_axes(self, x_range, y_range, x_length=8.6, y_length=4.6) -> Axes:
        axes = Axes(
            x_range=x_range,
            y_range=y_range,
            x_length=x_length,
            y_length=y_length,
            axis_config={
                "color": INK,
                "stroke_width": 3,
                "include_ticks": True,
                "tick_size": 0.07,
            },
        )
        axes.move_to(RIGHT * 0.55 + DOWN * 0.30)
        labels = VGroup(
            num_text("x", size=30, color=INK).next_to(axes.x_axis.get_end(), RIGHT, buff=0.12),
            num_text("y", size=30, color=INK).next_to(axes.y_axis.get_end(), LEFT, buff=0.18),
        )
        ticks = VGroup()
        for value in range(int(x_range[0]) + 1, int(x_range[1])):
            if value == 0:
                continue
            ticks.add(
                num_text(str(value), size=22).next_to(
                    axes.c2p(value, 0), DOWN, buff=0.16
                )
            )
        return axes_with_labels(axes, labels, ticks)

    def vertex_dot(self, axes: Axes, h: float, k: float, color: str = SIENNA) -> Dot:
        dot = Dot(axes.c2p(h, k), radius=0.11, color=color)
        dot.set_z_index(5)
        return dot

    def axis_line(self, axes: Axes, h: float, y_lo: float, y_hi: float) -> DashedLine:
        return DashedLine(
            axes.c2p(h, y_lo),
            axes.c2p(h, y_hi),
            color=SIENNA,
            dash_length=0.14,
            stroke_width=3,
        )


def axes_with_labels(axes: Axes, labels: VGroup, ticks: VGroup) -> Axes:
    """برچسب‌ها را کنار محورها می‌گذارد ولی خودِ Axes را برمی‌گرداند تا
    `axes.plot` و `axes.c2p` مستقیم در دسترس باشند. برچسب‌ها با خودشان
    گروهِ جدا ساخته و همراه محورها نمایش داده می‌شوند (در setup صحنه)."""
    axes._extra_labels = VGroup(labels, ticks)
    return axes


def full_axes(axes: Axes) -> VGroup:
    return VGroup(axes, axes._extra_labels)


F1 = lambda x: x ** 2 - 4 * x + 3        # مثال اصلی: رأس (2, -1)، ریشه‌ها 1 و 3
F2 = lambda x: -x ** 2 + 6 * x - 5       # مثال پایانی: رأس (3, 4)، ریشه‌ها 1 و 5


# ---------------------------------------------------------------------------
# صحنه‌ی ۱ — هوک: اوج توپ کجاست؟
# ---------------------------------------------------------------------------


class BallHook(QuadraticBase):
    def construct(self) -> None:
        title = self.title("اوج توپ کجاست؟")
        axes = self.make_axes([-1, 7, 1], [-3, 6, 1])
        left = axes.plot(F2, x_range=[0.4, 3], color=TEAL).set_stroke(width=7)
        right = axes.plot(F2, x_range=[3, 5.6], color=INK_SOFT).set_stroke(width=7)
        ball = Dot(left.get_start(), radius=0.16, color=GOLD)
        ball.set_z_index(6)
        question = fa_text("؟", size=64, color=SIENNA, weight="BOLD")
        question.move_to(axes.c2p(3, 4) + UP * 0.85 + LEFT * 0.4)

        self.play(FadeIn(full_axes(axes)), FadeIn(title), FadeIn(ball), run_time=0.8)
        self.play(
            Create(left),
            MoveAlongPath(ball, left),
            run_time=2.2,
            rate_func=linear,
        )
        self.play(Indicate(ball, color=GOLD, scale_factor=1.5), FadeIn(question, scale=0.6), run_time=0.9)
        self.play(
            Create(right),
            MoveAlongPath(ball, right),
            run_time=2.0,
            rate_func=linear,
        )
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۲ — سهمی و قرینگی
# ---------------------------------------------------------------------------


class Symmetry(QuadraticBase):
    def construct(self) -> None:
        title = self.title("سهمی، مثل آینه قرینه است")
        formula = math_tex(r"y = ax^2 + bx + c \quad (a \neq 0)", size=46, color=TEAL)
        formula.next_to(title, DOWN, buff=0.28).shift(RIGHT * 1.1)
        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        left = axes.plot(F1, x_range=[0.2, 2], color=TEAL).set_stroke(width=7)
        right = axes.plot(F1, x_range=[2, 3.8], color=SIENNA).set_stroke(width=7)
        axis = self.axis_line(axes, 2, -2.2, 3.6)
        vertex = self.vertex_dot(axes, 2, -1)
        axis_label = math_tex(r"x = h", size=38, color=SIENNA)
        axis_label.next_to(axis.get_top(), RIGHT, buff=0.25)

        self.play(FadeIn(title), FadeIn(formula), run_time=0.8)
        self.play(FadeIn(full_axes(axes)), run_time=0.7)
        self.play(Create(left), Create(right), run_time=1.8)
        self.play(Create(axis), FadeIn(vertex), FadeIn(axis_label), run_time=1.2)
        self.play(Indicate(axis, color=SIENNA, scale_factor=1.05), run_time=0.8)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۳ — مثال اصلی و جهت دهانه
# ---------------------------------------------------------------------------


class MainExample(QuadraticBase):
    def construct(self) -> None:
        title = self.title("یک مثال مشخص")
        formula = math_tex(r"y = x^2 - 4x + 3", size=56)
        formula.next_to(title, DOWN, buff=0.3).shift(RIGHT * 1.0)
        coeffs = VGroup(
            math_tex(r"a = 1", size=36, color=TEAL),
            math_tex(r"b = -4", size=36, color=SIENNA),
            math_tex(r"c = 3", size=36, color=INK_SOFT),
        ).arrange(RIGHT, buff=0.9)
        coeffs.next_to(formula, DOWN, buff=0.32).shift(RIGHT * 0.4)
        opening = VGroup(
            math_tex(r"a > 0", size=36, color=TEAL),
            fa_text("دهانه رو به بالا است", size=30),
        ).arrange(RIGHT, buff=0.45)
        opening.to_edge(DOWN, buff=0.55).shift(RIGHT * 1.6)

        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        curve = axes.plot(F1, x_range=[0.1, 3.9], color=TEAL).set_stroke(width=7)
        vertex = self.vertex_dot(axes, 2, -1)
        question = fa_text("مختصات رأس؟", size=34, color=SIENNA, weight="BOLD")
        question.next_to(vertex, DOWN, buff=0.35)

        self.play(FadeIn(title), FadeIn(formula), run_time=0.8)
        self.play(FadeIn(coeffs), run_time=0.8)
        self.play(FadeIn(full_axes(axes)), run_time=0.7)
        self.play(Create(curve), run_time=2.0)
        self.play(FadeIn(vertex, scale=0.4), FadeIn(question), run_time=0.8)
        self.play(FadeIn(opening), run_time=0.8)
        self.play(Indicate(vertex, color=SIENNA, scale_factor=1.5), run_time=0.8)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۴ — طول رأس h
# ---------------------------------------------------------------------------


class FindH(QuadraticBase):
    def construct(self) -> None:
        title = self.title("قدم اول: طول رأس")
        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        curve = axes.plot(F1, x_range=[0.1, 3.9], color=TEAL).set_stroke(width=7)
        curve.set_stroke(opacity=0.45)
        curve.set_fill(opacity=0.0)

        step1 = math_tex(r"h = -\frac{b}{2a}", size=52)
        step1.to_edge(UP, buff=1.5).shift(RIGHT * 2.2)
        step2 = math_tex(r"h = \frac{-(-4)}{2(1)} = 2", size=52)
        step2.set_color_by_tex(r"-(-4)", SIENNA)
        step2.move_to(step1)
        note = fa_text("دو منفی می‌شود مثبت؛ پرانتز را فراموش نکن", size=28, color=SIENNA)
        note.to_edge(DOWN, buff=0.6).shift(RIGHT * 2.1)

        axis = self.axis_line(axes, 2, -2.2, 3.6)
        axis_label = math_tex(r"x = 2", size=40, color=SIENNA)
        axis_label.next_to(axis.get_bottom(), RIGHT, buff=0.22)
        vertex = self.vertex_dot(axes, 2, -1)

        self.play(FadeIn(title), FadeIn(full_axes(axes)), FadeIn(curve), run_time=0.9)
        self.play(Write(step1), run_time=1.2)
        self.wait(0.6)
        self.play(ReplacementTransform(step1, step2), run_time=1.2)
        self.play(Create(axis), FadeIn(axis_label), FadeIn(vertex), run_time=1.2)
        self.play(FadeIn(note), run_time=0.8)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۵ — عرض رأس k و شکل رأس
# ---------------------------------------------------------------------------


class FindK(QuadraticBase):
    def construct(self) -> None:
        title = self.title("قدم دوم: عرض رأس")
        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        curve = axes.plot(F1, x_range=[0.1, 3.9], color=TEAL).set_stroke(width=7)

        step = math_tex(r"k = 2^2 - 4(2) + 3 = -1", size=52)
        step.to_edge(UP, buff=1.5).shift(RIGHT * 2.2)
        vertex_form = math_tex(r"y = (x - 2)^2 - 1", size=48, color=TEAL)
        vertex_form.to_edge(DOWN, buff=0.65).shift(RIGHT * 1.2)
        form_note = fa_text("شکل رأس", size=30, color=TEAL)
        form_note.next_to(vertex_form, UP, buff=0.25)

        vertex = self.vertex_dot(axes, 2, -1)
        label = math_tex(r"(2,\ -1)", size=38, color=SIENNA)
        label.next_to(vertex, DR, buff=0.55).shift(RIGHT * 0.45)

        self.play(FadeIn(title), FadeIn(full_axes(axes)), run_time=0.8)
        self.play(Create(curve), run_time=1.8)
        self.play(Write(step), run_time=1.2)
        self.wait(0.5)
        self.play(FadeIn(vertex, scale=0.4), FadeIn(label), run_time=0.9)
        self.play(Indicate(vertex, color=SIENNA, scale_factor=1.5), run_time=0.8)
        self.play(FadeIn(form_note), FadeIn(vertex_form), run_time=0.9)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۶ — ریشه‌ها و برخوردها
# ---------------------------------------------------------------------------


class Roots(QuadraticBase):
    def construct(self) -> None:
        title = self.title("ریشه‌ها: برخورد با محور افقی")
        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        curve = axes.plot(F1, x_range=[0.1, 3.9], color=TEAL).set_stroke(width=7)
        vertex = self.vertex_dot(axes, 2, -1)

        dots = VGroup(
            Dot(axes.c2p(1, 0), radius=0.11, color=GOLD),
            Dot(axes.c2p(3, 0), radius=0.11, color=GOLD),
            Dot(axes.c2p(0, 3), radius=0.11, color=SIENNA),
        )
        labels = VGroup(
            math_tex(r"x = 1", size=34, color=GOLD).next_to(axes.c2p(1, 0), DOWN, buff=0.35),
            math_tex(r"x = 3", size=34, color=GOLD).next_to(axes.c2p(3, 0), DOWN, buff=0.35),
            math_tex(r"y = 3", size=34, color=SIENNA).next_to(axes.c2p(0, 3), LEFT, buff=0.35),
        )
        factor = VGroup(
            math_tex(r"(x - 1)(x - 3) = 0", size=46),
            fa_text("پس ریشه‌ها ۱ و ۳ هستند", size=30),
        ).arrange(DOWN, buff=0.3)
        factor.to_edge(DOWN, buff=0.55).shift(RIGHT * 1.3)

        self.play(FadeIn(title), FadeIn(full_axes(axes)), run_time=0.8)
        self.play(Create(curve), FadeIn(vertex), run_time=1.8)
        for dot, label in zip(dots, labels):
            self.play(FadeIn(dot, scale=0.4), FadeIn(label), run_time=0.7)
        self.play(FadeIn(factor), run_time=0.9)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۷ — میانبر قرینگی و دلتا
# ---------------------------------------------------------------------------


class ShortcutDelta(QuadraticBase):
    def construct(self) -> None:
        title = self.title("دو راه میانبر برای چک‌کردن")
        axes = self.make_axes([-1, 5, 1], [-3, 5, 1])
        curve = axes.plot(F1, x_range=[0.1, 3.9], color=TEAL).set_stroke(width=7)
        vertex = self.vertex_dot(axes, 2, -1)
        root_dots = VGroup(
            Dot(axes.c2p(1, 0), radius=0.11, color=GOLD),
            Dot(axes.c2p(3, 0), radius=0.11, color=GOLD),
        )
        mean_formula = math_tex(r"h = \frac{1 + 3}{2} = 2", size=50, color=TEAL)
        mean_formula.to_edge(UP, buff=1.45).shift(RIGHT * 2.0)

        delta_formula = math_tex(r"\Delta = (-4)^2 - 4(1)(3) = 4 > 0", size=44)
        delta_formula.to_edge(DOWN, buff=1.85).shift(RIGHT * 1.5)

        def card(tex: str, caption: str, color: str) -> VGroup:
            box = RoundedRectangle(
                corner_radius=0.1, width=2.35, height=1.05,
                stroke_color=color, stroke_width=2.5,
                fill_color=CREAM, fill_opacity=0.9,
            )
            inner = VGroup(
                math_tex(tex, size=34, color=color),
                fa_text(caption, size=24, color=INK),
            ).arrange(DOWN, buff=0.12)
            inner.move_to(box.get_center())
            return VGroup(box, inner)

        cards = VGroup(
            card(r"\Delta > 0", "دو برخورد، دو ریشه", TEAL),
            card(r"\Delta = 0", "مماس، روی رأس", SIENNA),
            card(r"\Delta < 0", "هیچ برخوردی", INK_SOFT),
        ).arrange(RIGHT, buff=0.35)
        cards.to_edge(DOWN, buff=0.45).shift(RIGHT * 2.0)

        self.play(FadeIn(title), FadeIn(full_axes(axes)), run_time=0.8)
        self.play(Create(curve), FadeIn(vertex), FadeIn(root_dots), run_time=1.8)
        self.play(Write(mean_formula), run_time=1.2)
        self.play(Indicate(vertex, color=SIENNA, scale_factor=1.4), run_time=0.8)
        self.play(Write(delta_formula), run_time=1.2)
        self.play(FadeIn(cards, lag_ratio=0.25), run_time=1.2)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۸ — دهانه‌ی برعکس: بازگشت به توپ
# ---------------------------------------------------------------------------


class ReverseBall(QuadraticBase):
    def construct(self) -> None:
        title = self.title("دهانه را برعکس کن: برگردیم به توپ")
        formula = math_tex(r"y = -x^2 + 6x - 5", size=52)
        formula.to_edge(UP, buff=1.45).shift(RIGHT * 2.4)
        opening = VGroup(
            math_tex(r"a < 0", size=36, color=SIENNA),
            fa_text("رأس یعنی اوج؛ همان اوج توپ!", size=30, color=SIENNA),
        ).arrange(RIGHT, buff=0.45)
        opening.to_edge(DOWN, buff=0.55).shift(RIGHT * 1.2)

        axes = self.make_axes([-1, 7, 1], [-3, 6, 1])
        left = axes.plot(F2, x_range=[0.4, 3], color=TEAL).set_stroke(width=7)
        right = axes.plot(F2, x_range=[3, 5.6], color=INK_SOFT).set_stroke(width=7)
        ball = Dot(left.get_start(), radius=0.16, color=GOLD)
        ball.set_z_index(6)
        vertex = self.vertex_dot(axes, 3, 4)
        v_label = math_tex(r"(3,\ 4)", size=38, color=SIENNA)
        v_label.next_to(vertex, UL, buff=0.3)
        root_dots = VGroup(
            Dot(axes.c2p(1, 0), radius=0.11, color=GOLD),
            Dot(axes.c2p(5, 0), radius=0.11, color=GOLD),
        )
        hk = math_tex(r"h = 3 ,\quad k = 4", size=42)
        hk.next_to(formula, DOWN, buff=0.4)

        self.play(FadeIn(title), FadeIn(full_axes(axes)), FadeIn(ball), run_time=0.8)
        self.play(FadeIn(formula), run_time=0.8)
        self.play(Create(left), MoveAlongPath(ball, left), run_time=2.0, rate_func=linear)
        self.play(FadeIn(vertex, scale=0.4), FadeIn(v_label), FadeIn(hk), run_time=0.9)
        self.play(Create(right), MoveAlongPath(ball, right), run_time=1.8, rate_func=linear)
        self.play(FadeIn(root_dots), FadeIn(opening), run_time=0.9)
        self.wait(1.2)


# ---------------------------------------------------------------------------
# صحنه‌ی ۹ — جمع‌بندی و تمرین
# ---------------------------------------------------------------------------


class Summary(QuadraticBase):
    def construct(self) -> None:
        self.add_watermark()
        title = fa_text("روش در سه قدم", size=46, weight="BOLD")
        title.to_edge(UP, buff=0.5)

        def step_card(number: str, caption: str, tex: str, color: str) -> VGroup:
            box = RoundedRectangle(
                corner_radius=0.14, width=3.6, height=1.7,
                stroke_color=color, stroke_width=3,
                fill_color=CREAM, fill_opacity=0.95,
            )
            inner = VGroup(
                VGroup(
                    num_text(number, size=34, color=color),
                    fa_text(caption, size=30),
                ).arrange(RIGHT, buff=0.25),
                math_tex(tex, size=34, color=color),
            ).arrange(DOWN, buff=0.3)
            inner.move_to(box.get_center())
            return VGroup(box, inner)

        steps = VGroup(
            step_card("۱", "ضرایب را بخوان", r"a,\ b,\ c", TEAL),
            step_card("۲", "رأس را پیدا کن", r"h,\ k", SIENNA),
            step_card("۳", "رسم کن و ریشه‌ها", r"\Delta", INK_SOFT),
        ).arrange(RIGHT, buff=0.5)
        steps.next_to(title, DOWN, buff=0.6)

        mistake = fa_text(
            "دو خطای رایج: جا انداختن منفی فرمول، و ننوشتن پرانتز برای عدد منفی",
            size=29, color=SIENNA,
        )
        mistake.next_to(steps, DOWN, buff=0.55)

        exercise_title = fa_text("حالا نوبت توست: رأس این سهمی کجاست؟", size=36, weight="BOLD")
        exercise = math_tex(r"y = x^2 - 6x + 5", size=56, color=TEAL)
        exercise_group = VGroup(exercise_title, exercise).arrange(DOWN, buff=0.35)
        exercise_group.to_edge(DOWN, buff=0.6)

        self.play(FadeIn(title), run_time=0.7)
        self.play(FadeIn(steps, lag_ratio=0.3), run_time=1.4)
        self.play(FadeIn(mistake), run_time=0.8)
        self.play(FadeIn(exercise_group), run_time=1.0)
        self.play(Indicate(exercise, color=TEAL, scale_factor=1.08), run_time=0.9)
        self.wait(1.4)


SCENE_CLASSES = [
    BallHook,
    Symmetry,
    MainExample,
    FindH,
    FindK,
    Roots,
    ShortcutDelta,
    ReverseBall,
    Summary,
]
