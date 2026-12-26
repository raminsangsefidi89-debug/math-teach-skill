"""ویدیوی درس «مشتق و خط مماس» — آموزش ریاضی فارسی

یک منحنی، دو نقطه، یک خط قاطع که آرام‌آرام مماس می‌شود و در پایان فرمول مشتق.
همان زبان بصری ویدیوی معرفی: کاغذ گرم، سبز-آبی، اُخرایی و نقطهٔ طلایی همیشگی.

رندر: Manim Community. گویندگی محلی (Chatterbox فارسی، صدای voice1) و زیرنویس
در build.py اضافه می‌شوند؛ بازهٔ صحنه‌ها از طول واقعی صدا می‌آید.
"""

from __future__ import annotations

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

config.background_color = PAPER

REPO_ROOT = Path(__file__).resolve().parents[3]
FONT_DIR = os.environ.get("INTRO_FONT_DIR", str(REPO_ROOT / "video" / "intro" / "fonts"))
FONT_NAME = os.environ.get("INTRO_FONT", "Vazirmatn")

FRAME_W = config.frame_width
FRAME_H = config.frame_height

# بازه‌ی صحنه‌ها (ثانیه) — پیش‌فرض؛ build.py در صورت نیاز فایل زمان‌بندی
# واقعیِ گویندگی را در LESSON_TIMING می‌دهد تا تصویر و صدا دقیقاً هم‌طول شوند.
DEFAULT_SEG = [(0.0, 6.7), (6.7, 13.4), (13.4, 20.2), (20.2, 27.0), (27.0, 33.8), (33.8, 41.0)]


def _load_timing() -> tuple[list[tuple[float, float]], float]:
    path = os.environ.get("LESSON_TIMING")
    if path:
        try:
            import json

            data = json.loads(Path(path).read_text(encoding="utf-8"))
            seg = [(float(a), float(b)) for a, b in data["seg"]]
            if seg:
                return seg, float(data.get("total", seg[-1][1]))
        except Exception as exc:  # pragma: no cover
            print(f"[warn] زمان‌بندی خوانده نشد ({exc})؛ پیش‌فرض استفاده می‌شود")
    return DEFAULT_SEG, DEFAULT_SEG[-1][1]


SEG, TOTAL = _load_timing()

# ضریب سرعت پویانمایی: با کوتاه‌تر شدن صحنه‌ها از build.py تنظیم می‌شود
SPEED = float(os.environ.get("LESSON_SPEED", "1") or 1)

X_START = 1.0  # نقطهٔ A
H_START = 0.9  # فاصلهٔ اولیهٔ نقطهٔ B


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


