#!/usr/bin/env python3
"""آزمون تشخیصی رسم متن فارسی: محیط سندباکس در برابر رانر گیت‌هاب.

متن نمونه با همان مسیر build.py (arabic_reshaper + python-bidi) آماده و رسم
می‌شود؛ بعد تصویر به هنر اسکی تبدیل و در لاگ چاپ می‌شود تا جهت حروف قابل
مقایسه باشد. هیچ فایل بیرونی لازم نیست: فونت از vendor/vazirmatn خوانده
می‌شود و در صورت نیاز woff2 → ttf تبدیل می‌شود.
"""

from __future__ import annotations

import sys
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "vazirmatn" / "fonts"


def font_path() -> Path:
    for candidate in sorted(VENDOR.glob("*.woff2")):
        if "Bold" in candidate.name or "bold" in candidate.name:
            break
    else:
        candidate = sorted(VENDOR.glob("*.woff2"))[0]
    target = ROOT / "out" / "probe-font.ttf"
    target.parent.mkdir(parents=True, exist_ok=True)
    from fontTools.ttLib import TTFont  # noqa: PLC0415

    font = TTFont(str(candidate))
    font.flavor = None
    font.save(str(target))
    return target


def shape(text: str) -> str:
    reshaper = arabic_reshaper.ArabicReshaper(configuration={"delete_harakat": False})
    return get_display(reshaper.reshape(text))


def ascii_art(image: Image.Image, width: int = 96, height: int = 22) -> str:
    small = image.convert("L").resize((width, height))
    rows = []
    for y in range(height):
        row = "".join("#" if small.getpixel((x, y)) < 128 else "." for x in range(width))
        rows.append(row)
    return "\n".join(rows)


def render(path, shaped: str, layout) -> str:
    kwargs = {} if layout is None else {"layout_engine": layout}
    font = ImageFont.truetype(str(path), 64, **kwargs)
    canvas = Image.new("L", (700, 120), 255)
    ImageDraw.Draw(canvas).text((20, 16), shaped, font=font, fill=0)
    box = canvas.point(lambda v: 255 - v).getbbox() or (0, 0, 200, 80)
    return ascii_art(canvas.crop(box))


def main() -> int:
    print("pillow", Image.__version__, "raqm:", features.check("raqm"))
    text = "شروع فصل"
    shaped = shape(text)
    print("logical:", text)
    print("shaped :", shaped)
    path = font_path()
    import hashlib  # noqa: PLC0415

    for label, layout in (("default", None), ("basic", ImageFont.Layout.BASIC)):
        art = render(path, shaped, layout=layout)
        digest = hashlib.sha256(art.encode("utf-8")).hexdigest()[:16]
        print(f"layout {label}: sha={digest}")
        print(art)
        print(f"::error title={label}-sha::{digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
