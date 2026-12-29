#!/usr/bin/env python3
"""ویدیوی جامع فصل ۲ شیمی یازدهم — «در پی غذای سالم».

این خط تولید، برخلاف ویدیوهای کوتاه Manim، با تصویرسازی اینفوگرافیکی
(Pillow) کار می‌کند: هر «ضرب» یک تصویر تمام‌صفحه با تم بنفش-قرمز است،
گویندگی فارسی روی آن می‌نشیند و بین ضرب‌ها حرکت آرام دوربین (zoom) می‌آید.

مراحل:
  ۱) ساخت فونت TTF وزیرمتن از woff2
  ۲) گویندگی هر ضرب با Audio8 (ترجیحاً دسته‌ای، یک بار بارگذاری مدل)
  ۳) ساخت تصویر هر ضرب
  ۴) ساخت ویدیوی هر فصل و سپس ویدیوی کامل + زیرنویس + پوستر

اجرا:
  python video/lessons/chem11-ch2-jame/build.py --stage final --out out
  JAME_CHAPTERS=intro,basics python video/lessons/chem11-ch2-jame/build.py --stage final --out out
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FONT_SRC = ROOT / "vendor" / "vazirmatn" / "fonts"
FONT_OUT = HERE / "fonts"

sys.path.insert(0, str(pass_here := str(HERE)))

W, H = 1280, 720
FPS = 24
LEAD_IN = 0.6
BEAT_GAP = 0.65
MIN_BEAT = 4.2
MAX_BEAT = 24.0

ENGINE = os.environ.get("TTS_ENGINE", "audio8").strip().lower()
VOICE = (os.environ.get("TTS_VOICE") or os.environ.get("PIPER_VOICE") or "voice1").strip()

# رنگ‌های تم
PLUM_0 = (18, 5, 30)
PLUM_1 = (36, 12, 56)
MAGENTA = (255, 45, 120)
VIOLET = (168, 85, 247)
INDIGO = (109, 40, 217)
LIME = (215, 255, 74)
CYAN = (70, 229, 213)
INK = (253, 246, 255)
INK_SOFT = (217, 200, 238)
INK_DIM = (168, 147, 198)


def log(message: str) -> None:
    print(message, flush=True)


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    """اجرای دستور؛ در صورت خطا انتهای stderr را در لاگ می‌نویسد."""
    if kwargs.get("stderr") == subprocess.DEVNULL:
        kwargs["stderr"] = subprocess.PIPE
        kwargs["text"] = True
    try:
        return subprocess.run(cmd, check=True, **kwargs)
    except subprocess.CalledProcessError as exc:
        tail = (exc.stderr or "")[-1200:] if isinstance(exc.stderr, str) else ""
        log(f"[cmd] خطا در {Path(cmd[0]).name}: {' '.join(cmd[1:6])} …")
        if tail:
            log(tail)
        raise


def ffmpeg_bin() -> str:
    try:
        import imageio_ffmpeg  # noqa: PLC0415

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover
        found = shutil.which("ffmpeg")
        if not found:
            raise RuntimeError("ffmpeg not found")
        return found


# ---------------------------------------------------------------------------
# فونت و شکل‌دهی فارسی
# ---------------------------------------------------------------------------

def prepare_fonts() -> dict[str, Path]:
    FONT_OUT.mkdir(parents=True, exist_ok=True)
    try:
        from fontTools.ttLib import TTFont  # noqa: PLC0415
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"fontTools لازم است: {exc}")
    for woff in sorted(FONT_SRC.glob("*.woff2")):
        target = FONT_OUT / (woff.stem + ".ttf")
        if target.exists() and target.stat().st_size > 1000:
            continue
        font = TTFont(str(woff))
        font.flavor = None
        font.save(str(target))
    fonts = {
        "bold": FONT_OUT / "Vazirmatn-Bold.ttf",
        "semi": FONT_OUT / "Vazirmatn-SemiBold.ttf",
        "medium": FONT_OUT / "Vazirmatn-Medium.ttf",
        "regular": FONT_OUT / "Vazirmatn-Regular.ttf",
    }
    missing = [str(path) for path in fonts.values() if not path.exists()]
    if missing:
        raise RuntimeError("فونت‌ها ساخته نشدند: " + ", ".join(missing))
    log(f"[fonts] {len(list(FONT_OUT.glob('*.ttf')))} فونت آماده است")
    return fonts


_shaper = None


def shaper():
    """شکل‌دهی حروف فارسی (Pillow این کار را خودکار نمی‌کند)."""
    global _shaper
    if _shaper is None:
        import arabic_reshaper  # noqa: PLC0415
        from bidi.algorithm import get_display  # noqa: PLC0415

        reshaper = arabic_reshaper.ArabicReshaper(
            configuration={"delete_harakat": False, "support_ligatures": True}
        )
        _shaper = lambda text: get_display(reshaper.reshape(str(text)))  # noqa: E731
    return _shaper


def fa_text(text: str) -> str:
    return shaper()(text)


FA_DIGITS = str.maketrans("0123456789.-", "۰۱۲۳۴۵۶۷۸۹٫−")


def fa_num(value) -> str:
    """ارقام لاتین را فارسی می‌کند (نقطه به ممیز و خط تیره به منفی)."""
    return str(value).translate(FA_DIGITS)


# ---------------------------------------------------------------------------
# ابزارهای تصویر
# ---------------------------------------------------------------------------

def _lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))  # type: ignore[return-value]


def make_background() -> "object":
    from PIL import Image, ImageDraw, ImageFilter  # noqa: PLC0415

    base = Image.new("RGB", (W, H), PLUM_0)
    draw = ImageDraw.Draw(base)
    for y in range(H):
        t = y / (H - 1)
        draw.line([(0, y), (W, y)], fill=_lerp(PLUM_0, (13, 3, 22), t))
    # هالهٔ نئونی
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse([-320, -420, 620, 420], fill=(150, 26, 92))
    gdraw.ellipse([W - 520, H - 460, W + 380, H + 420], fill=(70, 26, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    base = Image.blend(base, Image.blend(base, glow, 0.55), 0.9)

    # شبکهٔ نقطه‌چین
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 64):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255, 12), width=1)
    for y in range(0, H, 64):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255, 12), width=1)
    base = Image.alpha_composite(base.convert("RGBA"), grid).convert("RGB")
    return base


def gradient_bar(draw, box, color_a, color_b, radius: int = 8) -> None:
    """نوار افقی با گرادیان افقی."""
    x0, y0, x1, y1 = box
    steps = max(2, int(x1 - x0))
    for i in range(steps):
        t = i / (steps - 1)
        color = _lerp(color_a, color_b, t)
        draw.line([(x0 + i, y0), (x0 + i, y1)], fill=color)
    if radius:
        # گوشه‌های گرد با پوشش ساده
        pass


def rounded(draw, box, radius, fill=None, outline=None, width=2) -> None:
    x0, y0, x1, y1 = box
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill, outline=outline, width=width)


def wrap_text(draw, text: str, font, max_width: int) -> list[str]:
    words = str(text).split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textlength(fa_text(candidate), font=font) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def load_font(path, size):
    """همیشه با موتور چیدمان BASIC بارگذاری می‌کند.

    اگر Pillow با libraqm ساخته شده باشد (روی رانرهای گیت‌هاب این‌طور است)،
    متن را دوباره شکل‌دهی و راست‌به‌چپ می‌کند؛ چون خودمان با
    arabic_reshaper + python-bidi متن را آماده کرده‌ایم، نتیجه برعکس می‌شد.
    """
    from PIL import ImageFont  # noqa: PLC0415

    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.BASIC)


def draw_fa(draw, xy, text, font, fill, anchor="ra", max_width=None, line_height=None, align="right") -> int:
    """نوشتن متن فارسی راست‌چین؛ ارتفاع مصرف‌شده را برمی‌گرداند."""
    if max_width:
        lines = wrap_text(draw, text, font, max_width)
    else:
        lines = str(text).split("\n")
    line_height = line_height or int(font.size * 1.65)
    x, y = xy
    for index, line in enumerate(lines):
        shaped = fa_text(SUBS_FOR(line))
        # تراز بر مبنای لبهٔ واقعی جوهر تا متن از کادر بیرون نزند
        try:
            ink_right = draw.textbbox((0, 0), shaped, font=font, anchor="la")[2]
        except Exception:  # pragma: no cover
            ink_right = draw.textlength(shaped, font=font)
        if anchor == "ra":
            draw.text((x - max(0.0, ink_right - draw.textlength(shaped, font=font)), y + index * line_height),
                      shaped, font=font, fill=fill, anchor="ra")
        elif anchor == "ma":
            draw.text((x, y + index * line_height), shaped, font=font, fill=fill, anchor="ma")
        else:
            draw.text((x, y + index * line_height), shaped, font=font, fill=fill, anchor="la")
    return len(lines) * line_height


def tracked_width(draw, text, font, tracking=0.0) -> float:
    """عرض متن با فاصلهٔ اضافی بین حروف."""
    return sum(draw.textlength(ch, font=font) for ch in str(text)) + tracking * max(0, len(str(text)) - 1)


def draw_tracked(draw, xy, text, font, fill, anchor="la", tracking=0.0) -> None:
    """متن را حرف‌به‌حرف با فاصلهٔ اضافی رسم می‌کند تا ارقام به هم نچسبند."""
    text = str(text)
    width = tracked_width(draw, text, font, tracking)
    x = xy[0] - width if anchor in ("ra", "ma") else xy[0]
    if anchor == "ma":
        x = xy[0] - width / 2
    for char in text:
        draw.text((x, xy[1]), char, font=font, fill=fill, anchor="la")
        x += draw.textlength(char, font=font) + tracking


def draw_ltr(draw, xy, text, font, fill, anchor="la") -> None:
    tracking = max(1.2, font.size * 0.055) if any(ch.isdigit() for ch in str(text)) else 0.0
    draw_tracked(draw, xy, text, font, fill, anchor=anchor, tracking=tracking)


# وزیرمتن حروف یونانی و بعضی نمادها را ندارد؛ آن‌ها را با DejaVu رسم می‌کنیم.
DEJAVU = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FALLBACK_CHARS = set("ΔΣΩΠαβγδεθλμσφω½→⇒⇌↑↓←°·√∞±≈−⁄≡")
SUBS = dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"))


def _runs(text: str):
    runs: list[list] = []
    for char in text:
        flag = char in FALLBACK_CHARS
        if runs and runs[-1][1] == flag:
            runs[-1][0] += char
        else:
            runs.append([char, flag])
    return runs


def _segments(text: str):
    """متن را به قطعه‌های معمولی و زیرنویس (₂) می‌شکند."""
    segments: list[list] = []
    for char in str(text):
        kind = "sub" if char in SUBS else "txt"
        if segments and segments[-1][1] == kind:
            segments[-1][0] += char
        else:
            segments.append([char, kind])
    return segments


def sci_width(draw, text, size, fonts) -> float:
    from PIL import ImageFont  # noqa: PLC0415

    main = load_font(fonts["bold"], size)
    fallback = load_font(DEJAVU, size) if DEJAVU.exists() else main
    small = load_font(fonts["bold"], max(10, int(size * 0.62)))
    total = 0.0
    for chunk, kind in _segments(text):
        if kind == "sub":
            total += draw.textlength(SUBS_FOR(chunk), font=small)
        else:
            total += sum(draw.textlength(run, font=(fallback if flag else main)) for run, flag in _runs(chunk))
    return total


def SUBS_FOR(chunk: str) -> str:
    return "".join(SUBS.get(ch, ch) for ch in chunk)


def draw_sci(draw, xy, text, size, fonts, fill, anchor="la") -> None:
    """متن علمی چپ‌به‌راست؛ نمادهای گم‌شده با DejaVu و زیرنویس‌ها کوچک‌تر و پایین‌تر."""
    main = load_font(fonts["bold"], size)
    fallback = load_font(DEJAVU, size) if DEJAVU.exists() else main
    small = load_font(fonts["bold"], max(10, int(size * 0.62)))
    tracking = max(1.0, size * 0.045) if any(ch.isdigit() for ch in str(text)) else 0.0
    total = sci_width(draw, text, size, fonts)
    x = xy[0] - total if anchor == "ra" else (xy[0] - total / 2 if anchor == "ma" else xy[0])
    dy = int(size * 0.30)
    for chunk, kind in _segments(text):
        if kind == "sub":
            run = SUBS_FOR(chunk)
            draw.text((x, xy[1] + dy), run, font=small, fill=fill, anchor="la")
            x += draw.textlength(run, font=small)
        else:
            for run, flag in _runs(chunk):
                fnt = fallback if flag else main
                draw_tracked(draw, (x, xy[1]), run, fnt, fill, anchor="la", tracking=tracking)
                x += draw.textlength(run, font=fnt) + tracking


# ---------------------------------------------------------------------------
# تصویرسازی هر نوع ضرب
# ---------------------------------------------------------------------------

def _pill_text(draw, xy, text, font, fill, anchor="ma") -> None:
    tracking = max(1.2, font.size * 0.055)
    width = tracked_width(draw, text, font, tracking)
    height = font.size + 10
    if anchor == "ma":
        left = xy[0] - width / 2
    elif anchor == "ra":
        left = xy[0] - width
    else:
        left = xy[0]
    top = xy[1] - height / 2
    draw.rounded_rectangle((left - 10, top, left + width + 10, top + height), radius=9,
                           fill=(10, 2, 18), outline=(120, 90, 160), width=1)
    draw_tracked(draw, (left, top + 5), text, font, fill, anchor="la", tracking=tracking)


# ---------------------------------------------------------------------------
# موتور حرکت (انیمیشن)
# ---------------------------------------------------------------------------

ANIM = {"t": 0.0, "dur": 1.0, "p": 1.0, "phase": 0.0}


def _clamp01(x: float) -> float:
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def smooth(x: float) -> float:
    x = _clamp01(x)
    return x * x * (3 - 2 * x)


def ease_out(x: float) -> float:
    x = _clamp01(x)
    return 1 - (1 - x) ** 3


def tseg(a: float, b: float) -> float:
    """پیشرفت زمانی بین a و b ثانیه از شروع ضرب (۰ تا ۱)."""
    t = ANIM["t"]
    if b <= a:
        return 1.0 if t >= b else 0.0
    return smooth((t - a) / (b - a))


def stagger(index: int, count: int, delay: float = 0.35, span: float = 1.0, step: float = 0.42) -> float:
    """ظهور پله‌ای آیتم‌ها؛ هر آیتم با فاصلهٔ زمانی کوتاه بعد از قبلی می‌آید."""
    count = max(1, count)
    start = delay + span * (index / count)
    return smooth((ANIM["t"] - start) / step)


def ink(color, alpha: float):
    """رنگ با آلفا (برای محو/ظهور تدریجی روی لایهٔ RGBA)."""
    alpha = _clamp01(alpha)
    if len(color) == 4:
        return (color[0], color[1], color[2], int(color[3] * alpha))
    return (color[0], color[1], color[2], int(255 * alpha))


def drift(seed: int, t: float, radius_x: float, radius_y: float) -> tuple[float, float]:
    """حرکت نرم و تکرارشدنی برای اجزای تصویر."""
    w = 0.7 + (seed % 5) * 0.09
    return (
        radius_x * math.sin(t * w + seed * 1.7),
        radius_y * math.cos(t * w * 1.13 + seed * 0.9),
    )


def partial_line(draw, start, end, progress: float, **kwargs) -> None:
    """خطی که از start به سمت end کشیده می‌شود."""
    progress = _clamp01(progress)
    if progress <= 0.01:
        return
    x0, y0 = start
    x1, y1 = end
    draw.line([(x0, y0), (x0 + (x1 - x0) * progress, y0 + (y1 - y0) * progress)], **kwargs)


# ---------------------------------------------------------------------------
# ویژوال‌ها
# ---------------------------------------------------------------------------

def visual_kpis(draw, fonts, area, items) -> None:
    x0, y0, x1, y1 = area
    count = max(1, len(items))
    gap = 22
    width = int((x1 - x0 - gap * (count - 1)) / count)
    value_font = load_font(fonts["bold"], 54)
    label_font = load_font(fonts["regular"], 22)
    size = 54
    for index, (value, label) in enumerate(items):
        p = stagger(index, count, delay=0.35, span=0.75)
        if p <= 0.01:
            continue
        rise = int((1 - p) * 26)
        left = x1 - width - index * (width + gap)
        card_h = min(y1 - y0, 250)
        card_top = y0 + (y1 - y0 - card_h) // 2
        box = (left, card_top + rise, left + width, card_top + card_h + rise)
        # هالهٔ نرم پشت کارت
        draw.rounded_rectangle(
            (box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6), radius=26,
            fill=ink((255, 45, 120), 0.10 * p),
        )
        rounded(draw, box, 22, fill=ink((255, 255, 255), 0.07 * p), outline=ink((255, 255, 255), 0.18 * p), width=2)
        center = (box[0] + box[2]) // 2
        text = str(value)
        latin = not re.search(r"[\u0600-\u06FF]", text)
        if latin:
            fit = size
            while fit > 26 and sci_width(draw, text, fit, fonts) > width - 26:
                fit -= 3
            draw_sci(draw, (center, box[1] + 30 + (size - fit) // 2 + 4), text, fit, fonts, ink(INK, p), anchor="ma")
        else:
            draw_fa(draw, (center, box[1] + 26), text, value_font, ink(INK, p), anchor="ma", max_width=width - 30)
        draw_fa(draw, (center, box[3] - 56), label, label_font, ink(INK_DIM, p), anchor="ma", max_width=width - 24)


def visual_bars(draw, fonts, area, items, unit="") -> None:
    x0, y0, x1, y1 = area
    label_font = load_font(fonts["medium"], 24)
    value_font = load_font(fonts["semi"], 24)
    rows = len(items)
    row_h = max(28, min(50, int((y1 - y0) / max(1, rows))))
    y0 = y0 + max(0, (y1 - y0 - row_h * rows) // 2)
    values = [abs(float(value)) for _, value in items]
    peak = max(values) or 1
    label_w = 250
    if unit:
        if re.search(r"[\u0600-\u06FF]", str(unit)):
            draw_fa(draw, (x1, y0 - 36), unit, label_font, ink(INK_DIM, tseg(0.25, 0.6)), anchor="ra")
        else:
            draw_sci(draw, (x0 + 84, y0 - 34), unit, 20, fonts, ink(INK_DIM, tseg(0.25, 0.6)), anchor="ra")
    for index, (label, value) in enumerate(items):
        p = stagger(index, rows, delay=0.35, span=0.9, step=0.34)
        if p <= 0.01:
            continue
        top = y0 + index * row_h
        draw_fa(draw, (x1, top), label, label_font, ink(INK_SOFT, p), anchor="ra", max_width=label_w)
        bar_right = x1 - label_w - 26
        bar_left = x0 + 92
        full = max(6, int((bar_right - bar_left) * (abs(float(value)) / peak)))
        bar_w = max(2, int(full * ease_out(p)))
        if bar_w > 4:
            draw.rounded_rectangle(
                (bar_right - bar_w, top + 8, bar_right, top + 30), radius=11,
                fill=_mix(MAGENTA, VIOLET, index / max(1, rows - 1)),
            )
            # درخشش نوک نوار
            draw.ellipse(
                (bar_right - bar_w - 5, top + 15, bar_right - bar_w + 5, top + 25),
                fill=ink((255, 255, 255), 0.55 * p),
            )
        draw.text((x0 + 84, top + 6), fa_num(f"{abs(float(value)):g}"), font=value_font, fill=ink(INK, p), anchor="ra")


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return _lerp(a, b, t)


def visual_energy(draw, fonts, area, delta_h, kind="exo") -> None:
    x0, y0, x1, y1 = area
    label_font = load_font(fonts["medium"], 23)
    span = y1 - y0
    if kind == "exo":
        react_y = y0 + int(span * 0.28)
        prod_y = react_y + int(span * 0.42)
    else:
        react_y = y0 + int(span * 0.70)
        prod_y = react_y - int(span * 0.42)

    # محورها
    axes = tseg(0.2, 0.55)
    partial_line(draw, (x0 + 40, y1), (x0 + 40, y0), axes, fill=ink((120, 90, 160), axes), width=2)
    partial_line(draw, (x0 + 40, y1), (x1, y1), axes, fill=ink((120, 90, 160), axes), width=2)
    draw_fa(draw, (x0 + 46, y0 - 6), "انرژی", label_font, ink(INK_DIM, axes), anchor="la")

    # سطح واکنش‌دهنده‌ها (سمت راست) — از راست به چپ کشیده می‌شود
    p_react = tseg(0.4, 0.95)
    if p_react > 0.01:
        draw.line([(x1 - 40, react_y), (x1 - 40 - 260 * ease_out(p_react), react_y)], fill=ink(VIOLET, p_react), width=6)
        draw_fa(draw, (x1 - 50, react_y - 44), "واکنش‌دهنده‌ها", label_font, ink(INK_SOFT, tseg(0.7, 1.0)), anchor="ra")

    # فلش ΔH
    p_arrow = tseg(0.95, 1.45)
    mid_x = (x0 + 430 + x1 - 330) // 2
    if p_arrow > 0.01:
        y_end = react_y + (prod_y - react_y) * ease_out(p_arrow)
        draw.line([(mid_x, react_y), (mid_x, y_end)], fill=ink(LIME, p_arrow), width=4)
        draw.ellipse([mid_x - 7, react_y - 7, mid_x + 7, react_y + 7], fill=ink(LIME, p_arrow))
        draw.polygon(
            [(mid_x, y_end + (9 if prod_y > react_y else -9)),
             (mid_x - 8, y_end - (6 if prod_y > react_y else -6)),
             (mid_x + 8, y_end - (6 if prod_y > react_y else -6))],
            fill=ink(LIME, p_arrow),
        )
        label = f"ΔH = {'−' if kind == 'exo' else '+'}{fa_num(f'{delta_h:g}')} kJ/mol"
        draw_sci(draw, (mid_x + 20, react_y + (prod_y - react_y) * ease_out(p_arrow) * 0.5 - 20), label, 26, fonts,
                 ink(INK, tseg(1.25, 1.65)), anchor="la")

    # سطح فرآورده‌ها (سمت چپ)
    p_prod = tseg(1.15, 1.7)
    if p_prod > 0.01:
        draw.line([(x0 + 90, prod_y), (x0 + 90 + 270 * ease_out(p_prod), prod_y)], fill=ink(MAGENTA, p_prod), width=6)
        draw_fa(draw, (x0 + 350, prod_y + 14), "فرآورده‌ها", label_font, ink((255, 217, 230), tseg(1.4, 1.75)), anchor="ra")


def visual_heat(draw, fonts, area, q_value, delta_t) -> None:
    x0, y0, x1, y1 = area
    big = load_font(fonts["bold"], 46)
    small = load_font(fonts["medium"], 24)
    tube_left = x1 - 120
    p_tube = tseg(0.25, 0.6)
    draw.rounded_rectangle(
        (tube_left, y0, tube_left + 54, y1), radius=27,
        fill=ink((255, 255, 255), 0.09 * p_tube), outline=ink((255, 255, 255), 0.28 * p_tube), width=3,
    )
    fill_level = max(0.08, min(1.0, delta_t / 90))
    p_fill = tseg(0.6, 1.8)
    if p_fill > 0.01:
        top = y1 - int((y1 - y0) * fill_level * ease_out(p_fill))
        top = min(top, y1 - 12)
        draw.rounded_rectangle((tube_left + 7, top, tube_left + 47, y1 - 7), radius=20, fill=ink(MAGENTA, 0.95))
        # سطح مایع درخشان
        draw.ellipse((tube_left + 9, top - 4, tube_left + 45, top + 8), fill=ink((255, 180, 210), 0.85 * p_fill))
    for index in range(3):
        y = y0 + int((y1 - y0) * index / 3)
        draw.text((tube_left - 14, y), fa_num(90 - index * 30), font=small, fill=ink(INK_DIM, tseg(0.5, 0.9)), anchor="ra")
    p_text = tseg(0.5, 1.0)
    draw.text((x1 - 300, y0 + 40), f"q = {fa_num(f'{q_value:,.0f}'.replace(',', '٬'))} J", font=big,
              fill=ink(INK, p_text), anchor="ra")
    draw_fa(draw, (x1 - 300, y0 + 118), "گرمای جذب‌شده توسط نمونه", small, ink(INK_DIM, tseg(0.8, 1.2)), anchor="ra")
    draw_sci(draw, (x1 - 300, y0 + 170), "q = m · c · ΔT", 32, fonts, ink(LIME, tseg(1.1, 1.5)), anchor="ra")


def visual_bonds(draw, fonts, area, broken, formed) -> None:
    x0, y0, x1, y1 = area
    title_font = load_font(fonts["medium"], 24)
    value_font = load_font(fonts["bold"], 44)
    box_w = int((x1 - x0 - 120) / 2)
    right_box = (x1 - box_w, y0, x1, y1)
    left_box = (x0, y0, x0 + box_w, y1)

    p_right = tseg(0.3, 0.95)
    p_left = tseg(0.5, 1.15)
    for box, title, value, color, p, shift in (
        (right_box, "شکستن پیوند (انرژی می‌گیرد)", f"+{fa_num(f'{broken:g}')}", VIOLET, p_right, +1),
        (left_box, "ساختن پیوند (انرژی می‌دهد)", f"−{fa_num(f'{formed:g}')}", MAGENTA, p_left, -1),
    ):
        if p <= 0.01:
            continue
        dx = int(shift * (1 - p) * 70)
        b = (box[0] + dx, box[1], box[2] + dx, box[3])
        draw.rounded_rectangle(
            (b[0] - 8, b[1] - 8, b[2] + 8, b[3] + 8), radius=30, fill=ink(color, 0.10 * p),
        )
        rounded(draw, b, 24, fill=ink((255, 255, 255), 0.06 * p), outline=ink(color, p), width=3)
        draw_fa(draw, ((b[0] + b[2]) // 2, y0 + 24), title, title_font, ink(INK_SOFT, p), anchor="ma", max_width=box_w - 30)
        draw_ltr(draw, ((b[0] + b[2]) // 2, y0 + 96), value, value_font, ink(INK, p), anchor="ma")
        draw_fa(draw, ((b[0] + b[2]) // 2, y1 - 62), "کیلوژول بر مول", title_font, ink(INK_DIM, p), anchor="ma")

    p_arrow = tseg(1.0, 1.45)
    mid = (left_box[2] + right_box[0]) // 2
    if p_arrow > 0.01:
        half = 34 * ease_out(p_arrow)
        draw.line([(mid + half, (y0 + y1) // 2), (mid - half, (y0 + y1) // 2)], fill=ink(LIME, p_arrow), width=4)
        if p_arrow > 0.6:
            tip = mid - 46
            draw.polygon(
                [(tip, (y0 + y1) // 2), (tip + 20, (y0 + y1) // 2 - 12), (tip + 20, (y0 + y1) // 2 + 12)],
                fill=ink(LIME, (p_arrow - 0.6) / 0.4),
            )


def visual_hess(draw, fonts, area, r1, r2, result) -> None:
    """نمودار قانون هس: مسیر مستقیم بالا، مسیر دومرحله‌ای پایین."""
    x0, y0, x1, y1 = area
    node_font = load_font(fonts["semi"], 21)
    num_font = load_font(fonts["medium"], 22)
    h_node = 62
    labels = {"start": "C(s) + O₂(g)", "co2": "CO₂(g)", "co": "CO + ½ O₂(g)"}
    widths = {key: int(sci_width(draw, text, 21, fonts)) + 46 for key, text in labels.items()}
    top_y = y0 + 4
    bot_y = y1 - h_node - 4
    nodes = {
        "start": (x1 - 30 - widths["start"], top_y, x1 - 30, top_y + h_node),
        "co2": (x0 + 30, top_y, x0 + 30 + widths["co2"], top_y + h_node),
        "co": (x1 - 30 - widths["co"], bot_y, x1 - 30, bot_y + h_node),
    }

    def center(box):
        return ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)

    def arrow(end, direction, color, progress) -> None:
        """نوک فلش کوچک در انتهای مسیر."""
        if progress < 0.92:
            return
        ex, ey = end
        p = (progress - 0.92) / 0.08
        size = 11 * ease_out(p)
        if direction == "left":
            pts = [(ex, ey), (ex + size * 1.5, ey - size), (ex + size * 1.5, ey + size)]
        elif direction == "up":
            pts = [(ex, ey), (ex - size, ey + size * 1.5), (ex + size, ey + size * 1.5)]
        else:
            pts = [(ex, ey), (ex - size * 1.5, ey - size), (ex - size * 1.5, ey + size)]
        draw.polygon(pts, fill=color)

    p_nodes = tseg(0.3, 0.9)
    for index, (key, box) in enumerate(nodes.items()):
        p = smooth(p_nodes * 1.4 - index * 0.2)
        if p <= 0.01:
            continue
        rise = int((1 - p) * 16)
        box = (box[0], box[1] + rise, box[2], box[3] + rise)
        rounded(draw, box, 16, fill=ink((255, 255, 255), 0.07 * p),
                outline=ink((255, 255, 255), 0.26 * p), width=2)
        draw_sci(draw, ((box[0] + box[2]) // 2, box[1] + 18), labels[key], 21, fonts, ink(INK, p), anchor="ma")

    # مسیر مستقیم بالا: از واکنش‌دهنده (راست) به فرآورده (چپ)
    p_direct = tseg(0.85, 1.6)
    y_line = top_y + h_node // 2
    sx = nodes["start"][0] - 8
    ex = nodes["co2"][2] + 8
    if p_direct > 0.01:
        partial_line(draw, (sx, y_line), (ex, y_line), ease_out(p_direct), fill=ink(MAGENTA, p_direct), width=5)
        arrow((ex, y_line), "left", ink(MAGENTA, p_direct), p_direct)
        if p_direct > 0.45:
            _pill_text(draw, ((sx + ex) // 2, y_line), fa_num(f"{r1:g}"), num_font,
                       ink((255, 217, 230), tseg(0.45 + 0.55 * p_direct, 0.9)), "ma")

    # مسیر دو مرحله‌ای پایین: شروع → CO، سپس CO → CO₂
    lime = (LIME if "LIME" in globals() else (170, 255, 90))
    co_c = center(nodes["co"])
    p_step1 = tseg(1.25, 1.85)
    if p_step1 > 0.01:
        mid_y = bot_y - 26
        start_c = center(nodes["start"])
        seg = [(start_c[0], nodes["start"][3] + 4), (start_c[0], mid_y), (co_c[0], mid_y)]
        total = abs(seg[0][1] - seg[1][1]) + abs(seg[1][0] - seg[2][0])
        drawn = total * ease_out(p_step1)
        pts = [seg[0]]
        acc = 0.0
        for a, b in zip(seg, seg[1:]):
            length = abs(a[1] - b[1]) + abs(a[0] - b[0])
            if acc + length <= drawn:
                pts.append(b)
                acc += length
            else:
                k = (drawn - acc) / max(1e-6, length)
                pts.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
                acc = drawn
                break
        if len(pts) > 1:
            draw.line(pts, fill=ink(lime, p_step1), width=5, joint="curve")
        if p_step1 > 0.55:
            _pill_text(draw, ((start_c[0] + co_c[0]) // 2, mid_y), fa_num(f"{result:g}"), num_font,
                       ink(lime, tseg(0.55 + 0.45 * p_step1, 0.95)), "ma")

    p_step2 = tseg(1.95, 2.55)
    if p_step2 > 0.01:
        lane_x = (nodes["co2"][0] + nodes["co2"][2]) // 2
        seg = [(nodes["co"][0] - 4, co_c[1]), (lane_x, co_c[1]), (lane_x, nodes["co2"][3] + 8)]
        total = abs(seg[0][0] - seg[1][0]) + abs(seg[1][1] - seg[2][1])
        drawn = total * ease_out(p_step2)
        pts = [seg[0]]
        acc = 0.0
        for a, b in zip(seg, seg[1:]):
            length = abs(a[1] - b[1]) + abs(a[0] - b[0])
            if acc + length <= drawn:
                pts.append(b)
                acc += length
            else:
                k = (drawn - acc) / max(1e-6, length)
                pts.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                           )
                acc = drawn
                break
        if len(pts) > 1:
            draw.line(pts, fill=ink(lime, p_step2), width=5, joint="curve")
        arrow((lane_x, nodes["co2"][3] + 8), "up", ink(lime, p_step2), p_step2)
        if p_step2 > 0.5:
            _pill_text(draw, ((pts[-1][0] + nodes["co"][0]) // 2, co_c[1] - 30),
                       fa_num(f"{-r2:g}"), num_font, ink(lime, tseg(0.5 + 0.5 * p_step2, 1.0)), "ma")


def visual_curve(draw, fonts, area) -> None:
    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 22)
    axes = tseg(0.2, 0.55)
    partial_line(draw, (x0 + 40, y1 - 10), (x0 + 40, y0 + 10), axes, fill=ink((120, 90, 160), axes), width=2)
    partial_line(draw, (x0 + 40, y1 - 10), (x1 - 30, y1 - 10), axes, fill=ink((120, 90, 160), axes), width=2)
    draw_fa(draw, (x0 + 46, y0 - 4), "انرژی", label, ink(INK_DIM, axes), anchor="la")
    draw_fa(draw, (x1 - 34, y1 - 34), "پیشرفت واکنش", label, ink(INK_DIM, tseg(0.5, 0.9)), anchor="ra")

    def wave_points(peak: float, width: float, count: int):
        pts = []
        for i in range(count):
            u = i / (count - 1)
            x = x0 + 50 + u * (x1 - x0 - 90)
            base = y1 - 60
            h = math.exp(-((u - 0.5) ** 2) / width)
            pts.append((x, base - h * (base - peak)))
        return pts

    total = 121
    p1 = tseg(0.45, 1.8)
    n1 = max(2, int(total * ease_out(p1)))
    if p1 > 0.02:
        draw.line(wave_points(y0 + 50, 0.008, total)[:n1], fill=MAGENTA, width=5, joint="curve")
    p2 = tseg(1.1, 2.3)
    n2 = max(2, int(total * ease_out(p2)))
    if p2 > 0.02:
        draw.line(wave_points(y0 + 130, 0.012, total)[:n2], fill=LIME, width=4, joint="curve")
    draw_fa(draw, ((x0 + x1) // 2, y0 + 6), "کاتالیزگر سد انرژی فعال‌سازی را کم می‌کند", label,
            ink((234, 255, 176), tseg(1.6, 2.0)), anchor="ma")


def visual_particles(draw, fonts, area, count=60, seed=7) -> None:
    x0, y0, x1, y1 = area
    rnd = random.Random(seed)
    label = load_font(fonts["medium"], 22)
    t = ANIM["t"]
    appear = tseg(0.2, 0.9)
    for index in range(count):
        bx = rnd.randint(x0 + 20, x1 - 20)
        by = rnd.randint(y0 + 20, y1 - 20)
        radius = rnd.randint(6, 11)
        color = (110, 168, 255) if index % 3 else MAGENTA
        halo = rnd.randint(6, 22)
        dx, dy = drift(index, t, 26, 16)
        cx = bx + dx
        cy = by + dy
        pop = _clamp01(appear * 1.4 - (index % 12) / 12)
        if pop <= 0.02:
            continue
        pulse = 0.75 + 0.25 * math.sin(t * 2.2 + index)
        draw.ellipse(
            [cx - radius - halo * pulse, cy - radius - halo * pulse, cx + radius + halo * pulse, cy + radius + halo * pulse],
            fill=_mix(PLUM_1, color, 0.16 * pop),
        )
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=ink(color, pop))
    draw_fa(draw, ((x0 + x1) // 2, y1 - 34), "هر برخورد مؤثر، یک تبدیل است", label, ink(INK_DIM, tseg(0.7, 1.2)), anchor="ma")


def visual_flow(draw, fonts, area, steps) -> None:
    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 22)
    count = len(steps)
    gap = 16
    width = int((x1 - x0 - gap * (count - 1)) / count)
    box_h = min(int(y1 - y0) - 40, 170)
    top = y0 + max(0, (int(y1 - y0) - 40 - box_h) // 2)
    centers = []
    for index, step in enumerate(steps):
        p = stagger(index, count, delay=0.3, span=0.85, step=0.5)
        left = x1 - width - index * (width + gap)
        offset = int((1 - p) * 70)
        centers.append(left - gap // 2)
        if p <= 0.01:
            continue
        box = (left + offset, top, left + width + offset, top + box_h)
        color = _mix(MAGENTA, VIOLET, index / max(1, count - 1))
        draw.rounded_rectangle((box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6), radius=24, fill=ink(color, 0.10 * p))
        rounded(draw, box, 18, fill=ink(_mix(PLUM_1, color, 0.28), p), outline=ink(color, p), width=2)
        draw_fa(draw, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2 - 18), step, label, ink(INK, p), anchor="ma",
                max_width=width - 20)
        if index < count - 1:
            p_arrow = tseg(0.55 + 0.32 * index, 0.95 + 0.32 * index)
            if p_arrow > 0.01:
                mid_y = (box[1] + box[3]) // 2
                draw.line([(left - gap + 2, mid_y), (left - 2, mid_y)], fill=ink(LIME, p_arrow), width=3)


def visual_timeline(draw, fonts, area, nodes) -> None:
    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 21)
    mid = (y0 + y1) // 2
    count = len(nodes)
    step = (x1 - x0 - 100) / max(1, count - 1)
    p_line = tseg(0.3, 1.1)
    draw.line([(x1 - 40, mid), (x1 - 40 - (x1 - x0 - 80) * ease_out(p_line), mid)], fill=ink((150, 110, 200), 0.9), width=4)
    for index, node in enumerate(nodes):
        cx = int(x1 - 50 - index * step)
        p = smooth((p_line * count - index) / 0.7) if count > 1 else p_line
        if p <= 0.01:
            continue
        color = MAGENTA if index == 0 else (VIOLET if index % 2 else CYAN)
        r = 26 * ease_out(p)
        draw.ellipse([cx - r - 8, mid - r - 8, cx + r + 8, mid + r + 8], fill=_mix(PLUM_1, color, 0.18 * p))
        draw.ellipse([cx - r, mid - r, cx + r, mid + r], fill=ink(_mix(PLUM_1, color, 0.55), p), outline=ink(color, p), width=3)
        draw_ltr(draw, (cx, mid - 14), node[0], load_font(fonts["bold"], 18), ink(INK, p), anchor="ma")
        draw_fa(draw, (cx, mid + 38), node[1], label, ink(INK_SOFT, p), anchor="ma", max_width=120)


def visual_formula(draw, fonts, area, formula, note) -> None:
    x0, y0, x1, y1 = area
    width = x1 - x0 - 80
    lines = [line.strip() for line in str(formula).split("\n") if line.strip()]
    sizes = []
    for line in lines:
        size = 54 if len(lines) == 1 else 44
        while size > 20 and sci_width(draw, line, size, fonts) > width:
            size -= 3
        sizes.append(size)
    small = load_font(fonts["medium"], 24)
    p_box = tseg(0.25, 0.7)
    rounded(draw, (x0, y0, x1, y1), 26, fill=ink((255, 255, 255), 0.06 * p_box),
            outline=ink((255, 45, 120), 0.5 * p_box), width=3)
    p_text = tseg(0.45, 1.05)
    rise = int((1 - p_text) * 14)
    block = sum(size + 18 for size in sizes)
    top = y0 + max(14, (y1 - y0 - block - 46) // 2) + rise
    for line, size in zip(lines, sizes):
        draw_sci(draw, ((x0 + x1) // 2, top), line, size, fonts, ink(INK, p_text), anchor="ma")
        top += size + 18
    if note:
        draw_fa(draw, ((x0 + x1) // 2, top + 6), note, small, ink(INK_DIM, tseg(0.8, 1.2)), anchor="ma",
                max_width=width, line_height=36)
    # درخشش عبوری روی کارت
    p_sweep = tseg(0.7, 1.8)
    if 0.02 < p_sweep < 0.98:
        sx = x0 + (x1 - x0) * ease_out(p_sweep)
        draw.line([(sx, y0 + 10), (sx - 40, y1 - 10)], fill=ink((255, 255, 255), 0.18 * math.sin(math.pi * p_sweep)), width=26)


VISUALS = {
    "kpis": visual_kpis,
    "bars": visual_bars,
    "energy": visual_energy,
    "heat": visual_heat,
    "bonds": visual_bonds,
    "hess": visual_hess,
    "curve": visual_curve,
    "particles": visual_particles,
    "flow": visual_flow,
    "timeline": visual_timeline,
    "formula": visual_formula,
}


# ---------------------------------------------------------------------------
# صحنه و فریم
# ---------------------------------------------------------------------------

STAGE: dict = {}


def build_stage() -> dict:
    """لایه‌های ثابت صحنه: پس‌زمینه، هاله‌ها، وینیت و نور عبوری."""
    from PIL import Image, ImageDraw, ImageFilter  # noqa: PLC0415

    if STAGE:
        return STAGE

    base = Image.new("RGB", (W, H), PLUM_0)
    draw = ImageDraw.Draw(base)
    for y in range(H):
        draw.line([(0, y), (W, y)], fill=_lerp(PLUM_0, (13, 3, 22), y / (H - 1)))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse([-320, -420, 620, 420], fill=(150, 26, 92))
    gdraw.ellipse([W - 520, H - 460, W + 380, H + 420], fill=(70, 26, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    base = Image.blend(base, Image.blend(base, glow, 0.55), 0.9)

    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 64):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255, 12), width=1)
    for y in range(0, H, 64):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255, 12), width=1)
    base = Image.alpha_composite(base.convert("RGBA"), grid).convert("RGB")

    # هالهٔ نفس‌کشنده: چند نسخه با شدت متفاوت تا حرکت بدون لبهٔ بریده بسازیم
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([-300, -420, 640, 400], fill=(255, 45, 120, 60))
    hd.ellipse([W - 520, H - 430, W + 380, H + 400], fill=(90, 60, 200, 52))
    hd.ellipse([W * 0.45, -260, W * 1.05, 220], fill=(255, 210, 90, 22))
    halo = halo.filter(ImageFilter.GaussianBlur(150))
    halos = []
    for level in (0.45, 0.6, 0.78, 0.95, 1.0):
        variant = halo.copy()
        variant.putalpha(Image.eval(halo.getchannel("A"), lambda v, k=level: int(v * k)))
        halos.append(variant)

    # وینیت سینمایی
    vign = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vign)
    vd.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(120))
    vign_rgba = Image.new("RGBA", (W, H), (4, 1, 10, 0))
    vign_rgba.putalpha(Image.eval(vign, lambda v: int((255 - v) * 0.55)))

    # نوار نور عبوری (بسیار نرم)
    sweep = Image.new("RGBA", (520, H * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sweep)
    for i in range(520):
        a = int(15 * math.sin(math.pi * i / 520) ** 2)
        if a:
            sd.line([(i, 0), (i + 200, H * 2)], fill=(255, 245, 255, a))
    sweep = sweep.filter(ImageFilter.GaussianBlur(28))

    # برگهٔ گریـن سینمایی
    grain = Image.new("L", (W // 2, H // 2))
    rnd = random.Random(11)
    grain.putdata([rnd.randint(90, 165) for _ in range((W // 2) * (H // 2))])
    grain = grain.resize((W, H))

    STAGE.update({"base": base, "halos": halos, "vignette": vign_rgba, "sweep": sweep, "grain": grain})
    return STAGE


def make_background():
    return build_stage()["base"]


def scene_plate(t: float, seed: float) -> "object":
    """پس‌زمینهٔ زنده: هالهٔ متحرک + نور عبوری + وینیت."""
    from PIL import Image  # noqa: PLC0415

    stage = build_stage()
    # هاله با تنفس نرم بین دو نسخه (بدون جابه‌جایی، پس بدون لبهٔ بریده)
    phase = (math.sin(t * 0.23 + seed) + 1) * 0.5
    index = phase * (len(stage["halos"]) - 1)
    low = int(index)
    high = min(low + 1, len(stage["halos"]) - 1)
    halo = Image.blend(stage["halos"][low], stage["halos"][high], index - low)
    image = Image.alpha_composite(stage["base"].convert("RGBA"), halo)
    pos = int((t * 34 + seed * 220) % (W + 1100)) - 900
    image.paste(stage["sweep"], (pos, -H // 2), stage["sweep"])
    return Image.alpha_composite(image, stage["vignette"]).convert("RGB")


def render_frame(fonts, chapter, beat, index, total, t: float, dur: float, seed: float = 0.0) -> "object":
    """یک فریم کامل از صحنه در لحظهٔ t (ثانیه از شروع ضرب)."""
    from PIL import Image, ImageDraw  # noqa: PLC0415

    ANIM["t"] = t
    ANIM["dur"] = dur
    ANIM["p"] = smooth(t / max(1.4, dur * 0.35))
    ANIM["phase"] = seed

    plate = scene_plate(t + seed * 7.0, seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    margin = 78

    # سربرگ
    p_brand = tseg(0.15, 0.55)
    brand_font = load_font(fonts["medium"], 22)
    draw_fa(draw, (W - margin, 34), "درس جامع · شیمی ۲ یازدهم · فصل ۲", brand_font, ink(INK_DIM, p_brand), anchor="ra")
    badge_font = load_font(fonts["semi"], 21)
    badge = chapter.get("badge", "")
    if badge:
        p_badge = tseg(0.05, 0.45)
        btext = fa_text(badge)
        bw = draw.textlength(btext, font=badge_font) + 42
        draw.rounded_rectangle(
            (margin, 26, margin + bw, 68), radius=21,
            fill=ink((255, 45, 120), 0.16 * p_badge), outline=ink((255, 45, 120), 0.67 * p_badge), width=2,
        )
        draw.text((margin + 21, 40), btext, font=badge_font, fill=ink((255, 217, 230), p_badge))

    # شمارندهٔ بخش
    counter_font = load_font(fonts["regular"], 20)
    draw_fa(draw, (W - margin, 62), f"{fa_num(index + 1)} از {fa_num(total)}", counter_font,
            ink((150, 128, 178), p_brand), anchor="ra")

    # عنوان با ورود نرم
    p_title = tseg(0.02, 0.5)
    title_font = load_font(fonts["bold"], 52)
    title = beat.get("title") or chapter.get("title", "")
    used = draw_fa(draw, (W - margin, 108 + int((1 - p_title) * 18)), title, title_font, ink(INK, p_title),
                   anchor="ra", max_width=W - margin * 2, line_height=76)

    # زیرعنوان‌ها
    sub_font = load_font(fonts["regular"], 27)
    y = 108 + used + 6
    for line_index, line in enumerate(beat.get("lines", [])[:3]):
        p_line = tseg(0.22 + 0.12 * line_index, 0.62 + 0.12 * line_index)
        rise = int((1 - p_line) * 10)
        plain = re.sub(r"[\u06F0-\u06F9\u0660-\u0669\u066B\u066C]", "", str(line))
        if not re.search(r"[\u0621-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC]", plain):
            draw_sci(draw, (W - margin, y + 6 + rise), line, 27, fonts, ink(INK_SOFT, p_line), anchor="ra")
            y += 44
            continue
        used_line = draw_fa(draw, (W - margin, y + rise), line, sub_font, ink(INK_SOFT, p_line), anchor="ra",
                            max_width=W - margin * 2, line_height=44)
        y += used_line

    # ناحیهٔ گرافیک
    area = (margin, max(y + 14, 330), W - margin, H - 196)
    visual = beat.get("visual") or {}
    kind = visual.get("kind")
    if kind in VISUALS and area[3] - area[1] > 120:
        VISUALS[kind](draw, fonts, area, **visual.get("args", {}))

    # زیرنویس سوخته
    caption = beat.get("narration", "")
    p_cap = tseg(0.3, 0.75)
    if caption and p_cap > 0.01:
        cap_font = load_font(fonts["regular"], 25)
        lines = wrap_text(draw, caption, cap_font, W - margin * 2 - 48)[:2]
        box_h = 34 + len(lines) * 38
        box = (margin - 16, H - 62 - box_h, W - margin + 16, H - 62)
        draw.rounded_rectangle(box, radius=18, fill=ink((8, 2, 14), 0.72 * p_cap), outline=ink((255, 255, 255), 0.10 * p_cap), width=1)
        yy = box[1] + 14
        for line in lines:
            draw.text((W - margin, yy), fa_text(line), font=cap_font, fill=ink((240, 232, 250), p_cap), anchor="ra")
            yy += 38

    # نوار پیشرفت
    track = (margin, H - 34, W - margin, H - 27)
    draw.rounded_rectangle(track, radius=4, fill=(255, 255, 255, 34))
    prev = index / max(1, total)
    now = (index + ease_out(tseg(0.2, 1.2))) / max(1, total)
    filled = margin + int((W - margin * 2) * now)
    if filled - margin > 6 and filled > margin:
        gradient_bar(draw, (margin, H - 34, filled, H - 27), MAGENTA, VIOLET, radius=4)

    composed = Image.alpha_composite(plate.convert("RGBA"), layer).convert("RGB")

    # محو شدن نرم در آغاز و پایان ضرب
    fade = min(1.0, t / 0.45) * min(1.0, max(0.0, dur - t) / 0.5)
    if fade < 0.999:
        composed = Image.blend(plate, composed, fade)
    return composed


def add_grain(image, t: float):
    """دانهٔ فیلم سبک (بدون هزینهٔ محاسباتی زیاد)."""
    from PIL import Image, ImageChops  # noqa: PLC0415

    grain = STAGE["grain"]
    offset = int(t * 37) % 64
    tile = grain.crop((offset % 128, offset, offset % 128 + W if offset % 128 + W <= W else W, H))
    if tile.size != (W, H):
        tile = grain
    softened = Image.blend(image, ImageChops.add(image, tile.convert("RGB")), 0.06)
    return softened


def render_still(fonts, chapter, beat, index, total, target: Path) -> None:
    """تصویر نمونهٔ ضرب (برای بازبینی سریع بدون رندر ویدیو)."""
    dur = beat.get("duration") or 8.0
    image = render_frame(fonts, chapter, beat, index, total, min(dur * 0.72, dur - 0.6), dur, seed=index * 0.37)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)
    return None


# ---------------------------------------------------------------------------
# گویندگی
# ---------------------------------------------------------------------------

def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        rate = handle.getframerate() or 22050
        return handle.getnframes() / float(rate)


def estimated_seconds(text: str) -> float:
    # فارسی با اعراب ~۱۴ نویسه در ثانیه خوانده می‌شود
    return max(2.6, len(text) / 14.0)


def synthesize(chapters, out_dir: Path) -> dict[str, dict]:
    """گویندگی همهٔ ضرب‌ها؛ اول دسته‌ای، بعد خط‌به‌خط برای جامانده‌ها."""
    tts_dir = out_dir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)
    log(f"[tts] موتور {ENGINE} · صدا {VOICE}")

    beats = []
    for chapter in chapters:
        for index, beat in enumerate(chapter["beats"]):
            beats.append((chapter, index, beat, tts_dir / f"{chapter['key']}-{index + 1:02d}.wav"))

    speak = None
    try:
        sys.path.insert(0, str(ROOT))
        from video.tts import speak as speak_module  # noqa: PLC0415

        speak = speak_module
    except Exception as exc:  # noqa: BLE001
        log(f"[tts] [warn] موتور گویندگی در دسترس نیست ({exc})؛ با تخمین طول پیش می‌رویم")

    def cached(path: Path) -> bool:
        return path.exists() and path.stat().st_size > 4000 and wav_seconds(path) > 0.8

    pending = [(c, i, b, path) for c, i, b, path in beats if not cached(path)]
    if len(pending) < len(beats):
        log(f"[tts] {len(beats) - len(pending)} خط از کش موجود است")
    if ENGINE == "audio8" and pending:
        try:
            from video.tts import audio8_engine  # noqa: PLC0415

            got = audio8_engine.prefetch([(f"{c['key']}-{i + 1:02d}", b["narration"], p) for c, i, b, p in pending], VOICE)
            log(f"[tts] دسته‌ای: {len(got)} از {len(pending)} خط ساخته شد")
        except Exception as exc:  # noqa: BLE001
            log(f"[tts] [warn] دسته‌ای نشد ({exc})؛ خط‌به‌خط ادامه می‌دهیم")

    result: dict[str, dict] = {}
    silent = 0
    for chapter, index, beat, wav_path in beats:
        key = f"{chapter['key']}-{index + 1:02d}"
        duration = wav_seconds(wav_path) if wav_path.exists() and wav_path.stat().st_size > 4000 else 0.0
        if duration < 0.8 and speak is not None:
            try:
                duration = speak.synth_line(beat["narration"], wav_path, VOICE)
            except Exception as exc:  # noqa: BLE001
                log(f"[tts] [warn] {key} خوانده نشد ({str(exc)[:160]})")
                duration = 0.0
        if duration <= 0.2:
            silent += 1
            duration = estimated_seconds(beat["narration"])
            beat["voice_ok"] = False
        else:
            beat["voice_ok"] = True
        beat["duration"] = round(max(MIN_BEAT, min(MAX_BEAT, duration + BEAT_GAP)), 3)
        beat["speech"] = round(duration, 3)
        result[key] = {"duration": beat["duration"], "file": str(wav_path) if beat["voice_ok"] else None}
    log(f"[tts] {len(beats) - silent} خط صدا دارد، {silent} خط بی‌صداست")
    (out_dir / "voice.txt").write_text(f"{ENGINE}:{VOICE}\n", encoding="utf-8")
    return result


# ---------------------------------------------------------------------------
# ساخت ویدیو
# ---------------------------------------------------------------------------

def beat_timeline(chapters) -> list[dict]:
    timeline = []
    clock = 0.0
    for chapter in chapters:
        for beat in chapter["beats"]:
            timeline.append(
                {
                    "chapter": chapter["key"],
                    "title": beat.get("title"),
                    "narration": beat["narration"],
                    "start": round(clock, 3),
                    "duration": beat["duration"],
                }
            )
            clock += beat["duration"]
    return timeline


def build_hash() -> str:
    """اثر انگشت همین فایل؛ با تغییر کد تصویر، کش فصل‌ها بی‌اعتبار می‌شود."""
    return hashlib.md5(Path(__file__).read_bytes()).hexdigest()


def _chapter_job(payload):
    """کارگر موازی برای ساخت یک فصل (پیکل‌پذیر)."""
    chapter, font_paths, out_dir = payload
    fonts = {key: Path(value) for key, value in font_paths.items()}
    return str(build_chapter_video(chapter, fonts, Path(out_dir)))


def build_chapters(chapters, fonts, out_dir: Path) -> list[Path]:
    """ساخت فصل‌ها؛ در صورت امکان چند فصل هم‌زمان رندر می‌شوند."""
    font_paths = {key: str(value) for key, value in fonts.items()}
    workers = min(int(os.environ.get("JAME_WORKERS", "0") or 0) or (os.cpu_count() or 1), max(1, len(chapters)))
    if workers <= 1 or len(chapters) == 1:
        return [build_chapter_video(chapter, fonts, out_dir) for chapter in chapters]

    from concurrent.futures import ProcessPoolExecutor  # noqa: PLC0415

    log(f"[video] رندر موازی با {workers} کارگر")
    payload = [(chapter, font_paths, str(out_dir)) for chapter in chapters]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(_chapter_job, payload))
    return [Path(path) for path in results]


def build_chapter_video(chapter, fonts, out_dir: Path) -> Path:
    cached_chapter = out_dir / "chapters" / f"{chapter['key']}.mp4"
    marker = out_dir / "chapters" / ".buildhash"
    cache_valid = (
        os.environ.get("JAME_REUSE_CHAPTERS") == "1"
        and cached_chapter.exists()
        and cached_chapter.stat().st_size > 200_000
        and marker.exists()
        and marker.read_text(encoding="utf-8").strip() == build_hash()
    )
    if cache_valid:
        log(f"[chapter] {chapter['key']} از کش بازاستفاده شد")
        return cached_chapter

    stills_dir = out_dir / "stills" / chapter["key"]
    stills_dir.mkdir(parents=True, exist_ok=True)
    beats = chapter["beats"]
    ffmpeg = ffmpeg_bin()

    # ویدیوی بی‌صدا: فریم‌ها را مستقیم به ffmpeg می‌دهیم (بدون فایل میانی)
    silent_video = stills_dir / "video-silent.mp4"
    cmd = [
        ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-vf", "noise=alls=4:allf=t+u",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(silent_video),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for index, beat in enumerate(beats):
            dur = float(beat["duration"])
            frames = max(2, int(round(dur * FPS)))
            for frame in range(frames):
                image = render_frame(
                    fonts, chapter, beat, index, len(beats), frame / FPS, dur, seed=index * 0.37 + len(chapter["key"])
                )
                if index % 4 == 1 and frame == frames // 2:
                    # یک فریم نمونه برای بازبینی نگه می‌داریم
                    image.save(stills_dir / f"{index + 1:02d}.png")
                proc.stdin.write(image.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read() if proc.stderr else b""
        code = proc.wait()
    if code != 0:
        raise RuntimeError("ffmpeg نتوانست فریم‌های فصل را بنویسد: " + err.decode("utf-8", "ignore")[-800:])

    # صدا: چسباندن WAVها با سکوت بین‌شان
    audio_parts = []
    filters = []
    inputs = []
    for index, beat in enumerate(beats):
        wav = out_dir / "tts" / f"{chapter['key']}-{index + 1:02d}.wav"
        pad = beat["duration"]
        if beat.get("voice_ok") and wav.exists():
            inputs += ["-i", str(wav)]
            filters.append(
                f"[{len(inputs) // 2 - 1}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono,"
                f"adelay=0|0,apad=whole_dur={pad:.3f},atrim=0:{pad:.3f}[a{index}]"
            )
        else:
            filters.append(f"anullsrc=r=44100:cl=mono:d={pad:.3f}[a{index}]")
        audio_parts.append(f"[a{index}]")
    filt = ";".join(filters) + ";" + "".join(audio_parts) + f"concat=n={len(beats)}:v=0:a=1[outa]"
    chapter_audio = stills_dir / "audio.m4a"
    run(
        [
            ffmpeg, "-y", *inputs,
            "-filter_complex", filt, "-map", "[outa]",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", str(chapter_audio),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    chapter_video = out_dir / "chapters" / f"{chapter['key']}.mp4"
    chapter_video.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            ffmpeg, "-y", "-i", str(silent_video), "-i", str(chapter_audio),
            "-c:v", "copy", "-c:a", "copy", "-shortest", str(chapter_video),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    log(f"[chapter] {chapter['key']} ساخته شد ({sum(b['duration'] for b in beats):.1f}s)")
    return chapter_video


def make_music(seconds: float, target: Path) -> Path:
    """پد محیطی ساده با numpy — بدون فایل ثالث."""
    import numpy as np  # noqa: PLC0415

    rate = 44100
    t = np.linspace(0, seconds, int(rate * seconds), endpoint=False)
    pad = (
        0.06 * np.sin(2 * np.pi * 110 * t)
        + 0.05 * np.sin(2 * np.pi * 164.81 * t)
        + 0.04 * np.sin(2 * np.pi * 220 * t)
        + 0.03 * np.sin(2 * np.pi * 329.63 * t)
    )
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.06 * t)
    swell = np.minimum(1.0, t / 8.0) * np.minimum(1.0, (seconds - t) / 10.0)
    samples = (pad * lfo * swell * 0.35).astype(np.float32)
    stereo = np.stack([samples, samples * 0.96], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    import soundfile as sf  # noqa: PLC0415

    sf.write(str(target), pcm, rate)
    return target


def write_vtt(timeline, target: Path) -> Path:
    def stamp(seconds: float) -> str:
        ms = int(round(seconds * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

    lines = ["WEBVTT", ""]
    cue = 0
    for row in timeline:
        text = row["narration"].strip()
        # شکستن در مکث‌های طبیعی برای خوانایی
        chunks = [piece.strip() for piece in re.split(r"(?<=[،؛:؟.])\s+", text) if piece.strip()]
        if not chunks:
            chunks = [text]
        span = max(0.8, row["duration"] - 0.25)
        per = span / len(chunks)
        for position, chunk in enumerate(chunks):
            cue += 1
            start = row["start"] + 0.15 + position * per
            end = min(row["start"] + row["duration"], start + per)
            lines.append(str(cue))
            lines.append(f"{stamp(start)} --> {stamp(end)}")
            lines.append(chunk)
            lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def encode_mp4(source: Path, target: Path) -> Path:
    ffmpeg = ffmpeg_bin()
    run(
        [
            ffmpeg, "-y", "-i", str(source),
            "-c:v", "libx264", "-preset", "medium", "-crf", "32", "-maxrate", "900k", "-bufsize", "1800k", "-tune", "stillimage",
            "-pix_fmt", "yuv420p", "-profile:v", "main", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "96k", "-ac", "1", str(target),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return target


# حلقه‌های کوتاه متحرک برای صفحهٔ سایت (webm کم‌حجم، بدون صدا)
LOOPS = [
    ("hero-energy", "energy", 0, 7.0, (720, 405)),
    ("lab-calorimetry", "heat", 4, 7.0, (640, 360)),
    ("lab-energy", "exo", 0, 7.0, (640, 360)),
    ("lab-bonds", "bond", 3, 7.0, (640, 360)),
    ("lab-fuel", "groups", 4, 7.0, (640, 360)),
    ("lab-hess", "hess", 3, 7.0, (640, 360)),
    ("lab-kinetics", "rate", 2, 7.0, (640, 360)),
    ("lab-food", "food", 3, 7.0, (640, 360)),
    ("lab-carbon", "food", 1, 7.0, (640, 360)),
    ("scene-map", "intro", 0, 7.0, (640, 360)),
    ("scene-flow", "enzyme", 4, 7.0, (640, 360)),
    ("scene-molecules", "rate", 1, 7.0, (640, 360)),
    ("scene-formula", "bond", 2, 7.0, (640, 360)),
]


def render_loop(fonts, chapter, beat, index, total, target: Path, seconds: float, size) -> Path:
    """یک حلقهٔ کوتاه متحرک: رفت و برگشت (ping-pong) تا ابتدا و انتها یکی باشد."""
    ffmpeg = ffmpeg_bin()
    target.parent.mkdir(parents=True, exist_ok=True)
    width, height = size
    cmd = [
        ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-vf", f"scale={width}:{height}:flags=lanczos",
        "-c:v", "libvpx-vp9", "-crf", "40", "-b:v", "0", "-row-mt", "1",
        "-deadline", "good", "-cpu-used", "5", "-an", "-pix_fmt", "yuv420p", str(target),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    frames = int(seconds * FPS)
    try:
        order = list(range(frames)) + list(range(frames - 1, -1, -1))
        for frame in order:
            t = frame / FPS
            image = render_frame(fonts, chapter, beat, index, total, t, seconds, seed=index * 0.37 + 2.1)
            proc.stdin.write(image.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read() if proc.stderr else b""
        code = proc.wait()
    if code != 0:
        raise RuntimeError("ساخت حلقه ناموفق بود: " + err.decode("utf-8", "ignore")[-600:])
    poster = target.with_suffix(".webp")
    make_poster(target, poster, at=min(2.0, seconds / 2))
    log(f"[loop] {target.name} ({target.stat().st_size // 1024} KB)")
    return target


def build_loops(fonts, out_dir: Path) -> list[Path]:
    from chapters import CHAPTERS  # noqa: PLC0415

    targets = []
    by_key = {chapter["key"]: chapter for chapter in CHAPTERS}
    for name, key, beat_index, seconds, size in LOOPS:
        chapter = by_key.get(key)
        if not chapter or beat_index >= len(chapter["beats"]):
            continue
        beat = chapter["beats"][beat_index]
        beat.setdefault("duration", seconds)
        target = out_dir / "loops" / f"{name}.webm"
        try:
            targets.append(render_loop(fonts, chapter, beat, beat_index, len(chapter["beats"]), target, seconds, size))
        except Exception as exc:  # noqa: BLE001
            log(f"[loop] [warn] {name}: {exc}")
    return targets


def encode_webm(source: Path, target: Path) -> Path:
    ffmpeg = ffmpeg_bin()
    run(
        [
            ffmpeg, "-y", "-i", str(source),
            "-c:v", "libvpx-vp9", "-crf", "43", "-b:v", "0", "-row-mt", "1",
            "-deadline", "good", "-cpu-used", "5",
            "-c:a", "libopus", "-b:a", "64k", "-ac", "1", str(target),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return target


def make_poster(source: Path, target: Path, at: float) -> Path:
    ffmpeg = ffmpeg_bin()
    run(
        [ffmpeg, "-y", "-ss", f"{at:.2f}", "-i", str(source), "-frames:v", "1", "-vf", "scale=1280:-2", str(target)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="final", choices=["storyboard", "final"])
    parser.add_argument("--out", default="out")
    parser.add_argument("--chapters", default=os.environ.get("JAME_CHAPTERS", ""))
    parser.add_argument("--stills-only", action="store_true")
    parser.add_argument("--loops-only", action="store_true", help="فقط حلقه‌های webm صفحهٔ سایت را بساز")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    from chapters import CHAPTERS  # noqa: PLC0415

    if args.chapters:
        wanted = [key.strip() for key in args.chapters.split(",") if key.strip()]
        chapters = [chapter for chapter in CHAPTERS if chapter["key"] in wanted]
    else:
        chapters = list(CHAPTERS)
    if not chapters:
        log("[error] هیچ فصلی انتخاب نشد")
        return 2

    fonts = prepare_fonts()
    build_stage()

    if args.stills_only:
        for chapter in chapters:
            for index, beat in enumerate(chapter["beats"]):
                beat.setdefault("duration", 5.0)
                render_still(fonts, chapter, beat, index, len(chapter["beats"]), out_dir / "stills" / chapter["key"] / f"{index + 1:02d}.png")
        log("[stills] تصاویر ساخته شد")
        return 0

    if args.loops_only:
        build_loops(fonts, out_dir)
        log("[loops] حلقه‌های صفحه ساخته شد")
        return 0

    if args.stage == "storyboard":
        for chapter in chapters:
            for index, beat in enumerate(chapter["beats"]):
                beat.setdefault("duration", 5.0)
                beat.setdefault("voice_ok", False)
        (out_dir / "storyboard.json").write_text(
            json.dumps({chapter["key"]: [b.get("title") for b in chapter["beats"]] for chapter in chapters}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        log("[storyboard] فهرست ضرب‌ها نوشته شد")
        return 0

    synthesize(chapters, out_dir)
    silent = sum(1 for chapter in chapters for beat in chapter["beats"] if not beat.get("voice_ok"))
    total = sum(len(chapter["beats"]) for chapter in chapters)

    chapter_files = build_chapters(chapters, fonts, out_dir)
    (out_dir / "chapters" / ".buildhash").write_text(build_hash() + "\n", encoding="utf-8")
    timeline = beat_timeline(chapters)
    total_seconds = sum(row["duration"] for row in timeline)
    log(f"[video] طول کل: {total_seconds / 60:.1f} دقیقه در {len(chapter_files)} فصل")

    concat_list = out_dir / "chapters" / "all.txt"
    concat_list.write_text(
        "".join(f"file '{path.resolve().as_posix()}'\n" for path in chapter_files), encoding="utf-8"
    )
    merged = out_dir / "merged.mp4"
    try:
        run(
            [ffmpeg_bin(), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(merged)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        log("[video] چسباندن فصل‌ها با کپی نشد؛ با بازکدگذاری انجام می‌شود")
        run(
            [
                ffmpeg_bin(), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", str(merged),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    music = make_music(total_seconds, out_dir / "music.wav")
    mixed = out_dir / "mixed.mp4"
    run(
        [
            ffmpeg_bin(), "-y", "-i", str(merged), "-i", str(music),
            "-filter_complex", "[0:a]volume=1.0[a0];[1:a]volume=0.11[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", str(mixed),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    mp4 = encode_mp4(mixed, out_dir / "chem11-ch2-jame.mp4")
    webm = encode_webm(mixed, out_dir / "chem11-ch2-jame.webm")
    vtt = write_vtt(timeline, out_dir / "chem11-ch2-jame.fa.vtt")
    poster = make_poster(mp4, out_dir / "chem11-ch2-jame-poster.webp", at=min(14.0, total_seconds / 6))
    # نام‌هایی که اسکریپت انتشار (publish_hesaban1_media.py) انتظار دارد
    shutil.copy2(poster, out_dir / "poster.webp")
    report = {
        "slug": "chem11-ch2-jame",
        "chapters": [chapter["key"] for chapter in chapters],
        "beats": sum(len(chapter["beats"]) for chapter in chapters),
        "total_seconds": round(total_seconds, 2),
        "duration": f"{int(total_seconds // 60)}:{int(round(total_seconds % 60)):02d}",
        "voice": f"{ENGINE}:{VOICE}",
        "sizes": {path.name: path.stat().st_size for path in (mp4, webm, poster)},
    }
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "timing.json").write_text(
        json.dumps({"total": round(total_seconds, 3), "clips": timeline}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )

    log(f"[done] mp4 {mp4.stat().st_size / 1e6:.1f}MB · webm {webm.stat().st_size / 1e6:.1f}MB · {total_seconds / 60:.1f} min")
    if silent:
        log(f"[error] {silent} از {total} ضرب بدون صدا ماند — گویندگی درست کار نکرده است")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
