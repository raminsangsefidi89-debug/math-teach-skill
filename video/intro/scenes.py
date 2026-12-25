"""ویدیوی معرفی صفحه‌ی اصلی — آموزش ریاضی فارسی

یک صحنه‌ی پیوسته‌ی ۳۰ ثانیه‌ای: یک نقطه‌ی نورانی در همه‌ی صحنه‌ها می‌ماند و
صحنه‌ها را با دگردیسی به هم وصل می‌کند (بدون کات ناگهانی).

رندر: Manim Community. صدا و زیرنویس توسط build.py اضافه می‌شوند.

این فایل عمداً فقط از شکل‌های ساده‌ی Manim استفاده می‌کند تا رندر در CI پایدار بماند.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from manim import *

# ---------------------------------------------------------------------------
# تنظیمات پایه: رنگ‌ها و فونت خود سایت
# ---------------------------------------------------------------------------

PAPER = "#f6f1e7"      # --bg-canvas
CREAM = "#fcf9f3"      # --bg-surface
INK = "#241f1a"        # --text-primary
TEAL = "#2b5c59"       # --accent-primary
TEAL_SOFT = "#e3eeec"  # --accent-soft
SIENNA = "#8a4f20"     # --warm-accent
GOLD = "#d9a441"
DARK = "#12100e"

config.background_color = PAPER

REPO_ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = os.environ.get("INTRO_FONT_DIR", str(REPO_ROOT / "video" / "intro" / "fonts"))
FONT_NAME = os.environ.get("INTRO_FONT", "Vazirmatn")

FRAME_W = config.frame_width
FRAME_H = config.frame_height

# زمان‌بندی صحنه‌ها (ثانیه) — مطابق فیلم‌نامه
SCENE_WINDOWS = [
    (0.0, 4.0),
    (4.0, 9.0),
    (9.0, 15.0),
    (15.0, 21.0),
    (21.0, 25.0),
    (25.0, 30.0),
]

# ناحیه‌ی ریاضی مشترک صحنه‌های ۲ و ۳ (تا موج بین دو صحنه نپرد)
SINE_X0 = -0.35
SINE_XS = 0.92      # مقیاس افقی: ۲π → ~۵٫۸ واحد
SINE_Y0 = 0.15
SINE_AMP = 1.25
CIRCLE_C = np.array([-4.05, SINE_Y0, 0.0])
CIRCLE_R = 1.25


def sine_point(theta: float) -> np.ndarray:
    """نقطه‌ی موج سینوسی: y = sin(θ) دقیقاً برابر تصویر عمودی شعاع دوار است."""
    return np.array([SINE_X0 + theta * SINE_XS, SINE_Y0 + SINE_AMP * np.sin(theta), 0.0])


def ramp(t: float) -> float:
    """آرام شروع می‌شود و انتهای انیمیشن تند می‌شود (ease-in).

    خواستهٔ کارفرما: حرکت‌ها نرم شروع شوند و «یهو» سرعت بگیرند؛ این تابع همان
    حس را به همهٔ انیمیشن‌ها می‌دهد و برخلاف linear هیچ پرشی در شروع ندارد.
    """
    return float(np.clip(t, 0.0, 1.0)) ** 1.8


def register_vazirmatn() -> None:
    """فونت وزیرمتن را به Pango معرفی می‌کند (در CI از woff2 ساخته می‌شود)."""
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


def place(mobject, point) -> Mobject:
    """جابه‌جایی مقاوم: اگر آبجکت خالی باشد رندر نمی‌شکند."""
    try:
        mobject.move_to(np.array(point, dtype=float))
    except Exception as exc:  # pragma: no cover
        print(f"[warn] جابه‌جایی ناموفق: {exc}")
    return mobject


def fa_text(text: str, size: int = 40, color: str = INK, weight: str = "NORMAL") -> Text:
    """متن فارسی با فونت سایت.

    Pango برای برخی رشته‌های کوتاه هندسه‌ی خالی برمی‌گرداند؛ این‌جا چند حالت
    جایگزین امتحان می‌شود تا متن همیشه دیده شود.
    """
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
    # آخرین تلاش: اندازه‌ی بزرگ‌تر و کوچک‌کردن
    mob = Text(text, font=FONT_NAME, font_size=int(size * 2), color=color, weight=weight)
    try:
        if mob.width > 0.001:
            return mob.scale(0.5)
    except Exception:  # pragma: no cover
        pass
    print(f"[warn] متن رندر نشد: {text!r}")
    return Text(text, font="DejaVu Sans", font_size=size, color=color)


class Intro(Scene):
    """سی ثانیه، شش صحنه، یک نقطه‌ی روشن که همه‌جا حاضر است."""

    # ---------------------------------------------------------------- ابزارها

    def setup(self) -> None:
        self.clock = 0.0
        self.watermark_ready = False

    def tempo(self) -> float:
        """ضریب سرعت: صحنه‌های اول آرام، هرچه به آخر می‌رسیم تندتر."""
        progress = min(1.0, max(0.0, self.clock / SCENE_WINDOWS[-1][1]))
        return 0.95 - 0.4 * progress

    def anim(self, *anims, run_time: float = 1.0, rate_func=None, **kwargs):
        rt = max(0.18, run_time * self.tempo())
        kw = dict(kwargs)
        kw["rate_func"] = ramp if rate_func is None else rate_func
        self.play(*anims, run_time=rt, **kw)
        self.clock += rt

    def wait_to(self, moment: float) -> None:
        """تا لحظه‌ی مشخص‌شده از تایم‌لاین صبر می‌کند."""
        remaining = moment - self.clock
        if remaining > 1e-3:
            self.wait(remaining)
        self.clock = max(self.clock, moment)

    def glow(self, color: str = GOLD, base: float = 0.13, layers: int = 6) -> VGroup:
        halo = VGroup()
        for i in range(layers):
            ratio = (i + 1) / layers
            halo.add(
                Circle(
                    radius=base * (1.25 + 2.1 * ratio),
                    stroke_width=0,
                    fill_color=color,
                    fill_opacity=0.07 * (1 - ratio) ** 1.5,
                )
            )
        core = Dot(radius=base * 0.72, color=color)
        spark = Dot(radius=base * 0.26, color="#fffaf0")
        group = VGroup(halo, core, spark)
        group.set_z_index(5)
        return group

    def attach_dot_breath(
        self,
        sway: float = 0.16,
        sway_hz: float = 1.5,
        pulse: float = 0.055,
        pulse_hz: float = 2.1,
    ) -> None:
        """نقطهٔ زرد نفس می‌کشد و آرام تاب می‌خورد.

        از مقیاس و جابه‌جایی نسبی استفاده می‌کند تا با بزرگ/کوچک‌شدن‌های بعدی
        نقطه و با updaterهای موقعیت در صحنه‌های ۲ و ۳ تعارض نداشته باشد.
        """
        state = getattr(self, "_breath", None)
        if state is None:
            state = {"t": 0.0}
            self._breath = state
        parts = list(self.dot.submobjects)
        w1 = 2 * PI * sway_hz
        w2 = 2 * PI * pulse_hz

        def updater(mob, dt):
            prev_t = state["t"]
            t = prev_t + dt
            state["t"] = t
            ratio = (1.0 + pulse * np.sin(t * w2)) / (1.0 + pulse * np.sin(prev_t * w2))
            for part in parts:
                part.scale(ratio)
            dx = sway * (np.sin(t * w1) - np.sin(prev_t * w1))
            dy = 0.55 * sway * (
                np.sin(t * w1 * 1.37 + 1.0) - np.sin(prev_t * w1 * 1.37 + 1.0)
            )
            mob.shift(RIGHT * dx + UP * dy)

        self.dot.add_updater(updater)

    def add_watermark(self) -> None:
        """لوگو و آدرس سایت، کوچک و همیشگی، پایین سمت چپ فریم."""
        if self.watermark_ready:
            return
        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        # Group و نه VGroup: ImageMobject از نوع VMobject نیست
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
        # دوربین صحنه هرگز حرکت نمی‌کند، پس افزودن معمولی هم لوگو را سر جایش نگه می‌دارد
        self.add(watermark)
        self.watermark_ready = True
        self.watermark = watermark

    def show_caption(self, mobject: Mobject, previous: Mobject | None = None) -> Mobject:
        """زیرنویس صحنه در پایین کادر، دور از لوگو؛ تعویض نرم و بدون کات."""
        mobject.set_max_width(FRAME_W * 0.60)
        mobject.move_to(np.array([1.25, -FRAME_H / 2 + 0.62, 0.0]))
        mobject.set_z_index(6)
        if previous is not None:
            self.anim(
                FadeOut(previous, shift=UP * 0.2),
                FadeIn(mobject, shift=UP * 0.2),
                run_time=0.5,
            )
        else:
            self.anim(FadeIn(mobject, shift=UP * 0.2), run_time=0.45)
        return mobject

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self) -> VGroup:
        """تاریکی؛ یک نقطه روشن می‌شود و خط می‌کشد."""
        dark = Rectangle(
            width=FRAME_W + 2,
            height=FRAME_H + 2,
            stroke_width=0,
            fill_color=DARK,
            fill_opacity=1,
        ).set_z_index(-5)
        self.add(dark)
        self.add_watermark()

        self.dot = self.glow(GOLD)
        self.dot.move_to(ORIGIN).scale(0.25).set_opacity(0.05)
        self.add(self.dot)
        self.attach_dot_breath()
        # روشن شدن آرام نقطه در تاریکی
        self.anim(self.dot.animate.scale(4.0).set_opacity(1.0), run_time=1.0)

        # خط از نقطه کشیده می‌شود و نقطه همراه آن می‌رود
        line = Line(ORIGIN, RIGHT * 3.4, color=TEAL, stroke_width=6).set_z_index(3)
        self.anim(GrowFromPoint(line, ORIGIN), run_time=1.0)
        self.anim(self.dot.animate.move_to(RIGHT * 3.4), run_time=0.7)

        # تاریکی جای خود را به کاغذ گرم سایت می‌دهد (گذار نرم)
        self.anim(dark.animate.set_fill(CREAM, opacity=1), run_time=0.55)

        caption = self.show_caption(fa_text("همه‌چیز از یک نقطه شروع می‌شود", size=42, weight="BOLD"))
        self.wait_to(SCENE_WINDOWS[0][1])
        return VGroup(line, caption)

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous: VGroup) -> VGroup:
        """خط دور می‌زند و دایره می‌شود؛ شعاع می‌چرخد و موج سینوسی می‌سازد."""
        line, old_caption = previous

        circle = Circle(radius=CIRCLE_R, color=TEAL, stroke_width=5).move_to(CIRCLE_C)

        # خط به دایره دگردیسی می‌شود؛ نقطه روی محیط می‌ماند
        self.anim(
            FadeOut(line),
            Create(circle),
            self.dot.animate.move_to(circle.point_at_angle(0)),
            FadeOut(old_caption, shift=UP * 0.2),
            run_time=1.1,
        )

        theta = ValueTracker(0.0)

        # نقطه‌ی همیشگی، روی محیط دایره می‌چرخد
        self.dot.add_updater(
            lambda mob: mob.move_to(circle.point_at_angle(theta.get_value()))
        )

        radius = always_redraw(
            lambda: Line(
                circle.get_center(),
                circle.point_at_angle(theta.get_value()),
                color=GOLD,
                stroke_width=4,
            )
        )
        wave = always_redraw(self._wave_partial(theta))
        bridge = always_redraw(
            lambda: DashedLine(
                circle.point_at_angle(theta.get_value()),
                sine_point(theta.get_value()),
                color=GOLD,
                stroke_width=1.6,
                stroke_opacity=0.55,
                dash_length=0.12,
            )
        )
        axis = Line(
            np.array([SINE_X0 - 0.2, SINE_Y0, 0.0]),
            np.array([SINE_X0 + 2 * PI * SINE_XS + 0.4, SINE_Y0, 0.0]),
            color=INK,
            stroke_width=2,
            stroke_opacity=0.35,
        )

        self.add(radius, wave, bridge)
        self.anim(Create(axis), run_time=0.4)
        # چرخش کامل شعاع: موج دقیقاً تصویر عمودی همان دوران است
        self.anim(theta.animate.set_value(2 * PI), run_time=2.6, rate_func=linear)
        self.dot.clear_updaters()
        self.attach_dot_breath(sway=0.1)

        caption = self.show_caption(fa_text("یک دایره، یک موج می‌سازد", size=42, weight="BOLD"))
        self.wait_to(SCENE_WINDOWS[1][1])
        # theta از نوع ValueTracker است و VMobject نیست؛ پس Group
        return Group(circle, axis, wave, radius, bridge, caption, theta)

    def _wave_partial(self, theta: ValueTracker):
        def build() -> VMobject:
            value = theta.get_value()
            if value <= 1e-3:
                # یک نقطه‌ی نامرئی، نه آبجکت خالی (بعضی محاسبات هندسی روی آبجکت خالی می‌شکند)
                return Dot(point=sine_point(0.0), radius=0.001, fill_opacity=0.0, stroke_width=0)
            return ParametricFunction(
                sine_point,
                t_range=[0.0, min(value, 2 * PI)],
                color=TEAL,
                stroke_width=5,
            ).set_z_index(4)

        return build

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous: VGroup) -> VGroup:
        """موج روی محور مختصات می‌نشیند و خط مماس روی آن سُر می‌خورد."""
        circle, axis, wave, radius, bridge, old_caption, theta = previous

        for mob in (wave, radius, bridge):
            mob.clear_updaters()

        y_axis = Line(
            np.array([SINE_X0 - 0.2, SINE_Y0 - 1.75, 0.0]),
            np.array([SINE_X0 - 0.2, SINE_Y0 + 1.75, 0.0]),
            color=INK,
            stroke_width=2,
            stroke_opacity=0.35,
        )
        ticks = VGroup()
        for k in (1, 2, 3, 4):
            x = sine_point(k * PI / 2)[0]
            ticks.add(
                Line(
                    np.array([x, SINE_Y0 - 0.07, 0.0]),
                    np.array([x, SINE_Y0 + 0.07, 0.0]),
                    color=INK,
                    stroke_width=2,
                    stroke_opacity=0.45,
                )
            )
        labels = VGroup(
            MathTex(r"\frac{\pi}{2}", font_size=24, color=INK).move_to(
                np.array([sine_point(PI / 2)[0], SINE_Y0 - 0.36, 0.0])
            ),
            MathTex(r"\pi", font_size=24, color=INK).move_to(
                np.array([sine_point(PI)[0], SINE_Y0 - 0.36, 0.0])
            ),
            MathTex(r"\frac{3\pi}{2}", font_size=24, color=INK).move_to(
                np.array([sine_point(3 * PI / 2)[0], SINE_Y0 - 0.36, 0.0])
            ),
            MathTex(r"2\pi", font_size=24, color=INK).move_to(
                np.array([sine_point(2 * PI)[0], SINE_Y0 - 0.36, 0.0])
            ),
            MathTex(r"y=\sin x", font_size=30, color=TEAL).move_to(
                np.array([SINE_X0 + 4.6, SINE_Y0 + 1.5, 0.0])
            ),
        )

        self.anim(
            FadeOut(circle, scale=0.7),
            FadeOut(radius),
            FadeOut(bridge),
            FadeOut(old_caption, shift=UP * 0.2),
            Create(y_axis),
            FadeIn(ticks),
            FadeIn(labels),
            run_time=1.2,
        )

        # خط مماس: مشتق y = sin x برابر cos x است و شیبِ نمایش‌داده‌شده هم با
        # مقیاس محورها هم‌خوان می‌شود تا خط واقعاً بر منحنی مماس بماند.
        x0 = ValueTracker(0.35)

        def tangent() -> Line:
            value = x0.get_value()
            point = sine_point(value)
            direction = np.array([1.0, SINE_AMP * np.cos(value) / SINE_XS, 0.0])
            direction = direction / np.linalg.norm(direction)
            return Line(
                point - direction * 1.05,
                point + direction * 1.05,
                color=SIENNA,
                stroke_width=4,
            ).set_z_index(6)

        tangent_line = always_redraw(tangent)
        slope_label = always_redraw(
            lambda: MathTex(
                r"m=\cos x = %.2f" % np.cos(x0.get_value()),
                font_size=28,
                color=SIENNA,
            ).move_to(np.array([SINE_X0 + 4.3, SINE_Y0 + 0.95, 0.0]))
        )

        self.dot.add_updater(lambda mob: mob.move_to(sine_point(x0.get_value())))
        self.add(tangent_line, slope_label)
        self.anim(x0.animate.set_value(2 * PI - 0.45), run_time=2.5)
        self.dot.clear_updaters()
        self.attach_dot_breath()

        caption = self.show_caption(fa_text("تغییر را می‌شود دید", size=42, weight="BOLD"))
        self.wait_to(SCENE_WINDOWS[2][1])
        for mob in (tangent_line, slope_label):
            mob.clear_updaters()
        return Group(
            axis, y_axis, ticks, labels, wave, tangent_line, slope_label, caption, x0
        )

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous: VGroup) -> VGroup:
        """سه مربع فیثاغورس؛ مساحت‌ها جابه‌جا می‌شوند (۳-۴-۵)."""
        axis, y_axis, ticks, labels, wave, tangent_line, slope_label, old_caption, x0 = previous

        self.anim(
            FadeOut(VGroup(axis, y_axis, ticks, labels, wave, tangent_line, slope_label)),
            FadeOut(old_caption, shift=UP * 0.2),
            run_time=1.0,
        )

        unit = 0.52
        shift = LEFT * 0.5 + DOWN * 0.85
        A = np.array([0.0, 0.0, 0.0]) + shift
        B = np.array([3 * unit, 0.0, 0.0]) + shift
        C = np.array([0.0, 4 * unit, 0.0]) + shift

        triangle = Polygon(A, B, C, color=INK, stroke_width=4, fill_color=CREAM, fill_opacity=0.92)
        right_angle = Polygon(
            A + RIGHT * 0.2,
            A + RIGHT * 0.2 + UP * 0.2,
            A + UP * 0.2,
            color=INK,
            stroke_width=1.6,
            stroke_opacity=0.55,
        )

        sq_a = Polygon(
            A,
            B,
            B + DOWN * 3 * unit,
            A + DOWN * 3 * unit,
            color=TEAL,
            stroke_width=3,
            fill_color=TEAL,
            fill_opacity=0.16,
        )
        sq_b = Polygon(
            A,
            C,
            C + LEFT * 4 * unit,
            A + LEFT * 4 * unit,
            color=SIENNA,
            stroke_width=3,
            fill_color=SIENNA,
            fill_opacity=0.14,
        )
        outward = np.array([4.0, 3.0, 0.0]) * unit
        sq_c = Polygon(
            B,
            C,
            C + outward,
            B + outward,
            color=GOLD,
            stroke_width=3,
            fill_color=GOLD,
            fill_opacity=0.13,
        )

        label_a = MathTex(r"a^2", font_size=32, color=TEAL).move_to((A + B) / 2 + DOWN * 1.5 * unit)
        label_b = MathTex(r"b^2", font_size=32, color=SIENNA).move_to((A + C) / 2 + LEFT * 2.0 * unit)
        label_c = MathTex(r"c^2", font_size=32, color="#a97c20").move_to((B + C) / 2 + outward * 0.5)

        self.anim(Create(triangle), Create(right_angle), Create(sq_a), Create(sq_b), run_time=1.0)
        self.anim(Create(sq_c), FadeIn(label_a), FadeIn(label_b), FadeIn(label_c), run_time=0.8)
        place(self.dot, sq_c.get_center())

        # شبکه‌ی واحد: ۹ = ۳×۳ و ۱۶ = ۴×۴ داخل مربع وتر ۲۵ = ۵×۵
        cells_small = VGroup()
        for i in range(3):
            for j in range(3):
                cells_small.add(
                    Square(
                        side_length=unit * 0.92,
                        color=TEAL,
                        stroke_width=0.8,
                        fill_color=TEAL,
                        fill_opacity=0.32,
                    ).move_to(
                        np.array(
                            [
                                A[0] + (i + 0.5) * unit,
                                A[1] - (j + 0.5) * unit,
                                0.0,
                            ]
                        )
                    )
                )
        cells_medium = VGroup()
        for i in range(4):
            for j in range(4):
                cells_medium.add(
                    Square(
                        side_length=unit * 0.92,
                        color=SIENNA,
                        stroke_width=0.8,
                        fill_color=SIENNA,
                        fill_opacity=0.32,
                    ).move_to(
                        np.array(
                            [
                                A[0] - (i + 0.5) * unit,
                                A[1] + (j + 0.5) * unit,
                                0.0,
                            ]
                        )
                    )
                )

        dir_h = (C - B) / np.linalg.norm(C - B)
        dir_v = outward / np.linalg.norm(outward)
        cells_big = VGroup()
        for i in range(5):
            for j in range(5):
                pos = B + dir_h * ((i + 0.5) * unit) + dir_v * ((j + 0.5) * unit)
                tone = TEAL if i + j * 5 < 9 else SIENNA
                cells_big.add(
                    Square(
                        side_length=unit * 0.92,
                        color=tone,
                        stroke_width=0.8,
                        fill_color=tone,
                        fill_opacity=0.28,
                    )
                    .move_to(pos)
                    .rotate(np.arctan2(dir_h[1], dir_h[0]))
                )

        equation = VGroup(
            MathTex(r"3^2", font_size=34, color=TEAL),
            MathTex(r"+", font_size=34, color=INK),
            MathTex(r"4^2", font_size=34, color=SIENNA),
            MathTex(r"=", font_size=34, color=INK),
            MathTex(r"5^2", font_size=34, color="#a97c20"),
            MathTex(r"\Rightarrow\;9+16=25", font_size=34, color=INK),
        ).arrange(RIGHT, buff=0.14)
        equation.scale(0.95).move_to(np.array([4.15, 2.85, 0.0]))

        # جابه‌جایی مساحت‌ها: ۹ واحد و ۱۶ واحد داخل مربع ۲۵ واحدی
        self.anim(FadeIn(cells_small), FadeIn(cells_medium), run_time=0.9)
        self.anim(
            ReplacementTransform(cells_small, cells_big[:9]),
            ReplacementTransform(cells_medium, cells_big[9:25]),
            run_time=1.1,
            rate_func=smooth,
        )
        self.anim(FadeIn(equation, shift=UP * 0.2), run_time=0.5)

        caption = self.show_caption(fa_text("فرمول را حفظ نکن، ببینش", size=42, weight="BOLD"))
        self.dot.move_to(sq_c.get_center())
        self.wait_to(SCENE_WINDOWS[3][1])
        return VGroup(
            triangle,
            right_angle,
            sq_a,
            sq_b,
            sq_c,
            label_a,
            label_b,
            label_c,
            cells_big,
            equation,
            caption,
        )

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous: VGroup) -> VGroup:
        """شکل‌ها به کارت‌های مبحث‌های سایت تبدیل می‌شوند."""
        (
            triangle,
            right_angle,
            sq_a,
            sq_b,
            sq_c,
            label_a,
            label_b,
            label_c,
            cells_big,
            equation,
            old_caption,
        ) = previous

        self.anim(
            FadeOut(
                VGroup(
                    triangle,
                    right_angle,
                    sq_a,
                    sq_b,
                    sq_c,
                    label_a,
                    label_b,
                    label_c,
                    cells_big,
                    equation,
                ),
                shift=DOWN * 0.3,
                scale=0.92,
            ),
            FadeOut(old_caption, shift=UP * 0.2),
            run_time=0.9,
        )

        # متن‌ها بیرون از تابع ساخته می‌شوند (ساخت متن درون تابع تودرتو در Manim
        # می‌تواند هندسه‌ی خالی برگرداند؛ این‌جا اندازه‌گیری و گزارش می‌شود).
        badge_labels = [
            fa_text("مبحث: جبر و توابع", size=22, color=TEAL),
            fa_text("مبحث: توابع و نمودار", size=22, color="#6e6256"),
            fa_text("مبحث: مثلثات", size=22, color="#6e6256"),
        ]
        state_labels = [
            fa_text("آماده‌ی مطالعه", size=22, color=SIENNA),
            fa_text("به‌زودی منتشر می‌شود", size=22, color="#6e6256"),
            fa_text("به‌زودی منتشر می‌شود", size=22, color="#6e6256"),
        ]
        titles = [
            "معادله درجه دوم و رأس سهمی",
            "تابع خطی و شیب",
            "موج سینوسی و دامنه",
        ]
        title_labels = [fa_text(title, size=20, color=INK, weight="BOLD") for title in titles]
        for label in badge_labels + state_labels + title_labels:
            try:
                print(f"[info] label width={label.width:.3f} points={len(label.points)}")
            except Exception as exc:  # pragma: no cover
                print(f"[warn] اندازه‌گیری متن ناموفق: {exc}")

        def make_card(index: int, ready: bool) -> VGroup:
            card = RoundedRectangle(
                corner_radius=0.16,
                width=3.15,
                height=1.95,
                stroke_color=TEAL if ready else "#c9bda9",
                stroke_width=2.2,
                fill_color=CREAM,
                fill_opacity=1.0,
            )
            badge = RoundedRectangle(
                corner_radius=0.12,
                width=1.55,
                height=0.34,
                stroke_width=0,
                fill_color=TEAL_SOFT if ready else "#efe8da",
                fill_opacity=1.0,
            )
            place(badge, card.get_top() + DOWN * 0.30)
            badge_text = badge_labels[index].scale(0.62)
            place(badge_text, badge.get_center())

            title_text = title_labels[index]
            try:
                if title_text.width > 2.75:
                    title_text.scale_to_fit_width(2.75)
            except Exception as exc:  # pragma: no cover
                print(f"[warn] تنظیم عرض عنوان ناموفق: {exc}")
            place(title_text, card.get_center() + DOWN * 0.02)

            state_text = state_labels[index].scale(0.58)
            place(state_text, card.get_bottom() + UP * 0.28)
            return VGroup(card, badge, badge_text, title_text, state_text)

        cards = VGroup(
            make_card(0, True),
            make_card(1, False),
            make_card(2, False),
        ).arrange(RIGHT, buff=0.36)
        cards.move_to(np.array([0.0, 0.45, 0.0]))
        if cards.width > FRAME_W - 1.4:
            cards.scale((FRAME_W - 1.6) / cards.width)

        place(self.dot, cards.get_top() + UP * 0.42)
        self.dot.scale(0.75)

        self.anim(
            LaggedStart(*[FadeIn(card, shift=UP * 0.35) for card in cards], lag_ratio=0.35),
            run_time=1.4,
        )
        self.anim(Circumscribe(cards[0], color=GOLD, stroke_width=3, buff=0.12), run_time=0.9)

        caption = self.show_caption(
            fa_text("مبحثت را انتخاب کن و با آن بازی کن", size=40, weight="BOLD")
        )
        self.wait_to(SCENE_WINDOWS[4][1])
        return VGroup(cards, caption)

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous: VGroup) -> None:
        """کارت‌ها در نقطه جمع می‌شوند و لوگو شکل می‌گیرد؛ نام و آدرس زیر آن."""
        cards, old_caption = previous

        logo_path = REPO_ROOT / "assets" / "logo" / "logo-3d-transparent.png"
        logo = None
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))
            logo.scale_to_fit_height(2.05)
            logo.move_to(np.array([0.0, 0.85, 0.0]))
            logo.set_z_index(6)

        name = fa_text("آموزش ریاضی", size=52, color=INK, weight="BOLD")
        name.move_to(np.array([0.0, -0.9, 0.0]))
        url = Text(
            "raminsangsefidi89-debug.github.io/math-teach-skill",
            font=FONT_NAME,
            font_size=21,
            color=TEAL,
        )
        url.next_to(name, DOWN, buff=0.22)

        # کارت‌ها در نقطه جمع می‌شوند
        self.anim(
            cards.animate.scale(0.06).move_to(self.dot.get_center()).set_opacity(0.0),
            FadeOut(old_caption, shift=UP * 0.2),
            run_time=1.1,
        )
        self.dot.move_to(np.array([0.0, 0.85, 0.0]))
        self.anim(self.dot.animate.scale(1.4), run_time=0.45)

        if logo is not None:
            self.anim(FadeIn(logo, scale=0.75), FadeOut(self.dot, scale=0.5), run_time=0.9)
        else:
            self.anim(FadeOut(self.dot, scale=0.5), run_time=0.6)

        self.anim(FadeIn(name, shift=UP * 0.2), FadeIn(url, shift=UP * 0.12), run_time=0.7)
        self.show_caption(fa_text("ریاضی را تماشا کن", size=40, weight="BOLD"))
        self.wait_to(SCENE_WINDOWS[5][1])

    # ------------------------------------------------------------------ اجرا

    def construct(self) -> None:
        part1 = self.part_one()
        part2 = self.part_two(part1)
        part3 = self.part_three(part2)
        part4 = self.part_four(part3)
        part5 = self.part_five(part4)
        self.part_six(part5)
        self.wait_to(SCENE_WINDOWS[-1][1])
