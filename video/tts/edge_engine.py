"""گویندگی فارسی با صدای Neural سرویس Microsoft Edge.

ساخت صدا آنلاین است (متن به سرویس Edge فرستاده می‌شود)، اما خروجی MP3 در
`narration/` ذخیره می‌شود تا رندرهای بعدی کاملاً آفلاین و تکرارپذیر باشند.
صدای پیش‌فرض بهترین گزینهٔ فارسی است: `fa-IR-DilaraNeural`.

نمونه:

    EDGE_VOICE=fa-IR-DilaraNeural python video/absolute-value-geometry/build.py --stage final --out out
"""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_VOICE = "fa-IR-DilaraNeural"


def _ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg  # noqa: PLC0415

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover
        return shutil.which("ffmpeg")


def synth_to_mp3(text: str, mp3_path: Path, voice_name: str = DEFAULT_VOICE) -> Path:
    """یک خط متن را به MP3 نرمال‌شده تبدیل می‌کند."""
    try:
        import edge_tts  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("edge-tts نصب نیست. با «pip install edge-tts» نصبش کن.") from exc

    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    raw = mp3_path.with_suffix(".raw.mp3")
    asyncio.run(edge_tts.Communicate(text, voice_name).save(str(raw)))
    if not raw.exists() or raw.stat().st_size == 0:
        raise SystemExit(f"ساخت صدای Edge برای {voice_name} ناموفق بود؛ MP3 ساخته نشد")

    exe = _ffmpeg()
    if exe:
        subprocess.run(
            [
                exe, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(raw),
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", "48000", "-b:a", "128k",
                str(mp3_path),
            ],
            check=True,
        )
        raw.unlink(missing_ok=True)
    else:  # pragma: no cover - ffmpeg در CI همیشه هست
        print("[warn] ffmpeg نبود؛ MP3 خام می‌ماند.", file=sys.stderr)
        shutil.move(str(raw), str(mp3_path))
    return mp3_path