class DerivativeTangent(Scene):
    """حدود یک دقیقه: از «شیب در یک نقطه» تا «مشتق = شیب خط مماس»."""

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

    def glow(self, color: str = GOLD, base: float = 0.14, layers: int = 5) -> VGroup:
        halo = VGroup()
        for i in range(layers):
            ratio = (i + 1) / layers
            halo.add(
                Circle(
                    radius=base * (1.25 + 2.1 * ratio),
                    stroke_width=0,
                    fill_color=color,
                    fill_opacity=0.10 * (1 - ratio) ** 1.4,
                )
            )
        core = Dot(radius=base * 0.72, color=color)
        spark = Dot(radius=base * 0.26, color="#fffaf0")
        group = VGroup(halo, core, spark)
        group.set_z_index(5)
        return group

    def attach_breath(self, mob: VGroup, sway: float = 0.09, full: bool = False) -> None:
        parts = list(mob.submobjects)
        state = {"t": 0.0}
        w1 = 2 * PI * 1.4
        w2 = 2 * PI * 2.0

        def updater(m, dt):
            prev = state["t"]
            t = prev + dt
            state["t"] = t
            ratio = (1 + 0.05 * np.sin(t * w2)) / (1 + 0.05 * np.sin(prev * w2))
            for part in parts:
                part.scale(ratio)
            if full:
                m.shift(
                    RIGHT * sway * (np.sin(t * w1) - np.sin(prev * w1))
                    + UP * 0.5 * sway * (np.sin(t * w1 * 1.3) - np.sin(prev * w1 * 1.3))
                )

        mob.add_updater(updater)

    def add_watermark(self) -> None:
        if self.watermark_ready:
            return
        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        pieces = Group()
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))
            logo.scale_to_fit_height(0.44)
            pieces.add(logo)
        name = fa_text("آموزش ریاضی", size=26, color=INK, weight="BOLD")
        name.scale(0.62)
        url = Text(
            "raminsangsefidi89-debug.github.io/math-teach-skill",
            font=FONT_NAME,
            font_size=20,
            color=TEAL,
        ).scale(0.55)
        chip = RoundedRectangle(
            corner_radius=0.12,
            width=4.4,
            height=0.78,
            stroke_width=0,
            fill_color=CREAM,
            fill_opacity=0.86,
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

    def caption(self, text: str, size: int = 34) -> VGroup:
        label = fa_text(text, size=size, color=INK, weight="BOLD")
        try:
            if label.width > 7.8:
                label.scale_to_fit_width(7.8)
        except Exception as exc:  # pragma: no cover
            print(f"[warn] تنظیم عرض زیرنویس ناموفق: {exc}")
        caption = VGroup(label).move_to(np.array([1.55, -3.42, 0.0]))
        caption.set_z_index(15)
        return caption

    def show_caption(self, text: str, previous: VGroup | None = None, size: int = 34) -> VGroup:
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

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self) -> Group:
        self.add_watermark()

        axes = Axes(
            x_range=[-0.4, 2.4, 1],
            y_range=[-0.4, 4.4, 1],
            x_length=6.0,
            y_length=4.9,
            tips=False,
            axis_config={"color": INK, "stroke_opacity": 0.38, "stroke_width": 2},
        )
        axes.move_to(np.array([-3.95, 0.75, 0.0]))

        def pt(x: float) -> np.ndarray:
            return axes.c2p(x, x * x)

        curve = axes.plot(lambda x: x * x, x_range=[0.0, 2.03, 0.01], color=TEAL, stroke_width=5)

        axis_labels = VGroup(
            MathTex("x", color=INK).scale(0.66).move_to(axes.c2p(2.4, 0) + RIGHT * 0.26 + DOWN * 0.26),
            MathTex("y", color=INK).scale(0.66).move_to(axes.c2p(0, 4.35) + LEFT * 0.3 + DOWN * 0.18),
            MathTex("1", color=INK).scale(0.5).move_to(axes.c2p(1, 0) + DOWN * 0.24),
            MathTex("1", color=INK).scale(0.5).move_to(axes.c2p(0, 1) + LEFT * 0.26),
        )

        self.anim(Create(axes), run_time=1.0)
        self.anim(Create(curve), run_time=1.0)
        self.add(axis_labels)

        dot = self.glow(GOLD)
        dot.move_to(pt(X_START))
        self.attach_breath(dot, full=True)
        self.dot = dot
        self.add(dot)

        point_a = MathTex("A", color=SIENNA).scale(0.72)
        place(point_a, pt(X_START) + RIGHT * 0.28 + UP * 0.2)
        self.anim(FadeIn(point_a, scale=1.2), run_time=0.4)

        curve_label = MathTex(r"y = x^2", color=TEAL).scale(0.82)
        curve_label.move_to(axes.c2p(0.42, 3.45) + RIGHT * 0.1)
        self.anim(FadeIn(curve_label, shift=DOWN * 0.15), run_time=0.45)

        cap = self.show_caption("شیب منحنی در نقطهٔ A چقدر است؟")
        self.wait_to(SEG[0][1])
        return Group(axes, curve, axis_labels, point_a, curve_label, cap)

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous: Group) -> Group:
        axes, curve, axis_labels, point_a, curve_label, cap = previous

        def pt(x: float) -> np.ndarray:
            return axes.c2p(x, x * x)

        h = ValueTracker(H_START)

        def xb() -> float:
            return X_START + h.get_value()

        dot_b = self.glow(GOLD, base=0.1)
        dot_b.add_updater(lambda m: m.move_to(pt(xb())))
        self.attach_breath(dot_b, sway=0.04)
        self.add(dot_b)

        point_b = MathTex("B", color=SIENNA).scale(0.72)
        point_b.add_updater(lambda m: m.move_to(pt(xb()) + RIGHT * 0.28 + UP * 0.2))
        self.add(point_b)

        def secant_points(xa: float, xb_: float):
            start, end = pt(xa), pt(xb_)
            direction = end - start
            return start - direction * 0.14, end + direction * 0.26

        s0, s1 = secant_points(X_START, X_START + H_START)
        secant_line = Line(s0, s1, color=SIENNA, stroke_width=4)

        def update_secant(mob):
            start, end = secant_points(X_START, xb())
            mob.put_start_and_end_on(start, end)

        secant_line.add_updater(update_secant)

        def dx_points():
            return pt(X_START), np.array([pt(xb())[0], pt(X_START)[1], 0.0])

        d0, d1 = dx_points()
        dx_line = DashedLine(
            d0, d1, color=INK, stroke_width=1.6, stroke_opacity=0.4, dash_length=0.12
        )
        dx_line.add_updater(lambda m: m.put_start_and_end_on(*dx_points()))
        dy_line = DashedLine(
            d1, pt(X_START + H_START), color=INK, stroke_width=1.6,
            stroke_opacity=0.4, dash_length=0.12,
        )
        dy_line.add_updater(
            lambda m: m.put_start_and_end_on(
                np.array([pt(xb())[0], pt(X_START)[1], 0.0]), pt(xb())
            )
        )

        dx_label = MathTex(r"\Delta x", color=INK).scale(0.62)
        dx_label.add_updater(
            lambda m: m.move_to(
                (pt(X_START) + np.array([pt(xb())[0], pt(X_START)[1], 0.0])) / 2 + DOWN * 0.32
            )
        )
        dy_label = MathTex(r"\Delta y", color=INK).scale(0.62)
        dy_label.add_updater(
            lambda m: m.move_to(
                (np.array([pt(xb())[0], pt(X_START)[1], 0.0]) + pt(xb())) / 2 + RIGHT * 0.42
            )
        )

        self.anim(
            FadeIn(dot_b, scale=0.6),
            FadeIn(point_b, scale=1.2),
            Create(secant_line),
            run_time=1.0,
        )
        self.anim(
            Create(dx_line),
            Create(dy_line),
            FadeIn(dx_label),
            FadeIn(dy_label),
            run_time=0.6,
        )

        slope_box = VGroup(
            MathTex(r"m = \frac{\Delta y}{\Delta x}", color=SIENNA).scale(0.9),
        )
        slope_box.move_to(np.array([3.65, 1.1, 0.0]))
        self.anim(FadeIn(slope_box, shift=LEFT * 0.2), run_time=0.5)

        cap = self.show_caption("دو نقطه روی منحنی؛ خط قاطع از هر دو می‌گذرد", previous=cap)
        self.wait_to(SEG[1][1])
        return Group(
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label, slope_box,
        )

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous: Group) -> Group:
        (
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label, slope_box,
        ) = previous

        live_slope = MathTex(
            r"m = \frac{(x+h)^2 - x^2}{h}", color=INK
        ).scale(0.8)
        live_slope.move_to(np.array([3.65, 0.15, 0.0]))
        self.anim(FadeIn(live_slope, shift=LEFT * 0.2), run_time=0.5)

        value = MathTex(r"= 2x + h", color=TEAL).scale(0.8)
        value.move_to(np.array([3.65, -0.95, 0.0]))

        numeric = DecimalNumber(
            X_START * 2 + H_START,
            num_decimal_places=2,
            color=SIENNA,
            font_size=44,
        )
        numeric.add_updater(
            lambda m: m.set_value(2 * X_START + h.get_value()).move_to(
                np.array([3.9, -2.0, 0.0])
            )
        )
        self.anim(FadeIn(value, shift=LEFT * 0.2), FadeIn(numeric), run_time=0.5)

        cap = self.show_caption("نقطهٔ B را نزدیک می‌آوریم؛ قاطع مماس می‌شود", previous=cap)
        # h آرام‌آرام به صفر می‌رسد؛ با easing تندشونده
        self.anim(h.animate.set_value(0.04), run_time=4.2)
        self.wait_to(SEG[2][1])
        return Group(
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label,
            slope_box, live_slope, value, numeric,
        )

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous: Group) -> Group:
        (
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label,
            slope_box, live_slope, value, numeric,
        ) = previous

        step1 = MathTex(r"\frac{(x+h)^2 - x^2}{h} = \frac{2xh + h^2}{h}", color=INK).scale(0.85)
        step1.move_to(np.array([3.65, 1.75, 0.0]))
        step2 = MathTex(r"= 2x + h", color=TEAL).scale(0.9)
        step2.move_to(np.array([3.65, 0.65, 0.0]))
        step3 = MathTex(r"\xrightarrow{h \to 0}\ 2x", color=SIENNA).scale(0.95)
        step3.move_to(np.array([3.65, -0.55, 0.0]))

        for mob in (slope_box, live_slope, value, numeric):
            mob.clear_updaters()
        self.anim(
            FadeOut(slope_box, shift=LEFT * 0.2),
            FadeOut(live_slope, shift=LEFT * 0.2),
            FadeOut(value, shift=LEFT * 0.2),
            FadeOut(numeric, shift=LEFT * 0.2),
            run_time=0.5,
        )
        self.anim(Write(step1), run_time=1.0)
        self.anim(Write(step2), run_time=0.7)
        self.anim(Write(step3), run_time=0.8)

        cap = self.show_caption("حد که بگیریم، شیب مماس دو ایکس می‌شود", previous=cap)
        self.wait_to(SEG[3][1])
        return Group(
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label,
            step1, step2, step3,
        )

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous: Group) -> Group:
        (
            axes, curve, axis_labels, point_a, curve_label, cap,
            h, dot_b, point_b, secant_line, dx_line, dy_line, dx_label, dy_label,
            step1, step2, step3,
        ) = previous

        for mob in (secant_line, dx_line, dy_line, dx_label, dy_label, dot_b, point_b):
            mob.clear_updaters()
        self.anim(
            FadeOut(secant_line),
            FadeOut(dx_line),
            FadeOut(dy_line),
            FadeOut(dx_label),
            FadeOut(dy_label),
            FadeOut(dot_b, scale=0.5),
            FadeOut(point_b, scale=0.5),
            FadeOut(step1, shift=LEFT * 0.2),
            FadeOut(step2, shift=LEFT * 0.2),
            FadeOut(step3, shift=LEFT * 0.2),
            run_time=0.8,
        )

        tangent = axes.plot(lambda x: 2 * x - 1, x_range=[0.2, 2.0, 0.01], color=GOLD, stroke_width=5)
        tangent_eq = MathTex(r"y = 2x - 1", color=SIENNA).scale(0.95)
        tangent_eq.move_to(np.array([3.7, 1.25, 0.0]))
        slope_now = MathTex(r"m = 2", color=TEAL).scale(1.0)
        slope_now.move_to(np.array([3.7, 0.2, 0.0]))
        point_txt = MathTex(r"A(1,\,1)", color=INK).scale(0.8)
        point_txt.move_to(np.array([3.7, -0.75, 0.0]))

        self.anim(Create(tangent), run_time=1.0)
        self.anim(FadeIn(tangent_eq, shift=LEFT * 0.2), run_time=0.5)
        self.anim(FadeIn(slope_now, shift=LEFT * 0.2), FadeIn(point_txt, shift=LEFT * 0.2), run_time=0.5)

        cap = self.show_caption("خط مماس در نقطهٔ A: شیب دو، معادله ایگرگ مساوی دو ایکس منهای یک", previous=cap, size=30)
        self.wait_to(SEG[4][1])
        return Group(axes, curve, axis_labels, point_a, curve_label, cap, tangent, tangent_eq, slope_now, point_txt)

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous: Group) -> None:
        axes, curve, axis_labels, point_a, curve_label, cap, tangent, tangent_eq, slope_now, point_txt = previous

        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        logo = None
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))
            logo.scale_to_fit_height(1.5)
            logo.move_to(np.array([0.0, 1.75, 0.0]))
            logo.set_z_index(6)

        summary = fa_text("مشتق، شیب خط مماس است", size=48, color=INK, weight="BOLD")
        summary.move_to(np.array([0.0, 0.35, 0.0]))
        formula = MathTex(r"f'(x) = \lim_{h \to 0}\frac{f(x+h) - f(x)}{h}", color=TEAL).scale(1.0)
        formula.move_to(np.array([0.0, -0.85, 0.0]))
        hint = fa_text("درس کامل و تمرین در سایت", size=26, color=SIENNA, weight="BOLD").scale(0.85)
        hint.move_to(np.array([0.0, -2.3, 0.0]))

        self.anim(
            FadeOut(axes),
            FadeOut(curve),
            FadeOut(axis_labels),
            FadeOut(point_a),
            FadeOut(curve_label),
            FadeOut(tangent),
            FadeOut(tangent_eq),
            FadeOut(slope_now),
            FadeOut(point_txt),
            FadeOut(cap),
            FadeOut(self.dot, scale=0.4),
            run_time=0.9,
        )
        if logo is not None:
            self.anim(FadeIn(logo, scale=0.8), run_time=0.6)
        self.anim(FadeIn(summary, shift=UP * 0.2), run_time=0.6)
        self.anim(FadeIn(formula, shift=UP * 0.15), run_time=0.6)
        self.anim(FadeIn(hint, shift=UP * 0.1), run_time=0.5)
        self.wait_to(TOTAL)

    # ------------------------------------------------------------------ اجرا

    def construct(self) -> None:
        part1 = self.part_one()
        part2 = self.part_two(part1)
        part3 = self.part_three(part2)
        part4 = self.part_four(part3)
        part5 = self.part_five(part4)
        self.part_six(part5)
        self.wait_to(TOTAL)
