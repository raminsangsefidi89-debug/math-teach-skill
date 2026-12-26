#!/usr/bin/env python3
"""ساخت ویدیوی «روش هندسی حل معادله‌های قدر مطلق».

خط تولید:
  ۰) (اختیاری) ساخت گویندگی هر صحنه با مدل محلی Piper و صدای فارسی
     (با `--piper-voice fa_IR-gyro-medium` یا متغیر محیطی PIPER_VOICE؛
     مدل صدا در `.cache/piper-voices/` کش می‌شود و در CI دانلود می‌شود)
  ۱) ساخت فونت TTF از woff2 ریپو (برای رندر متن فارسی با Pillow)
  ۲) خواندن طول هر قطعه‌ی گویندگی (MP3 در narration/) و ساخت زمان‌بندی صحنه‌ها
  ۳) ساخت نوار صدای مستر (گویندگی + پد آرام ساخته‌شده با numpy)
  ۴) رندر فریم‌ها با Pillow و فرستادن مستقیم به ffmpeg (H.264 + AAC، ‏۱۹۲۰×۱۰۸۰، ‏+faststart)
  ۵) ساخت زیرنویس ‏.vtt (قطعه‌بندی با تشخیص سکوت) و تصویر کاور

اجرا:
  python video/absolute-value-geometry/build.py --stage storyboard --out out
  python video/absolute-value-geometry/build.py --stage final      --out out
  python video/absolute-value-geometry/build.py --stage check --frames 8 --out out

نیازمندی‌های محلی: ffmpeg (از imageio-ffmpeg هم پیدا می‌شود)، Pillow، arabic-reshaper،
python-bidi، numpy، fonttools + brotli.
"""

from __future__ import annotations

import argparse
import re
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import arabic_reshaper
from bidi.algorithm import get_display

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FONT_SRC = ROOT / "vendor" / "vazirmatn" / "fonts"
FONT_DIR = HERE / "fonts"
NARR_DIR = HERE / "narration"
LOGO_PATH = ROOT / "assets" / "logo" / "logo-mark-96.png"

SLUG = "absolute-value-geometry"
SITE_URL = "raminsangsefidi89-debug.github.io/math-teach-skill"

W, H, FPS = 1920, 1080, 30
SAMPLE_RATE = 48000
LEAD = 0.40          # فاصله‌ی شروع گویندگی از ابتدای صحنه
TAIL = 1.05          # فضای سکوت پایان صحنه
OPEN_PAD = 0.60      # سکوت پیش از اولین صحنه

# ---------------------------------------------------------------- پالت (هم‌رنگ سایت)

INK = (36, 31, 26)
INK_SOFT = (82, 73, 64)
INK_MUTE = (110, 98, 86)
PAPER = (246, 241, 231)
SURFACE = (252, 249, 243)
SUBTLE = (239, 232, 218)
GRID = (228, 217, 198)
ACCENT = (43, 92, 89)
ACCENT_DEEP = (28, 68, 65)
ACCENT_SOFT = (227, 238, 236)
WARM = (138, 79, 32)
WARM_SOFT = (246, 234, 219)
SUCCESS = (40, 100, 65)
ERROR = (150, 57, 48)
GUIDE = (155, 141, 125)


def log(message: str) -> None:
    print(f"[{SLUG}] {message}", flush=True)


# ---------------------------------------------------------------- متن صحنه‌ها

@dataclass
class Scene:
    sid: str
    text: str            # متن گویندگی (همان چیزی که ساخته شده)
    build: str           # نام تابع رسم صحنه


SCENES = [
    Scene(
        "scene-01",
        "روش هندسی حل معادله‌های قدر مطلق. به جای آنکه نمادها را جابه‌جا کنیم، روی خط اعداد نگاه می‌کنیم. "
        "کلید این است: قدر مطلق یعنی فاصله. عبارت قدر مطلقِ ایکس، فاصله‌ی نقطه‌ی ایکس تا مبدأ را می‌دهد. "
        "پس قدر مطلقِ ایکس برابر دو، فقط دو جواب دارد: دو و منفی دو. چون تنها دو نقطه روی خط اعداد دقیقاً دو واحد با صفر فاصله دارند.",
        "title",
    ),
    Scene(
        "scene-02",
        "حالا کمی جلوتر برویم. قدر مطلقِ ایکس منهای سه یعنی فاصله‌ی ایکس تا عدد سه. پس معادله‌ی قدر مطلقِ ایکس منهای سه برابر پنج را این‌طور می‌خوانیم: همه‌ی نقطه‌هایی را پیدا کن که پنج واحد با سه فاصله دارند. عدد سه می‌شود مرکز.",
        "center",
    ),
    Scene(
        "scene-03",
        "از مرکز، یعنی عدد سه، دو قدم برمی‌داریم. پنج واحد به سمت راست می‌رسیم به هشت. پنج واحد به سمت چپ می‌رسیم به منفی دو. پس جواب‌ها هشت و منفی دو هستند. در یک جمله: معادله‌ی قدر مطلقِ ایکس منهای ای برابر بی، دو نقطه دارد، هر دو به فاصله‌ی بی از ای.",
        "two_steps",
    ),
    Scene(
        "scene-04",
        "اما همیشه دو جواب نداریم. اگر بی صفر باشد، تنها نقطه‌ای که فاصله‌اش تا ای صفر است، خودِ ای است؛ پس یک جواب. و اگر بی منفی باشد، هیچ جوابی نداریم، زیرا فاصله هیچ‌وقت منفی نمی‌شود. پس کافی است به علامت سمت راست نگاه کنید: همان تعیین می‌کند دو جواب داریم، یک جواب، یا هیچ جوابی.",
        "cases",
    ),
    Scene(
        "scene-05",
        "وقتی ضریب ایکس یک نباشد، اول فاصله را واقعی می‌کنیم. مثال: قدر مطلقِ دو ایکس منهای شش برابر هشت. عامل دو را قدر مطلق می‌گیریم و بیرون می‌آوریم: دو ضربدر قدر مطلقِ ایکس منهای سه برابر هشت. طرفین را بر دو تقسیم می‌کنیم و به قدر مطلقِ ایکس منهای سه برابر چهار می‌رسیم. مرکز سه و فاصله چهار؛ پس جواب‌ها منفی یک و هفت‌اند.",
        "coefficient",
    ),
    Scene(
        "scene-06",
        "قدم بعدی: جمع دو فاصله. قدر مطلقِ ایکس منهای یک به‌اضافه‌ی قدر مطلقِ ایکس منهای چهار، یعنی فاصله‌ی ایکس تا یک، به‌همراه فاصله‌ی ایکس تا چهار. حالا ایکس را روی خط اعداد حرکت دهید. تا وقتی میان یک و چهار باشد، مجموع این دو فاصله ثابت می‌ماند و برابر سه است؛ همان فاصله‌ی خودِ دو نقطه.",
        "sum_move",
    ),
    Scene(
        "scene-07",
        "پس اگر مجموع را برابر سه بگیریم، بی‌شمار جواب داریم: همه‌ی اعداد بازه‌ی بسته‌ی یک تا چهار. اما اگر مجموع را برابر پنج بگیریم، باید از بازه بیرون بزنیم. اختلاف دو مقدار، تقسیم بر دو، می‌شود یک. پس از یکیِ طرف اول یکی عقب می‌رویم و از طرف دیگر یکی جلو: جواب‌ها صفر و پنج.",
        "sum_answer",
    ),
    Scene(
        "scene-08",
        "حالت زیبا: قدر مطلقِ ایکس منهای دو برابر قدر مطلقِ ایکس منهای هشت. این معادله می‌گوید نقطه‌ای را پیدا کن که از دو و از هشت فاصله‌ی برابر داشته باشد. روی خط اعداد فقط یک چنین نقطه‌ای وجود دارد: دقیقاً وسط دو عدد. میانگین دو و هشت می‌شود پنج، پس جواب فقط پنج است.",
        "midpoint",
    ),
    Scene(
        "scene-09",
        "همه‌ی این‌ها را نمودار هم می‌گوید. تابع ای برابر قدر مطلقِ ایکس منهای سه، شکلی مثل حرف وِی دارد که رأسش روی محور افقی و در نقطه‌ی سه نشسته است. حالا یک خط افقی به ارتفاع بی را تصور کنید. اگر بی منفی باشد، هیچ برخوردی نداریم. اگر بی صفر باشد، دقیقاً یک برخورد. و اگر بی مثبت باشد، دو برخورد. هر برخورد، یک جواب معادله است.",
        "vgraph",
    ),
    Scene(
        "scene-10",
        "خلاصه‌ی روش هندسی در سه گام. اول مرکز را پیدا کنید، جایی که عبارت داخل قدر مطلق صفر می‌شود. دوم فاصله را بخوانید. سوم از مرکز یکی به راست و یکی به چپ بروید. دو اشتباه رایج را فراموش نکنید: نوشتن فقط یک جواب، و گرفتن مرکزِ مثبت وقتی معادله به شکل ایکس به‌اضافه‌ی سه است؛ آنجا مرکز، منفی سه است. مبحث را در سایت باز کنید و خودتان نقاط را روی خط اعداد جابه‌جا کنید.",
        "summary",
    ),
]


# ---------------------------------------------------------------- ابزارهای کمکی

def ffmpeg_bin() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def ensure_fonts() -> None:
    need = ["Vazirmatn-Regular.ttf", "Vazirmatn-Medium.ttf", "Vazirmatn-Bold.ttf"]
    if all((FONT_DIR / n).exists() for n in need):
        return
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        from fontTools.ttLib import TTFont
    except Exception as exc:  # pragma: no cover
        raise SystemExit(f"fonttools لازم است: {exc}")
    for name in need:
        src = FONT_SRC / name.replace(".ttf", ".woff2")
        if not src.exists():
            raise SystemExit(f"فونت منبع پیدا نشد: {src}")
        try:
            TTFont(str(src)).save(str(FONT_DIR / name))
        except ImportError as exc:
            raise SystemExit(
                "برای تبدیل woff2 به ttl به brotli نیاز است: pip install brotli 'fonttools[woff]'"
            ) from exc
        log(f"ساخت فونت: {name}")


_FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    """فونت وزیرمتن با وزن Regular/Medium/Bold، با کشوی کشیده‌شده."""
    key = (weight, size)
    if key not in _FONTS:
        path = FONT_DIR / f"Vazirmatn-{weight}.ttf"
        if not path.exists():
            path = FONT_DIR / "Vazirmatn-Regular.ttf"
        _FONTS[key] = ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.BASIC)
        try:
            _FONTS[key]._fa_weight = weight
        except AttributeError:
            pass
    return _FONTS[key]


def latin_font(fnt: ImageFont.FreeTypeFont) -> ImageFont.FreeTypeFont:
    """همان اندازه با وزنی که برای رقم و حرف لاتین مناسب‌تر است."""
    weight = getattr(fnt, "_fa_weight", "Regular")
    return font("Bold" if weight == "Bold" else "Medium", int(fnt.size))


def shape(text: str) -> str:
    """متن فارسی را برای رندر بدون HarfBuzz آماده می‌کند (اتصال حروف + جهت)."""
    return get_display(arabic_reshaper.reshape(text))


def _mixed_parts(d, text: str, f_fa, f_lat):
    """متن را به (نوع، رشته‌ی نمایش، عرض) می‌شکند؛ اجرای لاتین شکسته نمی‌شود."""
    parts = []
    for kind, chunk in split_mixed(text):
        pieces = [chunk] if kind == "lat" else chunk.split(" ")
        for piece in pieces:
            if not piece:
                continue
            shown = piece if kind == "lat" else shape(piece)
            fnt = f_lat if kind == "lat" else f_fa
            parts.append((kind, shown, d.textlength(shown, font=fnt)))
    return parts


def mixed_width(d, text: str, f_fa, f_lat) -> float:
    parts = _mixed_parts(d, text, f_fa, f_lat)
    if not parts:
        return 0.0
    space = d.textlength(" ", font=f_fa)
    return sum(w for _, _, w in parts) + space * (len(parts) - 1)


def mixed_runs(d, xy, text, f_fa, f_lat, fill, anchor="ra") -> float:
    """یک خط مخلوط فارسی/لاتین با ترتیب بیدirectional درست.

    Pillow بدون HarfBuzz، رشته‌ی مخلوط را اشتباه می‌چیند (مثلاً a + b را
    b + a نشان می‌دهد). اینجا جمله واژه‌به‌واژه از راست به چپ چیده می‌شود و
    هر اجرای لاتین یکپارچه و چپ‌به‌راست رسم می‌گردد.
    """
    parts = _mixed_parts(d, text, f_fa, f_lat)
    if not parts:
        return 0.0
    space = d.textlength(" ", font=f_fa)
    total = sum(w for _, _, w in parts) + space * (len(parts) - 1)
    vant = anchor[1] if len(anchor) > 1 and anchor[1] in "mabtsd" else "a"
    x, y = xy
    if anchor[0] == "l":
        pen = x + total
    elif anchor[0] == "m":
        pen = x + total / 2
    else:
        pen = x
    for kind, shown, w in parts:
        d.text((pen, y), shown, font=f_lat if kind == "lat" else f_fa, fill=fill, anchor="r" + vant)
        pen -= w + space
    return total


def draw_fa(
    d: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int] | tuple[int, int, int],
    anchor: str = "ra",
    alpha: float = 1.0,
) -> None:
    if alpha <= 0.01:
        return
    col = fill if alpha >= 0.995 else fade(fill, alpha)
    if _lat_run(text):
        mixed_runs(d, xy, text, fnt, latin_font(fnt), col, anchor=anchor)
        return
    d.text(xy, shape(text), font=fnt, fill=col, anchor=anchor)


def blend(c1, c2, t: float):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def fade(color, alpha: float):
    """رنگ را به‌اندازه‌ی alpha از کاغذ به سمت خود می‌کشد (برای محو شدن تدریجی)."""
    if alpha >= 0.999:
        return color
    return blend(PAPER, color, max(0.0, min(1.0, alpha)))


def mix_rgba(base: Image.Image, rect, color, alpha: float) -> None:
    """یک مستطیل نیمه‌شفاف روی تصویر می‌گذارد (فقط ناحیه‌ی مستطیل ترکیب می‌شود)."""
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = (int(round(v)) for v in rect)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    x0 = max(0, min(W - 1, x0))
    y0 = max(0, min(H - 1, y0))
    region = base.crop((x0, y0, min(W, x0 + w), min(H, y0 + h))).convert("RGBA")
    layer = Image.new("RGBA", region.size, color + (int(round(min(1.0, alpha) * 255)),))
    region.alpha_composite(layer)
    base.paste(region.convert("RGB"), (x0, y0))


