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
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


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
        if anchor == "ra":
            draw.text((x, y + index * line_height), fa_text(line), font=font, fill=fill, anchor="ra")
        elif anchor == "ma":
            draw.text((x, y + index * line_height), fa_text(line), font=font, fill=fill, anchor="ma")
        else:
            draw.text((x, y + index * line_height), fa_text(line), font=font, fill=fill, anchor="la")
    return len(lines) * line_height


def draw_ltr(draw, xy, text, font, fill, anchor="la") -> None:
    draw.text(xy, str(text), font=font, fill=fill, anchor=anchor)


# وزیرمتن حروف یونانی و بعضی نمادها را ندارد؛ آن‌ها را با DejaVu رسم می‌کنیم.
DEJAVU = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FALLBACK_CHARS = set("ΔΣΩΠαβγδεθλμσφω½→⇒↑↓←°·√∞±≈−⁄≡")


def _runs(text: str):
    runs: list[list] = []
    for char in text:
        flag = char in FALLBACK_CHARS
        if runs and runs[-1][1] == flag:
            runs[-1][0] += char
        else:
            runs.append([char, flag])
    return runs


def sci_width(draw, text, size, fonts) -> float:
    from PIL import ImageFont  # noqa: PLC0415

    main = load_font(fonts["bold"], size)
    fallback = load_font(DEJAVU, size) if DEJAVU.exists() else main
    return sum(draw.textlength(run, font=(fallback if flag else main)) for run, flag in _runs(text))


def draw_sci(draw, xy, text, size, fonts, fill, anchor="la") -> None:
    """متن علمی چپ‌به‌راست با فونت جایگزین برای نمادهای گم‌شده."""
    from PIL import ImageFont  # noqa: PLC0415,F401

    main = load_font(fonts["bold"], size)
    fallback = load_font(DEJAVU, size) if DEJAVU.exists() else main
    runs = _runs(str(text))
    widths = [draw.textlength(run, font=(fallback if flag else main)) for run, flag in runs]
    total = sum(widths)
    x = xy[0] - total if anchor == "ra" else (xy[0] - total / 2 if anchor == "ma" else xy[0])
    for (run, flag), width in zip(runs, widths):
        draw.text((x, xy[1]), run, font=(fallback if flag else main), fill=fill, anchor="la")
        x += width


# ---------------------------------------------------------------------------
# تصویرسازی هر نوع ضرب
# ---------------------------------------------------------------------------

def _pill_text(draw, xy, text, font, fill, anchor="ma") -> None:
    width = draw.textlength(text, font=font)
    height = font.size + 10
    if anchor == "ma":
        left = xy[0] - width / 2
    elif anchor == "ra":
        left = xy[0] - width
    else:
        left = xy[0]
    top = xy[1] - height / 2
    draw.rounded_rectangle((left - 10, top, left + width + 10, top + height), radius=8, fill=(10, 2, 18))
    draw.text(xy, text, font=font, fill=fill, anchor="ma" if anchor == "ma" else anchor)


