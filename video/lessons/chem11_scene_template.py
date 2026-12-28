"""قالب مشترک ویدیوهای «شیمی ۲ — پایهٔ یازدهم، فصل ۱».

هر درس یک فایل ``scenes.py`` کوتاه دارد که فقط ``SPEC`` (متن‌های فارسی و
فرمول‌های نوشتاری) را نگه می‌دارد و کلاس صحنه را از همین قالب می‌سازد.
قالب، شش صحنهٔ استاندارد سری را می‌سازد:

  ۱) کارت سؤال   ۲) ایدهٔ کلیدی   ۳) مثال اول
  ۴) مثال دوم    ۵) کارت پاسخ    ۶) فرمول کلی + هشدارها

متن فرمول‌ها به‌صورت نوشتاری (یونیکد) است، پس این سری به LaTeX نیاز ندارد و
همان فونت فارسی سایت آن‌ها را رندر می‌کند.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
from manim import *  # noqa: F403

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

REPO_ROOT = Path(__file__).resolve().parents[2]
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
            print(f"[warn] زمان‌بندی خوانده نشد ({exc})؛ پیش‌فرض استفاده می‌شود")
    return DEFAULT_SEG, DEFAULT_SEG[-1][1]


SEG, TOTAL = _load_timing()
SPEED = float(os.environ.get("LESSON_SPEED", "1") or 1)


def ramp(t: float) -> float:
    return smooth(t)  # noqa: F405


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


def fa_text(text: str, size: int = 40, color: str = INK, weight: str = "NORMAL") -> Text:  # noqa: F405
    """متن فارسی با فونت سایت؛ با چند حالت جایگزین برای هندسهٔ خالی Pango."""
    for candidate in (text, "\u200f" + text + "\u200f", text + "\u200c", text + "  "):
        mob = Text(candidate, font=FONT_NAME, font_size=size, color=color, weight=weight)  # noqa: F405
        try:
            if mob.width > 0.001:
                return mob
        except Exception:  # pragma: no cover
            pass
    mob = Text(text, font=FONT_NAME, font_size=int(size * 2), color=color, weight=weight)  # noqa: F405
    try:
        if mob.width > 0.001:
            return mob.scale(0.5)
    except Exception:  # pragma: no cover
        pass
    print(f"[warn] متن رندر نشد: {text!r}")
    return Text(text, font="DejaVu Sans", font_size=size, color=color)  # noqa: F405


def fit(mob, width: float = 11.4):
    try:
        if mob.width > width:
            mob.scale_to_fit_width(width)
    except Exception as exc:  # pragma: no cover
        print(f"[warn] تنظیم عرض ناموفق: {exc}")
    return mob


def card(width: float, height: float, color: str = CREAM, opacity: float = 0.95,
         stroke: str | None = None, radius: float = 0.22):
    return RoundedRectangle(  # noqa: F405
        corner_radius=radius, width=width, height=height,
        stroke_width=2.4 if stroke else 0,
        stroke_color=stroke or color, fill_color=color, fill_opacity=opacity,
    )


class ChemScene(Scene):  # noqa: F405
    """شش صحنهٔ استاندارد درس‌های شیمی ۲؛ متن‌ها از ``SPEC`` می‌آیند."""

    SPEC: dict = {}

    def setup(self) -> None:
        register_vazirmatn()
        self.clock = 0.0
        self.watermark_ready = False
        self.stage = self.SPEC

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
        step = 0.62
        dots = VGroup()  # noqa: F405
        y = -FRAME_H / 2 + step / 2
        while y < FRAME_H / 2:
            x = -FRAME_W / 2 + step / 2
            while x < FRAME_W / 2:
                dots.add(Dot(np.array([x, y, 0.0]), radius=0.012, color=INK, fill_opacity=0.10))  # noqa: F405
                x += step
            y += step
        dots.set_z_index(-5)
        self.add(dots)

    def progress(self, index: int) -> None:
        if getattr(self, "_progress", None) is None:
            track = RoundedRectangle(corner_radius=0.03, width=7.4, height=0.055,  # noqa: F405
                                     stroke_width=0, fill_color=INK, fill_opacity=0.10)
            track.move_to(np.array([0.0, -FRAME_H / 2 + 0.16, 0.0]))
            track.set_z_index(12)
            self.add(track)
            self._progress = track
            self._progress_bar = RoundedRectangle(  # noqa: F405
                corner_radius=0.03, width=0.001, height=0.055,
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
        pieces = Group()  # noqa: F405
        if logo_path.exists():
            logo = ImageMobject(str(logo_path))  # noqa: F405
            logo.scale_to_fit_height(0.44)
            pieces.add(logo)
        name = fit(fa_text("آموزش ریاضی", size=26, color=INK, weight="BOLD"), 4.0)
        name.scale(0.62)
        url = Text(  # noqa: F405
            "raminsangsefidi89-debug.github.io/math-teach-skill",
            font=FONT_NAME,
            font_size=20,
            color=TEAL,
        ).scale(0.55)
        chip = RoundedRectangle(  # noqa: F405
            corner_radius=0.12, width=4.4, height=0.78,
            stroke_width=0, fill_color=CREAM, fill_opacity=0.86,
        )
        pieces.add(chip, name, url)
        texts = VGroup(name, url)  # noqa: F405
        texts.arrange(DOWN, buff=0.06, aligned_edge=LEFT)  # noqa: F405
        place(texts, chip.get_center())
        pieces.move_to(np.array([-FRAME_W / 2 + 2.5, -FRAME_H / 2 + 0.62, 0.0]))
        pieces.set_z_index(20)
        self.add(pieces)
        self.watermark = pieces
        self.watermark_ready = True

    def caption(self, text: str, size: int = 32):
        label = fit(fa_text(text, size=size, color=INK, weight="BOLD"), 7.6)
        caption = VGroup(label).move_to(np.array([1.55, -3.42, 0.0]))  # noqa: F405
        caption.set_z_index(15)
        return caption

    def show_caption(self, text: str, previous=None, size: int = 32):
        new = self.caption(text, size=size)
        new.set_opacity(0)
        self.add(new)
        anims = [new.animate.set_opacity(1)]
        if previous is not None:
            anims.append(FadeOut(previous, shift=UP * 0.2))  # noqa: F405
        self.anim(*anims, run_time=0.5)
        if previous is not None:
            self.remove(previous)
        return new

    def heading(self, text: str, size: int = 40, y: float = 3.1):
        head = fit(fa_text(text, size=size, color=INK, weight="BOLD"), 10.6)
        head.move_to(np.array([0.0, y, 0.0]))
        self.anim(FadeIn(head, shift=DOWN * 0.2), run_time=0.6)  # noqa: F405
        return head

    def formula(self, text: str, size: int = 46, color: str = INK, width: float = 9.4):
        """فرمول نوشتاری (یونیکد)؛ بدون LaTeX رندر می‌شود."""
        mob = fa_text(text, size=size, color=color, weight="BOLD")
        return fit(mob, width)

    def carded(self, mob, stroke: str = TEAL, pad_w: float = 1.1, pad_h: float = 0.62):
        shadow = card(mob.width + pad_w, mob.height + pad_h, DARK, 0.07, None)
        shadow.move_to(mob.get_center() + np.array([0.07, -0.09, 0.0]))
        shadow.set_z_index(-2)
        box = card(mob.width + pad_w, mob.height + pad_h, CREAM, 0.96, stroke)
        box.move_to(mob.get_center())
        self.anim(FadeIn(shadow), Create(box), run_time=0.5)  # noqa: F405
        self.anim(Write(mob), run_time=0.85)  # noqa: F405
        underline = Line(  # noqa: F405
            box.get_left() + RIGHT * 0.28, box.get_right() + LEFT * 0.28,  # noqa: F405
            color=GOLD, stroke_width=2.5
        )
        underline.move_to(np.array([box.get_center()[0], box.get_bottom()[1] + 0.10, 0.0]))
        self.anim(GrowFromCenter(underline), run_time=0.45)  # noqa: F405
        return VGroup(box, mob)  # noqa: F405

    # ---------------------------------------------------------------- صحنه ۱

    def part_one(self):
        s = self.stage
        self.add_grid()
        self.add_watermark()
        self.progress(1)
        badge = fit(fa_text(s["badge"], size=28, color=SIENNA, weight="BOLD"), 10.8)
        badge.move_to(np.array([0.0, 2.15, 0.0]))
        title = fit(fa_text(s["title"], size=56, color=INK, weight="BOLD"), 11.0)
        title.next_to(badge, DOWN, buff=0.45)  # noqa: F405
        question = fit(fa_text(s["question"], size=30, color=TEAL), 10.4)
        question.next_to(title, DOWN, buff=0.5)  # noqa: F405
        rule = Line(LEFT * 3.2, RIGHT * 3.2, color=GOLD, stroke_width=5)  # noqa: F405
        rule.next_to(question, DOWN, buff=0.45)  # noqa: F405
        group = VGroup(badge, title, question, rule)  # noqa: F405

        self.anim(FadeIn(badge, shift=DOWN * 0.25), run_time=0.7)  # noqa: F405
        self.anim(FadeIn(title, shift=DOWN * 0.35), run_time=0.9)  # noqa: F405
        self.anim(FadeIn(question, shift=UP * 0.2), run_time=0.8)  # noqa: F405
        self.anim(Create(rule), run_time=0.6)  # noqa: F405
        caption = self.show_caption(s["caption1"])
        self.wait_to(SEG[0][1])
        group.add(caption)
        return group

    # ---------------------------------------------------------------- صحنه ۲

    def part_two(self, previous):
        s = self.stage
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)  # noqa: F405
        self.progress(2)
        head = self.heading(s["idea_title"])

        lines = VGroup()  # noqa: F405
        for text, size in s["idea_lines"]:
            line = fit(fa_text(text, size=size, color=INK), 10.4)
            lines.add(line)
        lines.arrange(DOWN, buff=0.45, aligned_edge=RIGHT)  # noqa: F405
        lines.move_to(np.array([0.0, 1.45, 0.0]))
        for line in lines:
            self.anim(FadeIn(line, shift=UP * 0.15), run_time=0.45)  # noqa: F405

        formula = self.formula(s["idea_math"], size=44, color=TEAL, width=9.0)
        formula.move_to(np.array([0.0, -1.15, 0.0]))
        boxed = self.carded(formula, TEAL)

        caption = self.show_caption(s["caption2"])
        self.wait_to(SEG[1][1])
        return VGroup(head, lines, boxed, caption)  # noqa: F405

    # ---------------------------------------------------------------- صحنه ۳

    def part_three(self, previous):
        s = self.stage
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)  # noqa: F405
        self.progress(3)
        head = self.heading(s["step1_title"])

        label = fit(fa_text(s["step1_label"], size=29, color=SIENNA, weight="BOLD"), 10.2)
        label.move_to(np.array([0.0, 1.55, 0.0]))
        self.anim(FadeIn(label, shift=DOWN * 0.15), run_time=0.45)  # noqa: F405

        first = self.formula(s["step1_math"], size=52, color=INK, width=10.0)
        first.move_to(np.array([0.0, 0.15, 0.0]))
        boxed = self.carded(first, TEAL)

        note = fit(fa_text(s["step1_note"], size=27, color=TEAL), 10.2)
        note.move_to(np.array([0.0, -1.5, 0.0]))
        self.anim(FadeIn(note, shift=UP * 0.12), run_time=0.45)  # noqa: F405

        caption = self.show_caption(s["caption3"])
        self.wait_to(SEG[2][1])
        return VGroup(head, label, boxed, note, caption)  # noqa: F405

    # ---------------------------------------------------------------- صحنه ۴

    def part_four(self, previous):
        s = self.stage
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)  # noqa: F405
        self.progress(4)
        head = self.heading(s["step2_title"])

        label = fit(fa_text(s["step2_label"], size=29, color=SIENNA, weight="BOLD"), 10.2)
        label.move_to(np.array([0.0, 1.55, 0.0]))
        self.anim(FadeIn(label, shift=DOWN * 0.15), run_time=0.45)  # noqa: F405

        second = self.formula(s["step2_math"], size=50, color=INK, width=10.2)
        second.move_to(np.array([0.0, 0.2, 0.0]))
        self.anim(Write(second), run_time=1.0)  # noqa: F405

        note = fit(fa_text(s["step2_note"], size=27, color=TEAL), 10.2)
        note.move_to(np.array([0.0, -1.55, 0.0]))
        self.anim(FadeIn(note, shift=UP * 0.12), run_time=0.45)  # noqa: F405

        caption = self.show_caption(s["caption4"])
        self.wait_to(SEG[3][1])
        return VGroup(head, label, second, note, caption)  # noqa: F405

    # ---------------------------------------------------------------- صحنه ۵

    def part_five(self, previous):
        s = self.stage
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)  # noqa: F405
        self.progress(5)
        head = self.heading(s["answer_title"], y=3.15)

        answer = fit(fa_text(s["answer"], size=40, color=CREAM, weight="BOLD"), 9.4)
        answer_box = card(answer.width + 1.2, answer.height + 0.75, TEAL, 0.96)
        answer_box.move_to(np.array([0.0, 0.95, 0.0]))
        answer.move_to(answer_box.get_center())
        self.anim(GrowFromCenter(answer_box), run_time=0.6)  # noqa: F405
        self.anim(FadeIn(answer, shift=UP * 0.15), run_time=0.6)  # noqa: F405
        self.anim(answer_box.animate.scale(1.04), run_time=0.3)
        self.anim(answer_box.animate.scale(1 / 1.04), run_time=0.3)
        ring = answer_box.copy().set_fill_opacity(0).set_stroke(GOLD, 3)
        self.anim(Create(ring), run_time=0.4)  # noqa: F405
        self.anim(ring.animate.scale(1.12).set_stroke_opacity(0), run_time=0.7)

        check = self.formula(s["check_math"], size=42, color=SIENNA, width=9.6)
        check.move_to(np.array([0.0, -1.2, 0.0]))
        self.anim(Write(check), run_time=0.9)  # noqa: F405

        caption = self.show_caption(s["caption5"])
        self.wait_to(SEG[4][1])
        return VGroup(head, answer_box, answer, check, caption)  # noqa: F405

    # ---------------------------------------------------------------- صحنه ۶

    def part_six(self, previous):
        s = self.stage
        self.anim(FadeOut(previous, shift=UP * 0.3), run_time=0.6)  # noqa: F405
        self.progress(6)
        head = self.heading(s["general_title"], y=3.3)

        formula = self.formula(s["general_math"], size=44, color=INK, width=8.6)
        formula.move_to(np.array([0.0, 2.0, 0.0]))
        self.carded(formula, TEAL)

        warnings = VGroup()  # noqa: F405
        palette = {"RED": RED, "SIENNA": SIENNA, "TEAL": TEAL, "GOLD": GOLD, "INK": INK}
        for text, color in s["warnings"]:
            warnings.add(fa_text(text, size=26, color=palette.get(color, INK)))
        warnings.arrange(DOWN, buff=0.3, aligned_edge=RIGHT)  # noqa: F405
        warnings.move_to(np.array([0.0, -1.25, 0.0]))
        self.anim(LaggedStart(*[FadeIn(w, shift=UP * 0.12) for w in warnings], lag_ratio=0.28),  # noqa: F405
                  run_time=0.9)

        self.show_caption(s["caption6"])
        self.wait_to(SEG[5][1])

    # ---------------------------------------------------------------- اجرا

    def construct(self) -> None:
        p1 = self.part_one()
        p2 = self.part_two(p1)
        p3 = self.part_three(p2)
        p4 = self.part_four(p3)
        p5 = self.part_five(p4)
        self.part_six(p5)


def build_class(name: str, spec: dict):
    """کلاس صحنه را با نام دلخواه می‌سازد تا Manim همان را رندر کند."""
    return type(name, (ChemScene,), {"SPEC": spec, "__doc__": f"ویدیوی درس {spec.get('title', '')}"})