def ease(t: float) -> float:
    """نرم‌کردن ورودی و خروجی ( easeInOutCubic )."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def seg(now: float, start: float, dur: float = 0.6) -> float:
    """پیشرفت نرم یک رویداد در بازه‌ی زمانی (بر حسب ثانیه)."""
    return ease((now - start) / max(dur, 1e-6))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def fa_len(text: str, fnt) -> float:
    return fa_len.tmp_draw.textlength(shape(text), font=fnt)


class _LenProbe:
    def __init__(self) -> None:
        self.img = Image.new("RGBA", (8, 8))
        self.tmp_draw = ImageDraw.Draw(self.img)


_probe = _LenProbe()
fa_len.tmp_draw = _probe.tmp_draw


def wrap_fa(text: str, fnt, max_w: float) -> list[str]:
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if fa_len(trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- ویوپورت مختصات

@dataclass
class View:
    x0: float
    x1: float
    y0: float
    y1: float
    left: float
    top: float
    right: float
    bottom: float

    def X(self, x: float) -> float:
        return self.left + (x - self.x0) / (self.x1 - self.x0) * (self.right - self.left)

    def Y(self, y: float) -> float:
        return self.bottom - (y - self.y0) / (self.y1 - self.y0) * (self.bottom - self.top)


# ---------------------------------------------------------------- اجزای گرافیکی

def round_rect(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow_head(d, p, angle, size, color, width):
    for da in (math.pi - 0.42, math.pi + 0.42):
        d.line(
            [p, (p[0] + math.cos(angle + da) * size, p[1] + math.sin(angle + da) * size)],
            fill=color,
            width=width,
            joint="curve",
        )


def number_line(
    img,
    d,
    view: View,
    *,
    ticks: list[int],
    appear: float,
    label_step: int = 1,
    strong: int | None = None,
) -> None:
    """خط اعداد: محور، پله‌ها و برچسب‌ها. appear پیشرفت ظاهرشدن (۰ تا ۱) است."""
    y = view.Y(0)
    x_left = view.X(min(ticks)) - 34
    x_right = view.X(max(ticks)) + 34
    span = lerp(x_left, x_right, appear)
    d.line([(x_left, y), (span, y)], fill=INK_SOFT, width=5)
    if appear > 0.94:
        arrow_head(d, (x_right, y), 0.0, 16, INK_SOFT, 5)
        arrow_head(d, (x_left, y), math.pi, 16, INK_SOFT, 5)

    for t in ticks:
        x = view.X(t)
        if x > span:
            continue
        height = 15 if t == 0 else 10
        col = ACCENT if t == strong else INK_SOFT
        d.line([(x, y - height), (x, y + height)], fill=col, width=4 if t == strong else 3)
        if t % label_step == 0:
            d.text((x, y + 22), str(t), font=font("Medium", 27), fill=col, anchor="ma")


def hop_arc(img, d, view: View, x_from: float, x_to: float, *, height: float, progress: float, color, lw=5):
    """کمان فاصله روی خط اعداد، به‌صورت پلکانی (هر واحد یک قوس کوچک)."""
    if progress <= 0.001:
        return
    steps = int(round(abs(x_to - x_from)))
    if steps <= 0:
        return
    unit = 1 if x_to > x_from else -1
    done = progress * steps
    y = view.Y(0)
    for i in range(steps):
        local = min(1.0, max(0.0, done - i))
        if local <= 0:
            break
        a = view.X(x_from + unit * i)
        b = view.X(x_from + unit * (i + 1)) if local >= 1 else view.X(x_from + unit * (i + local))
        mid = (a + b) / 2
        peak = y - height
        pts = []
        n = 14
        for k in range(n + 1):
            tt = k / n
            xx = lerp(a, b, tt)
            yy = y + (peak - y) * 4 * tt * (1 - tt)
            pts.append((xx, yy))
        d.line(pts, fill=color, width=lw, joint="curve")
        if local >= 1:
            ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
            arrow_head(d, pts[-1], ang, 11, color, lw - 1)


def bracket(d, view: View, a: float, b: float, y_val: float, text: str, color, alpha=1.0):
    """براکت افقی زیر خط اعداد با نوشته‌ی فارسی."""
    if alpha <= 0.02:
        return
    xa, xb, y = view.X(a), view.X(b), view.Y(y_val)
    col = fade(color, alpha) if alpha < 0.995 else color
    d.line([(xa, y), (xb, y)], fill=col, width=4)
    d.line([(xa, y - 11), (xa, y + 11)], fill=col, width=4)
    d.line([(xb, y - 11), (xb, y + 11)], fill=col, width=4)
    if text:
        d.text(((xa + xb) / 2, y + 16), shape(text), font=font("Medium", 26), fill=col, anchor="ma")


def dot(d, x, y, r, fill, outline=None, width=3, alpha=1.0):
    if alpha <= 0.02:
        return
    col = fade(fill, alpha) if alpha < 0.995 else fill
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=outline, width=width)


def panel(img, d, box, *, fill=SURFACE, outline=None, radius=26, alpha=1.0):
    mix_rgba(img, box, fill, 0.94 * alpha)
    if outline:
        d.rounded_rectangle(box, radius=radius, outline=fade(outline, alpha), width=3)


def tag(d, view: View, x_val: float, y_val: float, text: str, color, alpha=1.0, size=30):
    if alpha <= 0.02:
        return
    col = fade(color, alpha) if alpha < 0.995 else color
    f_fa = font("Bold", size)
    w = mixed_width(d, text, f_fa, latin_font(f_fa))
    x, y = view.X(x_val), view.Y(y_val)
    pad = 14
    d.rounded_rectangle(
        [x - w / 2 - pad, y - size - pad, x + w / 2 + pad, y + pad],
        radius=14,
        fill=blend(col, (255, 255, 255), 0.86),
        outline=col,
        width=2,
    )
    mixed_runs(d, (x, y - size - 2), text, f_fa, latin_font(f_fa), col, anchor="ma")


def dashed_line(d, p1, p2, color, dash=14, gap=10, width=3, alpha=1.0):
    if alpha <= 0.02:
        return
    col = fade(color, alpha) if alpha < 0.995 else color
    total = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    if total < 1:
        return
    ux, uy = (p2[0] - p1[0]) / total, (p2[1] - p1[1]) / total
    t = 0.0
    while t < total:
        e = min(t + dash, total)
        d.line([(p1[0] + ux * t, p1[1] + uy * t), (p1[0] + ux * e, p1[1] + uy * e)], fill=col, width=width)
        t = e + gap


def heading(img, d, x_right, y, text, size=52, color=INK, alpha=1.0):
    draw_fa(d, (x_right, y), text, font("Bold", size), color, alpha=alpha)


def body_lines(img, d, x_right, y, text, size=32, color=INK_SOFT, max_w=760, lh=1.85, alpha=1.0):
    """پاراگراف راست‌به‌چپ؛ اگر میانش فرمول لاتین باشد، جهت حفظ می‌شود."""
    f = font("Regular", size)
    fl = latin_font(f)
    col = fade(color, alpha) if alpha < 0.995 else color
    space = d.textlength(" ", font=f)
    words = []
    for kind, shown, w in _mixed_parts(d, text, f, fl):
        if kind == "fa":
            for piece in shown.split("\u00a0"):
                if piece:
                    words.append((kind, piece, d.textlength(piece, font=f)))
        else:
            words.append((kind, shown, w))

    lines = []
    cur = []
    cur_w = 0.0
    for kind, shown, w in words:
        add = w if not cur else w + space
        if cur and cur_w + add > max_w:
            lines.append(cur)
            cur = [(kind, shown, w)]
            cur_w = w
        else:
            cur.append((kind, shown, w))
            cur_w += add
    if cur:
        lines.append(cur)

    for i, line in enumerate(lines):
        yy = y + i * size * lh
        pen = x_right
        for kind, shown, w in line:
            d.text((pen, yy), shown, font=fl if kind == "lat" else f, fill=col, anchor="rs")
            pen -= w + space
    return y + len(lines) * size * lh


def _lat_run(txt: str) -> bool:
    return bool(re.search(r"[A-Za-z0-9]", txt))


# کاراکترهایی که یک «اجرای لاتین» (فرمول، عدد یا علامت ریاضی) را می‌سازند.
# نیم‌فاصله (U+200C) عمداً اینجا نیست، وگرنه کلمه‌ی فارسی از وسط شکسته می‌شود.
_LAT_CLASS = r"A-Za-z0-9\u00d7\u2212\u2265\u2264\u00b1\u2013\u00b0\u221a\-+*/=().,\[\]\|{}<> "   # فاصله هم باید داخل کلاس باشد
_SPLIT_RE = re.compile("((?:[" + _LAT_CLASS + "])+)")


def split_mixed(text: str):
    """رشته‌ی مخلوط فارسی/لاتین را به بخش‌های پشت‌سرهم می‌شکند.

    Pillow بدون HarfBuzz جهت را درست نمی‌چیند، پس هر بخش جدا رسم می‌شود:
    بخش فارسی با shape() و بخش لاتین (فرمول/عدد) به‌صورت چپ‌به‌راست.
    """
    raw = []
    for chunk in _SPLIT_RE.split(text):
        if chunk:
            raw.append(("lat" if _lat_run(chunk) else "fa", chunk))
    # فاصله‌های چسبیده به اجرا را به همان اجرا می‌چسبانیم تا تکه‌ی تنها نماند
    parts: list[tuple[str, str]] = []
    for kind, chunk in raw:
        if kind == "lat":
            chunk = chunk.strip()
            if not chunk:
                continue
        if parts and parts[-1][0] == kind:
            parts[-1] = (kind, parts[-1][1] + chunk)
        else:
            parts.append((kind, chunk))
    return parts


def mixed_line(d, xy, text, size=28, color=INK_SOFT, anchor="lm", alpha=1.0, bold=False):
    """یک خط مخلوط، با لنگر lm (چپ)، mm (وسط) یا rm (راست)."""
    if alpha <= 0.01:
        return 0.0
    f = font("Bold" if bold else "Regular", size)
    col = fade(color, alpha) if alpha < 0.995 else color
    return mixed_runs(d, xy, text, f, latin_font(f), col, anchor=anchor)


def mixed_body(img, d, x_right, y, text, size=28, color=INK_SOFT, max_w=560, lh=1.8, alpha=1.0, bold=False):
    """پاراگراف مخلوط فارسی/لاتین (همان body_lines با وزن دلخواه)."""
    return body_lines(img, d, x_right, y, text, size=size, color=color, max_w=max_w, lh=lh, alpha=alpha)


def formula(d, view, x: float, y: float, text: str, size=42, color=ACCENT, anchor="la", alpha=1.0):
    """فرمول لاتین، چپ‌به‌راست و بدون شکل‌دهی عربی."""
    if alpha <= 0.02:
        return
    col = fade(color, alpha) if alpha < 0.995 else color
    d.text((x, y), text, font=font("Medium", size), fill=col, anchor=anchor)



# ---------------------------------------------------------------- پس‌زمینه

_bg_cache: Image.Image | None = None


def background() -> Image.Image:
    global _bg_cache
    if _bg_cache is not None:
        return _bg_cache
    base = Image.new("RGB", (W, H), PAPER)
    # هاله‌های نرم گوشه‌ها، مثل پس‌زمینه‌ی سایت
    for color, box, strength in (
        (ACCENT, (-520, -560, 1180, 640), 64),
        (WARM, (1080, 620, 2560, 1760), 46),
    ):
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse(box, fill=strength)
        base.paste(Image.new("RGB", (W, H), color), (0, 0), mask)
    d = ImageDraw.Draw(base)
    # شبکه‌ی نقطه‌ای ملایم
    for gy in range(90, H - 120, 64):
        for gx in range(90, W - 60, 64):
            d.ellipse([gx, gy, gx + 3, gy + 3], fill=(214, 203, 184))
    _bg_cache = base
    return _bg_cache


def watermark(img, d) -> None:
    """لوگو و آدرس سایت: کوچک، پایین سمت چپ، در همه‌ی فریم‌ها."""
    if LOGO_PATH.exists():
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((56, 56), Image.LANCZOS)
        img.paste(logo, (36, H - 92), logo)
    d.text((104, H - 44), SITE_URL, font=font("Regular", 22), fill=INK_MUTE, anchor="lm")
    d.text((104, H - 66), "آموزش ریاضی فارسی", font=font("Medium", 22), fill=fade(INK_MUTE, 0.75), anchor="lm")


# ---------------------------------------------------------------- صحنه‌ها
# هر تابع: (img, d, t_local, dur) → رسم. قلمرو محتوا: y بین ۱۰۰ تا ۸۰۰ (پایین، جای
# زیرنویس و واترمارک است). متن‌های فارسی راست‌چین، فرمول‌ها چپ‌به‌راست و با ارقام لاتین.

MARGIN_R = W - 110
CONTENT_BOTTOM = 800


def scene_panel(img, d, box, color=ACCENT, alpha=1.0):
    panel(img, d, box, fill=SURFACE, outline=color, alpha=alpha)


def fmt1(v: float) -> str:
    """یک رقم اعشار، بدون منفیِ صفر."""
    if abs(v) < 0.05:
        return "0"
    return f"{v:.1f}".rstrip("0").rstrip(".")


def kv_line(d, x_right, y, label, value, size=34, c_label=INK, c_value=INK, alpha=1.0):
    """برچسب فارسی + مقدار لاتین: فارسی راست‌چین، مقدار در سمت چپِ آن (بدون دوپهلو)."""
    if alpha <= 0.02:
        return
    f_label = font("Bold", size)
    draw_fa(d, (x_right, y), label, f_label, c_label, alpha=alpha)
    w = d.textlength(shape(label), font=f_label)
    d.text((x_right - w - 26, y + size * 0.38), value, font=font("Bold", size + 2), fill=fade(c_value, alpha), anchor="lm")


def note_line(d, text, y, color=INK_SOFT, size=30, x=None, alpha=1.0):
    """یک جمله‌ی فارسی پایین صحنه، راست‌چین."""
    draw_fa(d, (x if x is not None else MARGIN_R, y), text, font("Medium", size), color, alpha=alpha)


# --------------------------------------------------------------- صحنه‌ی ۱: عنوان

def scene_title(img, d, t, dur):
    a = seg(t, 0.1, 0.9)
    scene_panel(img, d, (140, 110, W - 140, 430), ACCENT, a)
    heading(img, d, MARGIN_R - 50, 170, "روش هندسی حل معادله‌های قدر مطلق", size=62, alpha=a)
    body_lines(
        img,
        d,
        MARGIN_R - 50,
        300,
        "قدر مطلق یعنی فاصله؛ مرکز را پیدا کن، بعد دو قدم بردار.",
        size=34,
        color=INK_SOFT,
        max_w=W - 520,
        alpha=seg(t, 0.5, 0.9),
    )

    v = View(-4.6, 4.6, -1.6, 1.6, 240, 490, W - 240, 690)
    appear = seg(t, dur * 0.30, 0.9)
    if appear <= 0:
        return
    number_line(img, d, v, ticks=list(range(-4, 5)), appear=appear, strong=0)
    draw_fa(d, (W - 260, 470), "فاصله تا مبدأ", font("Medium", 28), INK_MUTE, alpha=seg(t, dur * 0.34, 0.8))
    if appear <= 0.9:
        return
    t2 = t - (dur * 0.30 + 0.9)
    right = seg(t2, 0.25, 1.1)
    left = seg(t2, 1.5, 1.1)
    hop_arc(img, d, v, 0, 2, height=58, progress=right, color=ACCENT)
    hop_arc(img, d, v, 0, -2, height=58, progress=left, color=WARM)
    dot(d, v.X(0), v.Y(0), 10, ACCENT_DEEP)
    if right > 0.9:
        dot(d, v.X(2), v.Y(0), 12, ACCENT)
    if left > 0.9:
        dot(d, v.X(-2), v.Y(0), 12, WARM)
    formula(d, None, 250, 745, "|x| = 2", size=54, color=ACCENT_DEEP, alpha=seg(t2, 0.1, 0.8))
    if left > 0.9:
        formula(d, None, 520, 752, "x = 2", size=40, color=ACCENT, alpha=seg(t2, 2.6, 0.7))
        formula(d, None, 720, 752, "x = −2", size=40, color=WARM, alpha=seg(t2, 3.1, 0.7))
        note_line(d, "دو نقطه، به یک اندازه از صفر دورند", 755, x=W - 300, alpha=seg(t2, 3.6, 0.9))


# --------------------------------------------------------------- صحنه‌ی ۲: مرکز

def scene_center(img, d, t, dur):
    heading(img, d, MARGIN_R, 130, "مرکز را از کجا می‌آوریم؟", size=54)
    body_lines(
        img,
        d,
        MARGIN_R,
        220,
        "عبارت داخل قدر مطلق را صفر بگذارید: x − 3 = 0، پس x = 3. همان نقطه مرکز فاصله است.",
        size=31,
        color=INK_SOFT,
        max_w=W - 420,
        alpha=seg(t, 0.6, 1.0),
    )
    v = View(-2.4, 9.8, -1.8, 1.8, 190, 400, W - 190, 660)
    appear = seg(t, 0.25, 0.9)
    number_line(img, d, v, ticks=list(range(-2, 10)), appear=appear, strong=3)
    if appear <= 0.9:
        return
    t2 = t - 1.15
    dot(d, v.X(3), v.Y(0), 14, ACCENT_DEEP)
    tag(d, v, 3, 1.35, "مرکز = 3", ACCENT_DEEP, alpha=seg(t2, 0.2, 0.7), size=30)
    pr = seg(t2, 1.4, 1.5)
    if pr > 0:
        x_to = lerp(3, 8, pr)
        dashed_line(d, (v.X(3), v.Y(0.85)), (v.X(x_to), v.Y(0.85)), WARM, width=4)
        dot(d, v.X(x_to), v.Y(0.85), 11, WARM)
        if pr > 0.96:
            dot(d, v.X(8), v.Y(0), 13, WARM)
            bracket(d, v, 3, 8, -1.15, "۵ واحد فاصله", WARM, alpha=seg(t2, 2.9, 0.7))
    formula(d, None, 200, 700, "|x − 3| = 5", size=56, color=ACCENT_DEEP, alpha=seg(t2, 2.2, 0.9))
    note_line(d, "«پنج واحد با سه فاصله دارند»", 760, size=30, alpha=seg(t2, 3.2, 0.9))


# --------------------------------------------------------------- صحنه‌ی ۳: دو قدم

def scene_two_steps(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "دو قدم برابر از مرکز", size=54)
    v = View(-3.4, 9.4, -1.3, 1.3, 140, 260, 1220, 540)
    appear = seg(t, 0.2, 0.8)
    number_line(img, d, v, ticks=list(range(-3, 10)), appear=appear, strong=3)
    if appear <= 0.9:
        return
    t2 = t - 1.0
    dot(d, v.X(3), v.Y(0), 14, ACCENT_DEEP)
    tag(d, v, 3, 1.02, "a = 3", ACCENT_DEEP, size=30, alpha=1)
    right = seg(t2, 0.25, 1.5)
    left = seg(t2, 2.0, 1.5)
    hop_arc(img, d, v, 3, 8, height=76, progress=right, color=ACCENT)
    hop_arc(img, d, v, 3, -2, height=110, progress=left, color=WARM)
    if right > 0.95:
        dot(d, v.X(8), v.Y(0), 13, ACCENT)
        tag(d, v, 8, 1.02, "a + b = 8", ACCENT, size=30, alpha=seg(t2, 1.8, 0.6))
    if left > 0.95:
        dot(d, v.X(-2), v.Y(0), 13, WARM)
        tag(d, v, -2, 1.02, "a − b = −2", WARM, size=30, alpha=seg(t2, 3.6, 0.6))

    box = (1260, 250, W - 120, 640)
    a = seg(t2, 0.6, 0.9)
    scene_panel(img, d, box, ACCENT, a)
    d.text((box[2] - 40, box[1] + 70), "|x − a| = b", font=font("Bold", 46), fill=fade(INK, a), anchor="ra")
    d.text((box[2] - 40, box[1] + 170), "x = a + b", font=font("Bold", 42), fill=fade(ACCENT, a), anchor="ra")
    d.text((box[2] - 40, box[1] + 250), "x = a − b", font=font("Bold", 42), fill=fade(WARM, a), anchor="ra")
    body_lines(
        img,
        d,
        box[2] - 40,
        box[1] + 310,
        "دو نقطه، به یک اندازه از مرکز دورند.",
        size=27,
        color=INK_SOFT,
        max_w=box[2] - box[0] - 80,
        alpha=seg(t2, 1.2, 0.9),
    )
    formula(d, None, 200, 700, "S = {−2, 8}", size=52, color=ACCENT_DEEP, alpha=seg(t2, 4.2, 0.9))
    note_line(d, "میانگین دو جواب، خودِ مرکز می‌شود", 760, size=29, alpha=seg(t2, 5.0, 0.9))


# --------------------------------------------------------------- صحنه‌ی ۴: سه حالت

def scene_cases(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "سه حالت، با یک نگاه به سمت راست", size=50)
    cards = [
        ("b > 0", "دو جواب", ACCENT, "S = { a − b , a + b }"),
        ("b = 0", "یک جواب", WARM, "S = { a }"),
        ("b < 0", "هیچ جوابی", ERROR, "S = { }"),
    ]
    cw = (W - 260 - 2 * 36) / 3
    for i, (eq, label, color, note) in enumerate(cards):
        x0 = 130 + i * (cw + 36)
        box = (x0, 220, x0 + cw, 630)
        a = seg(t, 0.35 + i * 1.0, 0.8)
        if a <= 0:
            continue
        scene_panel(img, d, box, color, a)
        v = View(-3.2, 3.2, -1.35, 1.35, box[0] + 46, box[1] + 220, box[2] - 46, box[1] + 330)
        number_line(img, d, v, ticks=list(range(-3, 4)), appear=a, strong=0)
        c = box[2] - 40
        d.text((c, box[1] + 60), shape(label), font=font("Bold", 40), fill=fade(color, a), anchor="ra")
        d.text((c, box[1] + 130), eq, font=font("Bold", 46), fill=fade(INK, a), anchor="ra")
        draw_fa(d, (c, box[1] + 355), note, font("Medium", 28), color, alpha=a)
        if i == 0:
            hop_arc(img, d, v, 0, 2, height=44, progress=a, color=ACCENT)
            hop_arc(img, d, v, 0, -2, height=44, progress=a, color=ACCENT)
            dot(d, v.X(-2), v.Y(0), 11, ACCENT)
            dot(d, v.X(2), v.Y(0), 11, ACCENT)
        if i == 1:
            dot(d, v.X(0), v.Y(0), 13, WARM)
        if i == 2:
            dashed_line(d, (v.X(-3), v.Y(-0.7)), (v.X(3), v.Y(-0.7)), ERROR, width=4)
            dot(d, v.X(0), v.Y(0), 9, GUIDE)
            d.line([(v.X(-1.2), v.Y(0.7)), (v.X(1.2), v.Y(-0.7))], fill=fade(ERROR, a), width=7)
            d.line([(v.X(1.2), v.Y(0.7)), (v.X(-1.2), v.Y(-0.7))], fill=fade(ERROR, a), width=7)
    note_line(d, "علامتِ سمت راست تعیین می‌کند: دو جواب، یک جواب یا هیچ جوابی", 710, size=32, color=INK, alpha=seg(t, 3.4, 1.0))


# --------------------------------------------------------------- صحنه‌ی ۵: ضریب ایکس

def scene_coefficient(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "ضریبِ x را اول صاف کنید", size=52)
    steps = [
        ("|2x − 6| = 8", "معادله‌ی اصلی", INK),
        ("2 · |x − 3| = 8", "عامل ۲ را از قدر مطلق بیرون بیاورید", ACCENT),
        ("|x − 3| = 4", "طرفین را بر ۲ تقسیم کنید", WARM),
    ]
    y = 190
    for i, (eq, note, col) in enumerate(steps):
        a = seg(t, 0.35 + i * 1.15, 0.8)
        if a <= 0:
            y += 118
            continue
        box = (150, y, 1180, y + 96)
        scene_panel(img, d, box, col, a)
        d.text((box[2] - 34, y + 48), eq, font=font("Bold", 42), fill=fade(col, a), anchor="rm")
        draw_fa(d, (W - 120, y + 48), note, font("Regular", 29), INK_SOFT, alpha=a)
        if i < 2:
            d.text((665, y + 106), "↓", font=font("Medium", 34), fill=INK_MUTE, anchor="mm")
        y += 118

    v = View(-3.2, 9.2, -1.25, 1.25, 150, 590, 1180, 740)
    a = seg(t, 3.4, 0.9)
    if a > 0:
        number_line(img, d, v, ticks=list(range(-3, 10)), appear=a, strong=3)
        dot(d, v.X(3), v.Y(0), 12, ACCENT_DEEP)
        t2 = t - 4.3
        hop_arc(img, d, v, 3, 7, height=52, progress=seg(t2, 0.2, 1.3), color=ACCENT)
        hop_arc(img, d, v, 3, -1, height=52, progress=seg(t2, 1.5, 1.3), color=WARM)
        if seg(t2, 0.2, 1.3) > 0.95:
            dot(d, v.X(7), v.Y(0), 12, ACCENT)
        if seg(t2, 1.5, 1.3) > 0.95:
            dot(d, v.X(-1), v.Y(0), 12, WARM)
        formula(d, None, 1230, 620, "S = {−1, 7}", size=46, color=ACCENT_DEEP, anchor="lm", alpha=seg(t2, 2.4, 0.8))
        note_line(d, "فاصله‌ی واقعی ۴ است، نه ۸", 700, size=32, color=WARM, x=W - 260, alpha=seg(t2, 3.0, 0.9))


# --------------------------------------------------------------- صحنه‌های ۶ و ۷: جمع دو فاصله

def sum_curve_pts(view: View, n: int = 400):
    """نقاط y = |x-1| + |x-4| فقط تا سقف کادر؛ بیرون از آن بریده می‌شود."""
    pts = []
    for i in range(n + 1):
        x = view.x0 + (view.x1 - view.x0) * i / n
        y = abs(x - 1) + abs(x - 4)
        if y > view.y1:
            if pts:
                break
            continue
        pts.append((view.X(x), view.Y(y)))
    return pts


def sum_axes(d, v: View, ymax: float, grid_lines: bool = True) -> None:
    """محورها برای نمودار جمع دو فاصله؛ برچسب اعداد بالای محور تا با نوارهای فاصله قاطی نشوند."""
    d.line([(v.X(v.x0), v.Y(0)), (v.X(v.x1) + 18, v.Y(0))], fill=INK_SOFT, width=4)
    d.line([(v.X(0), v.Y(v.y0)), (v.X(0), v.Y(v.y1) - 14)], fill=INK_SOFT, width=4)
    for x in range(-1, 7):
        if x < v.x0 or x > v.x1:
            continue
        d.line([(v.X(x), v.Y(0) - 8), (v.X(x), v.Y(0) + 8)], fill=INK_SOFT, width=3)
        d.text((v.X(x) + (14 if x == 0 else 0), v.Y(0) - 14), str(x), font=font("Medium", 24), fill=INK_MUTE, anchor="ms")
    if grid_lines:
        for y in range(1, int(ymax) + 1):
            dashed_line(d, (v.X(v.x0), v.Y(y)), (v.X(v.x1), v.Y(y)), GRID, dash=6, gap=10, width=2)
            d.text((v.X(0) - 14, v.Y(y)), str(y), font=font("Medium", 24), fill=INK_MUTE, anchor="rm")


def sum_view() -> View:
    # دامنه طوری انتخاب شده که کل منحنی داخل کادر نمودار بماند (y ≤ ۶٫۶)
    return View(-1.0, 6.0, -1.0, 6.6, 200, 210, W - 200, 650)


def scene_sum_move(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "جمع دو فاصله", size=52)
    v = sum_view()
    sum_axes(d, v, 6)
    d.line(sum_curve_pts(v), fill=ACCENT, width=6, joint="curve")
    dashed_line(d, (v.X(v.x0), v.Y(3)), (v.X(v.x1), v.Y(3)), GUIDE, dash=8, gap=9, width=2)
    d.text((v.X(v.x1) - 6, v.Y(3) - 12), "3", font=font("Medium", 24), fill=GUIDE, anchor="rm")
    formula(d, None, v.X(2.5), v.Y(1.55), "y = |x − 1| + |x − 4|", size=31, color=ACCENT, anchor="mm")
    dot(d, v.X(1), v.Y(0), 11, WARM)
    dot(d, v.X(4), v.Y(0), 11, WARM)

    p = min(1.0, max(0.0, (t - 1.4) / max(dur - 3.0, 1e-6)))
    x_now = lerp(-0.3, 5.3, (math.sin(p * math.pi * 2 - math.pi / 2) + 1) / 2)
    y_now = abs(x_now - 1) + abs(x_now - 4)
    dashed_line(d, (v.X(x_now), v.Y(0)), (v.X(x_now), v.Y(y_now)), INK_MUTE, dash=8, gap=8, width=3)
    d.line([(v.X(min(x_now, 1)), v.Y(-0.40)), (v.X(max(x_now, 1)), v.Y(-0.40))], fill=ACCENT, width=9)
    d.line([(v.X(min(x_now, 4)), v.Y(-0.78)), (v.X(max(x_now, 4)), v.Y(-0.78))], fill=WARM, width=9)
    dot(d, v.X(x_now), v.Y(y_now), 14, ACCENT_DEEP)
    dot(d, v.X(x_now), v.Y(0), 11, ACCENT_DEEP)

    inside = 1 <= x_now <= 4
    box = (200, 700, W - 200, 800)
    mix_rgba(img, box, ACCENT_SOFT if inside else SUBTLE, 0.96)
    d.rounded_rectangle(box, radius=20, outline=fade(ACCENT, 0.35), width=3)
    draw_fa(d, (box[2] - 40, 718), "مجموع دو فاصله", font("Bold", 34), ACCENT_DEEP, anchor="ra")
    val = f"{y_now:.1f}"
    vf = font("Bold", 40)
    vw = d.textlength(val, font=vf)
    d.rounded_rectangle((box[0] + 34, 706, box[0] + 34 + vw + 46, 766), radius=14, outline=fade(ACCENT, 0.65), width=3)
    d.text((box[0] + 57, 736), val, font=vf, fill=ACCENT_DEEP, anchor="lm")
    msg = "تا وقتی x میان ۱ و ۴ است، مجموع ثابت و برابر ۳ می‌ماند" if inside else "خارج از بازه، مجموع از ۳ بزرگ‌تر می‌شود"
    draw_fa(d, (box[2] - 40, 766), msg, font("Regular", 27), INK_SOFT, anchor="ra")


def scene_sum_answer(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "پاسخِ «جمع دو فاصله»", size=52)
    v = sum_view()
    sum_axes(d, v, 6)
    d.line(sum_curve_pts(v), fill=ACCENT, width=6, joint="curve")
    d.line([(v.X(1), v.Y(3)), (v.X(4), v.Y(3))], fill=WARM, width=13)
    dot(d, v.X(1), v.Y(0), 11, WARM)
    dot(d, v.X(4), v.Y(0), 11, WARM)
    d.text((v.X(1) - 6, v.Y(0) - 14), "1", font=font("Medium", 24), fill=fade(WARM, 1), anchor="ms")
    d.text((v.X(4) + 6, v.Y(0) - 14), "4", font=font("Medium", 24), fill=fade(WARM, 1), anchor="ms")

    c = lerp(3.0, 5.0, ease(min(1.0, max(0.0, (t - dur * 0.40) / max(dur * 0.34, 1e-6)))))
    dashed_line(d, (v.X(v.x0), v.Y(c)), (v.X(v.x1), v.Y(c)), WARM, dash=16, gap=10, width=5)
    d.text((v.X(v.x0) + 12, v.Y(c) - 14), f"c = {fmt1(c)}", font=font("Medium", 27), fill=fade(WARM, 1), anchor="ls")

    if c < 3 - 0.02:
        state_txt, pts = "کمتر از فاصلهٔ دو نقطه: هیچ جوابی نیست", []
    elif abs(c - 3) <= 0.02:
        state_txt, pts = "مساوی فاصلهٔ دو نقطه: کل بازهٔ [1, 4] جواب است", [1, 4]
    else:
        off = (c - 3) / 2
        state_txt, pts = "بزرگ‌تر از فاصلهٔ دو نقطه: دو جواب", [1 - off, 4 + off]
    for px in pts:
        dot(d, v.X(px), v.Y(c), 13, ACCENT_DEEP)
        dashed_line(d, (v.X(px), v.Y(0)), (v.X(px), v.Y(c)), GUIDE, dash=8, gap=8, width=3)
        dot(d, v.X(px), v.Y(0), 10, ACCENT_DEEP)
        d.text((v.X(px), v.Y(0) + 26), f"{px:g}", font=font("Bold", 28), fill=fade(ACCENT_DEEP, 1), anchor="ma")

    box = (200, 690, W - 200, 810)
    mix_rgba(img, box, WARM_SOFT, 0.96)
    d.rounded_rectangle(box, radius=20, outline=fade(WARM, 0.4), width=3)
    mixed_line(d, (box[2] - 40, 722), state_txt, size=32, color=fade(WARM, 0.92), anchor="rm", bold=True)
    off = max(0.0, (c - 3) / 2)
    if abs(off) < 0.02:
        sub = "فاصلهٔ دو نقطه d = 3 و c = 3؛ پس هر x میان آن‌ها جواب است"
    elif c < 3:
        sub = "هیچ x ای این‌قدر فاصله ندارد؛ مجموعه جواب تهی است"
    else:
        sub = f"اختلاف تقسیم بر دو = {fmt1(off)}؛ از هر طرف همین‌قدر بیرون می‌رویم"
    mixed_line(d, (box[2] - 40, 776), sub, size=26, color=INK_SOFT, anchor="rm")


# --------------------------------------------------------------- صحنه‌ی ۸: وسط دو عدد

def scene_midpoint(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "دو قدر مطلق روبه‌روی هم", size=52)
    v = View(-1.4, 11.4, -1.7, 1.7, 170, 300, W - 170, 570)
    appear = seg(t, 0.25, 0.9)
    number_line(img, d, v, ticks=list(range(-1, 12)), appear=appear, strong=5)
    if appear <= 0.9:
        return
    t2 = t - 1.15
    dot(d, v.X(2), v.Y(0), 12, ACCENT)
    dot(d, v.X(8), v.Y(0), 12, WARM)
    tag(d, v, 2, 1.35, "a = 2", ACCENT, size=29)
    tag(d, v, 8, 1.35, "b = 8", WARM, size=29)

    pr = seg(t2, 0.4, 1.7)
    x_now = lerp(2.0, 5.0, pr)
    if pr > 0:
        dashed_line(d, (v.X(2), v.Y(0.62)), (v.X(x_now), v.Y(0.62)), ACCENT, width=5)
        dashed_line(d, (v.X(8), v.Y(0.62)), (v.X(x_now), v.Y(0.62)), WARM, width=5)
        dot(d, v.X(x_now), v.Y(0), 13, ACCENT_DEEP)
    if pr > 0.98:
        bracket(d, v, 2, 5, -1.05, "۳ واحد", ACCENT, alpha=seg(t2, 2.2, 0.7))
        bracket(d, v, 5, 8, -1.05, "۳ واحد", WARM, alpha=seg(t2, 2.6, 0.7))
        dot(d, v.X(5), v.Y(0), 15, ACCENT_DEEP)
        tag(d, v, 5, 1.72, "x = 5", ACCENT_DEEP, size=32, alpha=seg(t2, 3.0, 0.6))
    formula(d, None, 175, 640, "|x − 2| = |x − 8|", size=46, color=INK, alpha=seg(t2, 1.0, 0.8))
    d.text((760, 662), "→", font=font("Medium", 40), fill=INK_MUTE, anchor="mm")
    formula(d, None, 810, 640, "x = (2 + 8) / 2 = 5", size=46, color=ACCENT_DEEP, alpha=seg(t2, 2.2, 0.9))
    note_line(d, "نقطه‌ای با فاصلهٔ برابر از دو عدد، فقط وسط آن‌هاست", 740, size=31, alpha=seg(t2, 3.4, 1.0))


# --------------------------------------------------------------- صحنه‌ی ۹: نمودار V

def scene_vgraph(img, d, t, dur):
    heading(img, d, MARGIN_R, 115, "نگاه نموداری: V و خط افقی", size=50)
    v = View(-3.6, 10.6, -2.4, 7.4, 200, 190, W - 200, 660)
    d.line([(v.X(v.x0), v.Y(0)), (v.X(v.x1) + 18, v.Y(0))], fill=INK_SOFT, width=4)
    d.line([(v.X(v.x0) + 34, v.Y(v.y0)), (v.X(v.x0) + 34, v.Y(v.y1) - 14)], fill=INK_SOFT, width=4)
    ax = v.X(v.x0) + 34
    for y in range(-2, 8):
        if y == 0:
            continue
        dashed_line(d, (ax, v.Y(y)), (v.X(v.x1), v.Y(y)), GRID, dash=6, gap=10, width=2)
        d.text((ax - 14, v.Y(y)), str(y), font=font("Medium", 24), fill=INK_MUTE, anchor="rm")
    for x in range(-3, 11):
        d.line([(v.X(x), v.Y(0) - 8), (v.X(x), v.Y(0) + 8)], fill=INK_SOFT, width=3)
        d.text((v.X(x), v.Y(0) + 16), str(x), font=font("Medium", 24), fill=INK_MUTE, anchor="ma")

    a = seg(t, 0.3, 1.1)
    if a > 0:
        pts = []
        n = 240
        for i in range(n + 1):
            x = v.x0 + (lerp(v.x0, v.x1, a) - v.x0) * i / n
            pts.append((v.X(x), v.Y(abs(x - 3))))
        d.line(pts, fill=ACCENT, width=6, joint="curve")
        if a > 0.95:
            dot(d, v.X(3), v.Y(0), 12, ACCENT_DEEP)
            formula(d, None, v.X(3) + 18, v.Y(0) + 26, "(3, 0)", size=27, color=ACCENT_DEEP, anchor="la")
            formula(d, None, v.X(8.1), v.Y(5.1), "y = |x − 3|", size=30, color=ACCENT, anchor="lm")

    tt = t - 2.3
    if tt > 0:
        cyc = (tt % 9.6) / 9.6
        if cyc < 0.30:
            b = lerp(-1.6, 0.0, ease(cyc / 0.30))
        elif cyc < 0.48:
            b = 0.0
        else:
            b = lerp(0.0, 5.0, ease((cyc - 0.48) / 0.52))
        dashed_line(d, (v.X(v.x0), v.Y(b)), (v.X(v.x1), v.Y(b)), WARM, dash=16, gap=10, width=5)
        label_y = min(v.Y(b) + 36, v.Y(v.y0) - 8)
        if b < 0.05:
            label_y = max(v.Y(0) - 34, v.Y(v.y1) + 30)
        formula(d, None, v.X(v.x1) - 18, label_y, f"y = {fmt1(b)}", size=29, color=WARM, anchor="rm")
        hits = []
        if b > 0.02:
            hits = [3 - b, 3 + b]
        elif abs(b) <= 0.02:
            hits = [3.0]
        for hx in hits:
            if v.x0 <= hx <= v.x1:
                dot(d, v.X(hx), v.Y(b), 13, WARM)
                dashed_line(d, (v.X(hx), v.Y(0)), (v.X(hx), v.Y(b)), GUIDE, dash=8, gap=8, width=3)
                dot(d, v.X(hx), v.Y(0), 10, WARM)
        if b < -0.02:
            label, col = "هیچ برخوردی نیست:  b < 0", ERROR
        elif abs(b) <= 0.02:
            label, col = "دقیقاً یک برخورد:  b = 0", WARM
        else:
            label, col = "دو برخورد:  b > 0", ACCENT
        box = (200, 690, 1120, 790)
        mix_rgba(img, box, SURFACE, 0.94)
        d.rounded_rectangle(box, radius=20, outline=fade(col, 0.35), width=3)
        mixed_line(d, (236, 740), label, size=36, color=col, anchor="lm", bold=True)
        note_line(d, "هر برخورد، یک جواب معادله است", 700, size=31, color=INK, x=W - 220, alpha=seg(tt, 0.6, 0.9))


# --------------------------------------------------------------- صحنه‌ی ۱۰: جمع‌بندی

def scene_summary(img, d, t, dur):
    heading(img, d, MARGIN_R, 120, "خلاصه: مرکز، فاصله، دو قدم", size=54)
    steps = [
        ("۱", "مرکز را پیدا کنید", "عبارت داخل قدر مطلق را صفر بگذارید؛ در |x + 3| مرکز −3 است", ACCENT),
        ("۲", "فاصله را بخوانید", "عدد سمت راست؛ اگر ضریب x یک نیست، اول طرفین را بر آن تقسیم کنید", WARM),
        ("۳", "دو قدم بردارید", "از مرکز یکی به راست و یکی به چپ: a + b و a − b", SUCCESS),
    ]
    y = 214
    for i, (num, title, note, col) in enumerate(steps):
        a = seg(t, 0.4 + i * 1.1, 0.8)
        if a <= 0:
            y += 168
            continue
        box = (140, y, 1290, y + 140)
        scene_panel(img, d, box, col, a)
        d.ellipse([box[2] - 110, y + 28, box[2] - 44, y + 94], fill=fade(col, a))
        d.text((box[2] - 77, y + 61), num, font=font("Bold", 42), fill=SURFACE, anchor="mm")
        draw_fa(d, (box[2] - 146, y + 22), title, font("Bold", 36), col, alpha=a)
        mixed_body(
            img,
            d,
            box[2] - 146,
            y + 76,
            note,
            size=25,
            color=INK_SOFT,
            max_w=box[2] - box[0] - 215,
            alpha=a,
        )
        y += 168

    a = seg(t, 3.9, 0.9)
    if a > 0:
        box = (1330, 214, W - 130, 500)
        panel(img, d, box, fill=(250, 236, 233), outline=ERROR, alpha=a)
        draw_fa(d, (box[2] - 34, box[1] + 24), "دو اشتباه رایج", font("Bold", 34), ERROR, alpha=a)
        mixed_body(
            img,
            d,
            box[2] - 34,
            box[1] + 90,
            "نوشتن فقط یک جواب؛ و گرفتن مرکزِ مثبت در |x + 3| = 5 که مرکز درستش −3 است.",
            size=25,
            color=INK_SOFT,
            max_w=box[2] - box[0] - 68,
            alpha=a,
        )
    a2 = seg(t, 5.4, 1.0)
    if a2 > 0:
        box = (1330, 530, W - 130, 836)
        panel(img, d, box, fill=ACCENT_SOFT, outline=ACCENT, alpha=a2)
        draw_fa(d, (box[2] - 34, box[1] + 24), "تمرین تعاملی", font("Bold", 34), ACCENT_DEEP, alpha=a2)
        mixed_body(
            img,
            d,
            box[2] - 34,
            box[1] + 90,
            "انیمیشن همین مبحث را در سایت باز کنید و خط افقی فاصله را خودتان جابه‌جا کنید.",
            size=25,
            color=INK_SOFT,
            max_w=box[2] - box[0] - 68,
            alpha=a2,
        )
        d.line((box[0] + 34, box[3] - 92, box[2] - 34, box[3] - 92), fill=fade(ACCENT, a2 * 0.35), width=2)
        mixed_body(
            img,
            d,
            box[2] - 34,
            box[3] - 70,
            "با بزرگنمایی، دو برخورد را خودتان بشمارید.",
            size=23,
            color=ACCENT_DEEP,
            max_w=box[2] - box[0] - 68,
            alpha=a2,
        )


SCENE_FUNCS = {
    "title": scene_title,
    "center": scene_center,
    "two_steps": scene_two_steps,
    "cases": scene_cases,
    "coefficient": scene_coefficient,
    "sum_move": scene_sum_move,
    "sum_answer": scene_sum_answer,
    "midpoint": scene_midpoint,
    "vgraph": scene_vgraph,
    "summary": scene_summary,
}


# ---------------------------------------------------------------- صدا

def decode_pcm(path: Path) -> np.ndarray:
    raw = subprocess.run(
        [ffmpeg_bin(), "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def silence_gaps(samples: np.ndarray, thr: float = 0.012, min_gap: float = 0.20) -> list[tuple[int, int, float]]:
    """فاصله‌های سکوت را بر حسب نمونه پیدا می‌کند: (شروع، پایان، طول)."""
    win = int(0.02 * SAMPLE_RATE)
    n = len(samples) // win
    if n == 0:
        return []
    rms = np.sqrt(np.mean(np.abs(samples[: n * win].reshape(n, win)) ** 2, axis=1))
    quiet = rms < thr
    gaps = []
    start = None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * 0.02 >= min_gap:
                gaps.append((start * win, i * win, (i - start) * 0.02))
            start = None
    if start is not None and (n - start) * 0.02 >= min_gap:
        gaps.append((start * win, n * win, (n - start) * 0.02))
    return gaps


def split_sentences(text: str) -> list[str]:
    parts, cur = [], ""
    for ch in text:
        cur += ch
        if ch in ".!?؛":
            parts.append(cur.strip())
            cur = ""
    if cur.strip():
        parts.append(cur.strip())
    return [p for p in parts if p]


def cues_for_scene(text: str, samples: np.ndarray) -> list[tuple[float, float, str]]:
    """با استفاده از سکوت‌های داخلی، جمله‌ها را به بازه‌ی زمانی تطبیق می‌دهد."""
    sents = split_sentences(text)
    if not sents:
        return []
    dur = len(samples) / SAMPLE_RATE
    gaps = silence_gaps(samples)[1:-1]  # بدون سکوت‌های ابتد و انتها
    if len(gaps) >= len(sents) - 1:
        gaps = sorted(gaps, key=lambda g: -g[2])[: len(sents) - 1]
        gaps = sorted(gaps, key=lambda g: g[0])
        bounds = [0.0] + [((g[0] + g[1]) / 2) / SAMPLE_RATE for g in gaps] + [dur]
    else:
        weights = [len(s) for s in sents]
        total = sum(weights) or 1
        bounds = [0.0]
        acc = 0.0
        for w in weights:
            acc += dur * w / total
            bounds.append(acc)
        bounds[-1] = dur
    out = []
    for i, s in enumerate(sents):
        a = bounds[i] + 0.05
        b = bounds[i + 1] - 0.03
        if b <= a:
            b = min(a + 0.4, dur)
        out.append((a, b, s))
    return out


def ambient_pad(seconds: float) -> np.ndarray:
    """پد آرام لا مینور، کاملاً ساخته‌شده با numpy (بدون فایل ثالث)."""
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    voices = [110.0, 164.81, 220.0, 261.63, 329.63]
    mix = np.zeros(n, dtype=np.float32)
    for i, f0 in enumerate(voices):
        det = 1.0 + (i - 2) * 0.0004
        lfo = 0.5 + 0.5 * np.sin(2 * math.pi * (0.045 + 0.012 * i) * t + i)
        env = np.clip(t / 6.0, 0, 1) * np.clip((seconds - t) / 6.0, 0, 1)
        mix += (0.16 + 0.1 * lfo) * np.sin(2 * np.pi * f0 * det * t) * env
        mix += 0.035 * np.sin(2 * np.pi * f0 * 2 * det * t) * env
    mix /= len(voices)
    fade_out = int(seconds * SAMPLE_RATE) - SAMPLE_RATE * 2
    if fade_out > 0:
        ramp = np.ones(SAMPLE_RATE * 2, dtype=np.float32)
        ramp[:] = np.linspace(1, 0, len(ramp))
        mix[fade_out:] *= ramp
    return mix.astype(np.float32)


def build_audio(timeline: list[dict], out_wav: Path) -> np.ndarray:
    total = timeline[-1]["end"] + 0.6
    n = int(total * SAMPLE_RATE)
    master = np.zeros(n, dtype=np.float32)
    narration = np.zeros(n, dtype=np.float32)
    for item in timeline:
        clip = item["pcm"]
        start = int(item["voice_start"] * SAMPLE_RATE)
        end = min(n, start + len(clip))
        chunk = clip[: end - start]
        if len(chunk) > 40:
            fade = min(40, len(chunk) // 4)
            ramp_in = np.linspace(0, 1, fade, dtype=np.float32)
            ramp_out = np.linspace(1, 0, fade, dtype=np.float32)
            chunk = chunk.copy()
            chunk[:fade] *= ramp_in
            chunk[-fade:] *= ramp_out
        narration[start:end] += chunk
    pad = ambient_pad(total) * 0.30
    mixed = narration * 0.98 + pad
    peak = float(np.max(np.abs(mixed))) or 1.0
    mixed = mixed * (0.89 / peak)
    stereo = np.stack([mixed, mixed], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())
    log(f"صدای مستر: {total:.1f} ثانیه، پیک {peak:.2f}")
    return mixed


# ---------------------------------------------------------------- زیرنویس

def vtt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def write_vtt(blocks: list[tuple[float, float, str]], path: Path) -> None:
    lines = ["WEBVTT", ""]
    for i, (a, b, text) in enumerate(blocks, start=1):
        lines.append(str(i))
        lines.append(f"{vtt_time(a)} --> {vtt_time(b)} line:88% position:50% align:middle")
        lines.append(text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    log(f"زیرنویس: {len(blocks)} کيو در {path.name}")


# ---------------------------------------------------------------- رندر

@dataclass
class Render:
    timeline: list[dict]
    cues: list[tuple[float, float, str]] = field(default_factory=list)

    def scene_at(self, t: float):
        # صحنه‌ها پیوسته‌اند و پیش از شروع هر صحنه یک فاصله‌ی کوتاه سکوت هست؛
        # در آن فاصله، صحنه‌ی بعدی با زمان منفی رسم می‌شود (کادر خالیِ گذار).
        for item in self.timeline:
            if t < item["end"]:
                return item
        return self.timeline[-1]

    def caption_at(self, t: float) -> str:
        for a, b, text in self.cues:
            if a <= t <= b:
                return text
        return ""


def draw_caption(img, d, text: str) -> None:
    """نوار زیرنویس فارسی؛ پایین کادر اما بالای واترمارک، تا روی هم نیفتند."""
    if not text:
        return
    lines, f = [], None
    for size in (34, 30, 27):
        cand = font("Medium", size)
        wrapped = wrap_fa(text, cand, W - 560)
        if len(wrapped) <= 2 or size == 27:
            lines, f = wrapped[:2], cand
            break
    if not lines:
        return
    line_h = 60
    box_h = len(lines) * line_h + 26
    bottom = H - 100
    top = bottom - box_h
    mix_rgba(img, (260, top, W - 260, bottom), (15, 13, 11), 0.74)
    for i, line in enumerate(lines):
        d.text((W / 2, top + 14 + i * line_h + line_h / 2 - 2), shape(line), font=f, fill=(252, 249, 243), anchor="mm")


def render_frame(rend: Render, t: float) -> Image.Image:
    img = background().copy()
    d = ImageDraw.Draw(img, "RGBA")
    item = rend.scene_at(t)
    SCENE_FUNCS[item["build"]](img, d, t - item["start"], item["dur"])
    watermark(img, d)
    draw_caption(img, d, rend.caption_at(t))
    return img


def sample_frames(rend: Render, out_dir: Path, count: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    total = rend.timeline[-1]["end"]
    for i in range(count):
        t = total * (i + 0.5) / count
        img = render_frame(rend, t)
        p = out_dir / f"check-{i + 1:02d}.png"
        img.save(p)
        log(f"فریم نمونه {i + 1}/{count} در t={t:.1f}s → {p.name}")


def storyboard(rend: Render, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for item in rend.timeline:
        for j, frac in enumerate((0.35, 0.7)):
            t = item["start"] + item["dur"] * frac
            img = render_frame(rend, t)
            p = out_dir / f"storyboard-{item['sid']}-{j + 1}.png"
            img.resize((960, 540), Image.LANCZOS).save(p)
    log(f"استوری‌بورد در {out_dir}")


def encode_video(rend: Render, audio_wav: Path, out_mp4: Path, preset: str, crf: int) -> None:
    total = rend.timeline[-1]["end"]
    n_frames = int(round(total * FPS))
    cmd = [
        ffmpeg_bin(),
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(audio_wav),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "high",
        "-level",
        "4.1",
        "-g",
        str(FPS * 2),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        str(SAMPLE_RATE),
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    t0 = 0.0
    for i in range(n_frames):
        t = i / FPS
        img = render_frame(rend, t)
        proc.stdin.write(img.tobytes())
        if i % (FPS * 15) == 0:
            log(f"پیشرفت رندر: {i}/{n_frames} فریم ({100 * i / n_frames:.0f}%)")
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="ignore")
    code = proc.wait()
    if code != 0:
        raise SystemExit(f"ffmpeg خطا داد:\n{err[-3000:]}")
    log(f"ویدیو ساخته شد: {out_mp4} ({out_mp4.stat().st_size / 1e6:.1f} MB)")


def compress_site_copy(src: Path, dst: Path, crf: int = 30, height: int = 720) -> bool:
    """نسخه‌ی سبک‌تر برای commit در media/ (همان‌جا که مرورگر از آن پخش می‌کند).

    لینک دارایی ریلیز GitHub با Content-Disposition: attachment تمام می‌شود و در
    تگ <video> کار نمی‌کند، پس فایل باید از خودِ سایت سرو شود. اگر خروجی بزرگ‌تر
    از منبع شد، همان منبع کپی می‌شود (بدون افت بی‌جهت).
    """
    if not src.exists():
        log(f"هشدار: فایل {src} برای نسخه‌ی سایت پیدا نشد")
        return False
    cmd = [
        ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-vf", f"scale=-2:{height}:flags=lanczos",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
        "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "96k", "-ac", "2",
        str(dst),
    ]
    log(f"ساخت نسخه‌ی سایت ({height}p) در {dst}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        log("خطای ffmpeg در فشرده‌سازی: " + (res.stderr or "")[-400:])
        return False
    if dst.stat().st_size >= src.stat().st_size:
        shutil.copyfile(src, dst)
        log("نسخه‌ی فشرده بزرگ‌تر از منبع بود؛ منبع کپی شد")
    log(
        f"نسخه‌ی سایت: {dst.name} = {dst.stat().st_size / 1024 / 1024:.1f}MB "
        f"(منبع {src.stat().st_size / 1024 / 1024:.1f}MB)"
    )
    return True


def make_poster(rend: Render, out_dir: Path) -> None:
    img = background().copy()
    d = ImageDraw.Draw(img, "RGBA")
    SCENE_FUNCS["title"](img, d, rend.timeline[0]["dur"] * 0.75, rend.timeline[0]["dur"])
    watermark(img, d)
    png = out_dir / f"{SLUG}-poster.png"
    webp = out_dir / f"{SLUG}-poster.webp"
    img.save(png)
    img.convert("RGB").save(webp, "WEBP", quality=88)
    log(f"کاور: {webp.name}")


def generate_edge_narration(voice_name: str) -> str:
    """ساخت گویندگی هر صحنه با صدای Neural فارسی Edge و ذخیره در narration/."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from video.tts.edge_engine import synth_to_mp3

    log(f"ساخت گویندگی با Edge TTS — صدا: {voice_name}")
    NARR_DIR.mkdir(parents=True, exist_ok=True)
    for sc in SCENES:
        mp3 = NARR_DIR / f"{sc.sid}.mp3"
        synth_to_mp3(sc.text, mp3, voice_name)
        if not mp3.exists():
            raise SystemExit(f"ساخت گویندگی Edge برای {sc.sid} ناموفق بود؛ MP3 ساخته نشد")
        log(f"گویندگی Edge ساخته شد: {sc.sid}")
    return voice_name