def visual_kpis(draw, fonts, area, items) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    count = max(1, len(items))
    gap = 22
    width = int((x1 - x0 - gap * (count - 1)) / count)
    value_font = load_font(fonts["bold"], 54)
    label_font = load_font(fonts["regular"], 22)
    size = 54
    for index, (value, label) in enumerate(items):
        left = x1 - width - index * (width + gap)
        box = (left, y0, left + width, y1)
        rounded(draw, box, 22, fill=(255, 255, 255, 18), outline=(255, 255, 255, 46), width=2)
        center = (box[0] + box[2]) // 2
        text = str(value)
        # عبارات علمی (لاتین/یونانی/عملگر) چپ‌به‌راست رسم می‌شوند؛ بقیه فارسی.
        latin = not re.search(r"[\u0600-\u06FF]", text)
        if latin:
            fit = size
            while fit > 26 and sci_width(draw, text, fit, fonts) > width - 26:
                fit -= 3
            draw_sci(draw, (center, y0 + 30 + (size - fit) // 2), text, fit, fonts, INK, anchor="ma")
        else:
            draw_fa(draw, (center, y0 + 26), text, value_font, INK, anchor="ma", max_width=width - 30)
        draw_fa(draw, (center, y1 - 56), label, label_font, INK_DIM, anchor="ma", max_width=width - 24)


def visual_bars(draw, fonts, area, items, unit="") -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    label_font = load_font(fonts["medium"], 24)
    value_font = load_font(fonts["semi"], 24)
    rows = len(items)
    row_h = max(28, min(50, int((y1 - y0) / max(1, rows))))
    values = [abs(float(value)) for _, value in items]
    peak = max(values) or 1
    label_w = 250
    for index, (label, value) in enumerate(items):
        top = y0 + index * row_h
        draw_fa(draw, (x1, top), label, label_font, INK_SOFT, anchor="ra", max_width=label_w)
        bar_right = x1 - label_w - 26
        bar_left = x0 + 92
        bar_w = max(6, int((bar_right - bar_left) * (abs(float(value)) / peak)))
        draw.rounded_rectangle((bar_right - bar_w, top + 8, bar_right, top + 30), radius=11, fill=_mix(MAGENTA, VIOLET, index / max(1, rows - 1)))
        draw.text((x0 + 84, top + 6), fa_num(f"{abs(float(value)):g}"), font=value_font, fill=INK, anchor="ra")
    if unit:
        if re.search(r"[\u0600-\u06FF]", str(unit)):
            draw_fa(draw, (x1, y0 - 36), unit, label_font, INK_DIM, anchor="ra")
        else:
            draw_sci(draw, (x0 + 84, y0 - 34), unit, 20, fonts, INK_DIM, anchor="ra")


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return _lerp(a, b, t)


def visual_energy(draw, fonts, area, delta_h, kind="exo") -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    label_font = load_font(fonts["medium"], 23)
    value_font = load_font(fonts["semi"], 28)
    span = y1 - y0
    if kind == "exo":
        react_y = y0 + int(span * 0.28)
        prod_y = react_y + int(span * 0.42)
    else:
        react_y = y0 + int(span * 0.70)
        prod_y = react_y - int(span * 0.42)
    draw.line([(x0 + 40, y1), (x0 + 40, y0)], fill=(120, 90, 160), width=2)
    draw.line([(x0 + 40, y1), (x1, y1)], fill=(120, 90, 160), width=2)
    draw_fa(draw, (x0 + 46, y0 - 6), "انرژی", label_font, INK_DIM, anchor="la")
    # سطح واکنش‌دهنده‌ها (سمت راست)
    draw.line([(x1 - 300, react_y), (x1 - 40, react_y)], fill=VIOLET, width=6)
    draw_fa(draw, (x1 - 50, react_y - 44), "واکنش‌دهنده‌ها", label_font, INK_SOFT, anchor="ra")
    # سطح فرآورده‌ها (سمت چپ)
    draw.line([(x0 + 90, prod_y), (x0 + 360, prod_y)], fill=MAGENTA, width=6)
    draw_fa(draw, (x0 + 350, prod_y + 14), "فرآورده‌ها", label_font, (255, 217, 230), anchor="ra")
    # فلش ΔH
    mid_x = (x0 + 430 + x1 - 330) // 2
    draw.line([(mid_x, react_y), (mid_x, prod_y)], fill=LIME, width=4)
    draw.ellipse([mid_x - 7, react_y - 7, mid_x + 7, react_y + 7], fill=LIME)
    draw.ellipse([mid_x - 7, prod_y - 7, mid_x + 7, prod_y + 7], fill=LIME)
    sign = "−" if kind == "exo" else "+"
    label = f"ΔH = {sign}{fa_num(f'{delta_h:g}')} kJ/mol"
    draw_sci(draw, (mid_x + 18, (react_y + prod_y) // 2 - 20), label, 26, fonts, INK, anchor="la")


def visual_heat(draw, fonts, area, q_value, delta_t) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    big = load_font(fonts["bold"], 46)
    small = load_font(fonts["medium"], 24)
    tube_left = x1 - 120
    draw.rounded_rectangle((tube_left, y0, tube_left + 54, y1), radius=27, fill=(255, 255, 255, 22), outline=(255, 255, 255, 70), width=3)
    fill_top = y1 - int((y1 - y0) * max(0.08, min(1.0, delta_t / 90)))
    draw.rounded_rectangle((tube_left + 7, fill_top, tube_left + 47, y1 - 7), radius=20, fill=MAGENTA)
    for index in range(4):
        y = y0 + int((y1 - y0) * index / 3)
        draw.text((tube_left - 14, y), fa_num(90 - index * 30), font=small, fill=INK_DIM, anchor="ra")
    draw.text((x1 - 300, y0 + 40), f"q = {fa_num(f'{q_value:,.0f}'.replace(',', '٬'))} J", font=big, fill=INK, anchor="ra")
    draw_fa(draw, (x1 - 300, y0 + 118), "گرمای جذب‌شده توسط نمونه", small, INK_DIM, anchor="ra")
    draw_sci(draw, (x1 - 300, y0 + 170), "q = m · c · ΔT", 32, fonts, LIME, anchor="ra")


def visual_bonds(draw, fonts, area, broken, formed) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    title_font = load_font(fonts["medium"], 24)
    value_font = load_font(fonts["bold"], 44)
    box_w = int((x1 - x0 - 120) / 2)
    right_box = (x1 - box_w, y0, x1, y1)
    left_box = (x0, y0, x0 + box_w, y1)
    for box, title, value, color in (
        (right_box, "شکستن پیوند (انرژی می‌گیرد)", f"+{fa_num(f'{broken:g}')}", VIOLET),
        (left_box, "ساختن پیوند (انرژی می‌دهد)", f"−{fa_num(f'{formed:g}')}", MAGENTA),
    ):
        rounded(draw, box, 24, fill=(255, 255, 255, 14), outline=color, width=3)
        draw_fa(draw, ((box[0] + box[2]) // 2, y0 + 24), title, title_font, INK_SOFT, anchor="ma", max_width=box_w - 30)
        draw_ltr(draw, ((box[0] + box[2]) // 2, y0 + 96), value, value_font, INK, anchor="ma")
        draw_fa(draw, ((box[0] + box[2]) // 2, y1 - 62), "کیلوژول بر مول", title_font, INK_DIM, anchor="ma")
    mid = (left_box[2] + right_box[0]) // 2
    draw.line([(mid + 34, (y0 + y1) // 2), (mid - 34, (y0 + y1) // 2)], fill=LIME, width=4)
    draw.polygon(
        [(mid - 46, (y0 + y1) // 2), (mid - 26, (y0 + y1) // 2 - 12), (mid - 26, (y0 + y1) // 2 + 12)],
        fill=LIME,
    )


def visual_hess(draw, fonts, area, r1, r2, result) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    node_font = load_font(fonts["semi"], 22)
    num_font = load_font(fonts["medium"], 22)
    nodes = {
        "start": (x1 - 330, y0, x1 - 30, y0 + 70, "C(s) + O₂(g)"),
        "co2": (x0 + 30, y0, x0 + 300, y0 + 70, "CO₂(g)"),
        "co": (x1 - 330, y1 - 76, x1 - 30, y1 - 6, "CO + ½ O₂"),
    }
    for key, (a, b, c, d, label) in nodes.items():
        rounded(draw, (a, b, c, d), 16, fill=(255, 255, 255, 16), outline=(255, 255, 255, 60), width=2)
        draw_ltr(draw, ((a + c) // 2, (b + d) // 2 - 14), label, node_font, INK, anchor="ma")
    # مسیر مستقیم
    draw.line([(nodes["start"][0] - 10, nodes["start"][1] + 37), (nodes["co2"][2] + 10, nodes["co2"][1] + 37)], fill=MAGENTA, width=4)
    _pill_text(draw, ((nodes["co2"][2] + nodes["start"][0]) // 2, y0 + 14), fa_num(f"{r1:g}"), num_font, (255, 217, 230), "ma")
    # مسیر دو مرحله‌ای
    draw.line([(nodes["start"][0] + 120, nodes["start"][3] + 6), (nodes["co"][0] + 120, nodes["co"][1] - 6)], fill=LIME, width=4)
    _pill_text(draw, (nodes["co"][0] - 16, (nodes["start"][3] + nodes["co"][1]) // 2), fa_num(f"{result:g}"), num_font, LIME, "ra")
    draw.line([(nodes["co"][2] + 8, nodes["co"][1] + 37), (nodes["co2"][0] + 130, nodes["co2"][3] + 6)], fill=LIME, width=4)
    _pill_text(draw, ((nodes["co"][2] + nodes["co2"][0]) // 2 + 30, (nodes["co"][1] + nodes["co2"][3]) // 2), fa_num(f"{-r2:g}"), num_font, LIME, "ma")


def visual_curve(draw, fonts, area) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 22)
    draw.line([(x0 + 40, y1 - 10), (x0 + 40, y0 + 10)], fill=(120, 90, 160), width=2)
    draw.line([(x0 + 40, y1 - 10), (x1 - 30, y1 - 10)], fill=(120, 90, 160), width=2)
    pts = []
    for i in range(121):
        t = i / 120
        x = x0 + 50 + t * (x1 - x0 - 90)
        base = y1 - 60
        peak = y0 + 50
        # دو سد: بدون کاتالیزگر و با کاتالیزگر
        wave = math.exp(-((t - 0.5) ** 2) / 0.008)
        pts.append((x, base - wave * (base - peak)))
    draw.line(pts, fill=MAGENTA, width=5, joint="curve")
    pts2 = []
    for i in range(121):
        t = i / 120
        x = x0 + 50 + t * (x1 - x0 - 90)
        base = y1 - 60
        peak = y0 + 130
        wave = math.exp(-((t - 0.5) ** 2) / 0.012)
        pts2.append((x, base - wave * (base - peak)))
    draw.line(pts2, fill=LIME, width=4, joint="curve")
    draw_fa(draw, (x0 + 46, y0 - 4), "انرژی", label, INK_DIM, anchor="la")
    draw_fa(draw, (x1 - 34, y1 - 34), "پیشرفت واکنش", label, INK_DIM, anchor="ra")
    draw_fa(draw, ((x0 + x1) // 2, y0 + 6), "کاتالیزگر سد انرژی فعال‌سازی را کم می‌کند", label, (234, 255, 176), anchor="ma")


def visual_particles(draw, fonts, area, count=60, seed=7) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    rnd = random.Random(seed)
    label = load_font(fonts["medium"], 22)
    for index in range(count):
        cx = rnd.randint(x0 + 20, x1 - 20)
        cy = rnd.randint(y0 + 20, y1 - 20)
        radius = rnd.randint(6, 11)
        color = (110, 168, 255) if index % 3 else MAGENTA
        halo = rnd.randint(6, 22)
        draw.ellipse([cx - radius - halo, cy - radius - halo, cx + radius + halo, cy + radius + halo], fill=_mix(PLUM_1, color, 0.18))
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)
    draw_fa(draw, ((x0 + x1) // 2, y1 - 34), "هر برخورد مؤثر، یک تبدیل است", label, INK_DIM, anchor="ma")


def visual_flow(draw, fonts, area, steps) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 22)
    count = len(steps)
    gap = 16
    width = int((x1 - x0 - gap * (count - 1)) / count)
    box_h = min(int(y1 - y0) - 40, 170)
    top = y0 + max(0, (int(y1 - y0) - 40 - box_h) // 2)
    for index, step in enumerate(steps):
        left = x1 - width - index * (width + gap)
        box = (left, top, left + width, top + box_h)
        color = _mix(MAGENTA, VIOLET, index / max(1, count - 1))
        rounded(draw, box, 18, fill=_mix(PLUM_1, color, 0.28), outline=color, width=2)
        draw_fa(draw, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2 - 18), step, label, INK, anchor="ma",
                max_width=width - 20)
        if index < count - 1:
            mid_y = (box[1] + box[3]) // 2
            draw.line([(left - gap + 2, mid_y), (left - 2, mid_y)], fill=LIME, width=3)


def visual_timeline(draw, fonts, area, nodes) -> None:
    from PIL import ImageFont  # noqa: PLC0415

    x0, y0, x1, y1 = area
    label = load_font(fonts["medium"], 21)
    mid = (y0 + y1) // 2
    draw.line([(x0 + 40, mid), (x1 - 40, mid)], fill=(150, 110, 200), width=4)
    count = len(nodes)
    step = (x1 - x0 - 100) / max(1, count - 1)
    for index, node in enumerate(nodes):
        cx = int(x1 - 50 - index * step)
        color = MAGENTA if index == 0 else (VIOLET if index % 2 else CYAN)
        draw.ellipse([cx - 26, mid - 26, cx + 26, mid + 26], fill=_mix(PLUM_1, color, 0.55), outline=color, width=3)
        draw_ltr(draw, (cx, mid - 14), node[0], load_font(fonts["bold"], 18), INK, anchor="ma")
        draw_fa(draw, (cx, mid + 38), node[1], label, INK_SOFT, anchor="ma", max_width=120)


def visual_formula(draw, fonts, area, formula, note) -> None:
    from PIL import ImageFont  # noqa: PLC0415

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
    rounded(draw, (x0, y0, x1, y1), 26, fill=(255, 255, 255, 16), outline=(255, 45, 120, 120), width=3)
    block = sum(size + 18 for size in sizes)
    top = y0 + max(14, (y1 - y0 - block - 46) // 2)
    for line, size in zip(lines, sizes):
        draw_sci(draw, ((x0 + x1) // 2, top), line, size, fonts, INK, anchor="ma")
        top += size + 18
    if note:
        draw_fa(draw, ((x0 + x1) // 2, top + 6), note, small, INK_DIM, anchor="ma", max_width=width, line_height=36)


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


def render_still(background, fonts, chapter, beat, index, total, target: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415

    image = background.copy()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    margin = 78

    # سربرگ
    brand_font = load_font(fonts["medium"], 22)
    draw_fa(draw, (W - margin, 34), "درس جامع · شیمی ۲ یازدهم · فصل ۲", brand_font, INK_DIM, anchor="ra")
    badge_font = load_font(fonts["semi"], 21)
    badge = chapter.get("badge", "")
    if badge:
        btext = fa_text(badge)
        bw = draw.textlength(btext, font=badge_font) + 42
        draw.rounded_rectangle((margin, 26, margin + bw, 68), radius=21, fill=(255, 45, 120, 40), outline=(255, 45, 120, 170), width=2)
        draw.text((margin + 21, 40), btext, font=badge_font, fill=(255, 217, 230, 255))

    # شمارهٔ فصل/بخش
    counter_font = load_font(fonts["regular"], 20)
    draw_fa(draw, (W - margin, 62), f"{fa_num(index + 1)} از {fa_num(total)}", counter_font, (150, 128, 178), anchor="ra")

    # عنوان بزرگ
    title_font = load_font(fonts["bold"], 52)
    title = beat.get("title") or chapter.get("title", "")
    used = draw_fa(draw, (W - margin, 108), title, title_font, INK, anchor="ra", max_width=W - margin * 2, line_height=76)

    # زیرعنوان‌ها
    sub_font = load_font(fonts["regular"], 27)
    y = 108 + used + 6
    for line in beat.get("lines", [])[:3]:
        if not re.search(r"[\u0600-\u06FF]", str(line)):
            # خط تماماً لاتین (فرمول) را چپ‌به‌راست و راست‌چین رسم می‌کنیم
            draw_sci(draw, (W - margin, y + 6), line, 27, fonts, INK_SOFT, anchor="ra")
            y += 44
            continue
        used_line = draw_fa(draw, (W - margin, y), line, sub_font, INK_SOFT, anchor="ra", max_width=W - margin * 2, line_height=44)
        y += used_line

    # ناحیهٔ گرافیک
    area = (margin, max(y + 14, 330), W - margin, H - 196)
    visual = beat.get("visual") or {}
    kind = visual.get("kind")
    if kind in VISUALS and area[3] - area[1] > 120:
        VISUALS[kind](draw, fonts, area, **visual.get("args", {}))

    # نوار گویندگی (زیرنویس سوخته)
    caption = beat.get("narration", "")
    if caption:
        cap_font = load_font(fonts["regular"], 25)
        lines = wrap_text(draw, caption, cap_font, W - margin * 2 - 48)[:2]
        box_h = 34 + len(lines) * 38
        box = (margin - 16, H - 62 - box_h, W - margin + 16, H - 62)
        draw.rounded_rectangle(box, radius=18, fill=(8, 2, 14, 170), outline=(255, 255, 255, 26), width=1)
        yy = box[1] + 14
        for line in lines:
            draw.text((W - margin, yy), fa_text(line), font=cap_font, fill=(240, 232, 250, 255), anchor="ra")
            yy += 38

    # نوار پیشرفت
    track = (margin, H - 34, W - margin, H - 27)
    draw.rounded_rectangle(track, radius=4, fill=(255, 255, 255, 34))
    filled = margin + int((W - margin * 2) * ((index + 1) / max(1, total)))
    gradient_bar(draw, (margin, H - 34, filled, H - 27), MAGENTA, VIOLET, radius=4)

    image = Image.alpha_composite(image.convert("RGBA"), layer).convert("RGB")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=95)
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


def build_chapter_video(chapter, fonts, background, out_dir: Path) -> Path:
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
    clips = []
    ffmpeg = ffmpeg_bin()

    for index, beat in enumerate(beats):
        still = stills_dir / f"{index + 1:02d}.png"
        render_still(background, fonts, chapter, beat, index, len(beats), still)
        clip = stills_dir / f"{index + 1:02d}.mp4"
        frames = max(2, int(round(beat["duration"] * FPS)))
        zoom_step = 0.00035
        vf = (
            f"scale={W * 2}:{H * 2},"
            f"zoompan=z='min(1.0+{zoom_step}*on,1.09)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s={W}x{H}:fps={FPS},"
            f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0.0, beat['duration'] - 0.35):.2f}:d=0.35"
        )
        run(
            [
                ffmpeg, "-y", "-loop", "1", "-i", str(still),
                "-t", f"{beat['duration']:.3f}",
                "-vf", vf,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-r", str(FPS), str(clip),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        clips.append(clip)

    concat_list = stills_dir / "list.txt"
    # مسیر مطلق لازم است: concat مسیرهای نسبی را نسبت به پوشهٔ فایل فهرست می‌خواند
    concat_list.write_text("".join(f"file '{clip.resolve().as_posix()}'\n" for clip in clips), encoding="utf-8")
    silent_video = stills_dir / "video-silent.mp4"
    try:
        run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(silent_video)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        # اگر جریان‌ها هم‌خوان نبودند، یک بار با بازکدگذاری می‌چسبانیم
        log("[video] چسباندن مستقیم نشد؛ با بازکدگذاری دوباره تلاش می‌کنم")
        run(
            [
                ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-r", str(FPS), str(silent_video),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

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
    background = make_background()

    if args.stills_only:
        for chapter in chapters:
            for index, beat in enumerate(chapter["beats"]):
                beat.setdefault("duration", 5.0)
                render_still(background, fonts, chapter, beat, index, len(chapter["beats"]), out_dir / "stills" / chapter["key"] / f"{index + 1:02d}.png")
        log("[stills] تصاویر ساخته شد")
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

    chapter_files = [build_chapter_video(chapter, fonts, background, out_dir) for chapter in chapters]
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