def generate_piper_narration(voice_name: str) -> str:
    """ساخت گویندگی هر صحنه با مدل محلی Piper و جایگزینی MP3های narration/.

    موتور همان `video/tts/piper_engine.py` ریپو است (بسته‌ی piper-tts،
    همان پروژه‌ی Piper). نام برگشتی، صدای نهاییِ تأییدشده است.
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from video.tts.piper_engine import resolve_voice, synth_to_wav, to_mp3

    voice = resolve_voice(voice_name)
    log(f"ساخت گویندگی با Piper — صدا: {voice}")
    NARR_DIR.mkdir(parents=True, exist_ok=True)
    for sc in SCENES:
        wav = NARR_DIR / f"{sc.sid}.wav"
        mp3 = NARR_DIR / f"{sc.sid}.mp3"
        try:
            synth_to_wav(sc.text, wav, voice)
            to_mp3(wav, mp3)
        finally:
            if wav.exists():
                wav.unlink()
        if not mp3.exists():
            raise SystemExit(f"ساخت گویندگی Piper برای {sc.sid} ناموفق بود؛ MP3 ساخته نشد")
        log(f"گویندگی Piper ساخته شد: {sc.sid}")
    return voice


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["storyboard", "final", "check"], default="check")
    ap.add_argument("--out", default="out")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--site-out", default=str(ROOT / "media"), help="پوشه‌ی نسخه‌ی سایت (media/)")
    ap.add_argument("--site-crf", type=int, default=30)
    ap.add_argument("--no-site-copy", action="store_true", help="نسخه‌ی 720p داخل media/ نساز")
    ap.add_argument(
        "--edge-voice",
        default=None,
        help="نام صدای Edge برای ساخت دوباره‌ی گویندگی (بهترین صدای فارسی: fa-IR-DilaraNeural)؛ "
        "پیش‌فرض از متغیر محیطی EDGE_VOICE و بر Piper مقدم است",
    )
    ap.add_argument(
        "--piper-voice",
        default=None,
        help="نام صدای فارسی Piper برای ساخت دوباره‌ی گویندگی (مثل fa_IR-gyro-medium)؛ "
        "پیش‌فرض از متغیر محیطی PIPER_VOICE خوانده می‌شود و نبودنش یعنی MP3های فعلی narration/",
    )
    args = ap.parse_args()

    ensure_fonts()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ۰) گویندگی تازه (Edge مقدم بر Piper است؛ اگر صدا خواسته شده باشد)
    voice_label = "Arena TTS (fa) — صدای انتخاب‌شده‌ی کاربر"
    requested_edge = args.edge_voice or os.environ.get("EDGE_VOICE") or None
    requested_voice = args.piper_voice or os.environ.get("PIPER_VOICE") or None
    if requested_edge:
        resolved_edge = generate_edge_narration(requested_edge)
        voice_label = f"Microsoft Edge TTS (fa) — {resolved_edge}"
    elif requested_voice:
        resolved_voice = generate_piper_narration(requested_voice)
        voice_label = f"Piper (مدل محلی) — {resolved_voice}"

    # ۱) زمان‌بندی صحنه‌ها از روی طول گویندگی
    timeline: list[dict] = []
    cursor = OPEN_PAD
    for sc in SCENES:
        mp3 = NARR_DIR / f"{sc.sid}.mp3"
        if not mp3.exists():
            raise SystemExit(f"قطعه‌ی گویندگی نبود: {mp3}")
        pcm = decode_pcm(mp3)
        dur = len(pcm) / SAMPLE_RATE
        item = {
            "sid": sc.sid,
            "build": sc.build,
            "text": sc.text,
            "start": cursor + LEAD,
            "voice_start": cursor + LEAD,
            "end": cursor + LEAD + dur + TAIL,
            "dur": LEAD + dur + TAIL,
            "pcm": pcm,
            "speech": dur,
        }
        item["scene_start"] = item["start"] - LEAD
        timeline.append(item)
        cursor = item["end"]
        log(f"{sc.sid}: گفتار {dur:.1f}s → صحنه {item['dur']:.1f}s")

    rend = Render(timeline=timeline)

    # ۲) زیرنویس
    cues: list[tuple[float, float, str]] = []
    for item in timeline:
        for a, b, text in cues_for_scene(item["text"], item["pcm"]):
            cues.append((item["start"] + a, item["start"] + b, text))
    rend.cues = cues
    write_vtt(cues, out_dir / f"{SLUG}.fa.vtt")

    total = timeline[-1]["end"]
    log(f"طول ویدیو: {total:.1f} ثانیه، {int(total * FPS)} فریم")

    if args.stage == "storyboard":
        storyboard(rend, out_dir / "storyboard")
        return
    if args.stage == "check":
        sample_frames(rend, out_dir / "frames", args.frames)
        return

    # ۳) صدا
    audio_wav = out_dir / f"{SLUG}-audio.wav"
    if args.no_audio:
        silence = np.zeros(int((total + 0.6) * SAMPLE_RATE), dtype=np.float32)
        pcm = (np.stack([silence, silence], axis=1) * 32767).astype("<i2")
        with wave.open(str(audio_wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(pcm.tobytes())
    else:
        build_audio(timeline, audio_wav)

    # ۴) رندر و کدگذاری
    full_mp4 = out_dir / f"{SLUG}.mp4"
    encode_video(rend, audio_wav, full_mp4, args.preset, args.crf)
    make_poster(rend, out_dir)

    # قطعه‌های گویندگی هم کنار خروجی بروند تا در artifact قابل برداشتن و commit باشند
    narr_out = out_dir / "narration"
    narr_out.mkdir(parents=True, exist_ok=True)
    for sc in SCENES:
        src = NARR_DIR / f"{sc.sid}.mp3"
        if src.exists():
            shutil.copyfile(src, narr_out / src.name)

    # ۵) نسخه‌ی سایت: همان فایل باید در media/ commit شود تا مرورگر پخشش کند
    site_size = None
    if not args.no_site_copy:
        site_dir = Path(args.site_out)
        site_dir.mkdir(parents=True, exist_ok=True)
        site_mp4 = site_dir / f"{SLUG}.mp4"
        if compress_site_copy(full_mp4, site_mp4, crf=args.site_crf):
            for name in (f"{SLUG}.fa.vtt", f"{SLUG}-poster.webp"):
                for src in (out_dir / name, ROOT / "media" / name):
                    if src.exists() and src.resolve() != (site_dir / name).resolve():
                        shutil.copyfile(src, site_dir / name)
                        break
            site_size = round(site_mp4.stat().st_size / 1024 / 1024, 1)

    report = {
        "slug": SLUG,
        "siteCopyMB": site_size,
        "seconds": round(total, 2),
        "fps": FPS,
        "size": W,
        "scenes": [
            {"sid": i["sid"], "start": round(i["start"], 2), "dur": round(i["dur"], 2), "speech": round(i["speech"], 2)}
            for i in timeline
        ],
        "subtitle_cues": len(cues),
        "voice": voice_label,
        "note": "گویندگی با موتور تبدیل متن به گفتار فارسی ساخته شد؛ فایل‌های MP3 در narration/ هستند.",
    }
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    log("گزارش ساخت در report.json ذخیره شد")


if __name__ == "__main__":
    main()
