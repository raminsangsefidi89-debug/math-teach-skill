"""یک درگاه برای همهٔ موتورهای گویندگی محلی فارسی.

ویدیوها این‌جا فقط صدا را می‌خواهند؛ موتور با ``TTS_ENGINE`` و گوینده با
``TTS_VOICE`` (یا ``PIPER_VOICE``) انتخاب می‌شود، پس عوض کردن صدا نیازی به دست
زدن به کد صحنه‌ها ندارد. پیش‌فرض: ``chatterbox`` با صدای ``voice1``؛
برای استفاده از Audio8 (از RenderingReal) ``TTS_ENGINE=audio8`` بگذارید.

موتورها:

- ``audio8`` — ``ArminRahimi/Audio8-TTS-Persian`` از کپی وندورشده‌ی
  ``vendor/Audio8-Persian-TTS`` (آداپتر ``video/tts/audio8_engine.py``)
- ``chatterbox`` — ``amirzandi/Chatterbox-Persian-TTS`` (``chatterbox_voice1/2``)
- ``piper`` — صداهای رسمی Piper (``fa_IR-*``)
- ``hf`` — مدل‌های VITS سازگار با Piper روی Hugging Face (``alifthi_s0``..``alifthi_s6``)
- ``mms`` — ``facebook/mms-tts-fas``

همه روی ماشین خودمان اجرا می‌شوند.
"""

from __future__ import annotations

import os
import subprocess
import wave
from pathlib import Path

from video.tts import piper_engine

DEFAULT_ENGINE = os.environ.get("TTS_ENGINE", "chatterbox").strip().lower()
DEFAULT_VOICE = os.environ.get("PIPER_VOICE", os.environ.get("TTS_VOICE", "")).strip() or None


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate() or 22050)


def _ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg  # noqa: PLC0415

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover
        import shutil

        return shutil.which("ffmpeg")


def normalize(path: Path, rate: int = 44100) -> Path:
    exe = _ffmpeg()
    if not exe:
        return path
    tmp = path.with_name(path.stem + ".norm.wav")
    subprocess.run(
        [exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
         "-ac", "1", "-ar", str(rate), "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    tmp.replace(path)
    return path


def _chatterbox_line(text: str, wav_path: Path, voice: str) -> Path:
    """گویندگی با چترباکس فارسی؛ مدل یک بار در همین فرایند ساخته می‌شود."""
    global _CHATTERBOX
    from video.tts import torch_tts  # noqa: PLC0415

    if _CHATTERBOX is None:
        _CHATTERBOX = torch_tts.load_chatterbox()
    return torch_tts.chatterbox_generate(_CHATTERBOX, text, wav_path, voice)


_CHATTERBOX = None


def synth_line(
    text: str,
    wav_path: Path,
    voice: str | None = None,
    engine: str | None = None,
    length_scale: float = 0.95,
    sentence_silence: float = 0.1,
) -> Path:
    """یک خط متن را با موتور انتخاب‌شده به WAV تبدیل می‌کند."""
    engine = (engine or DEFAULT_ENGINE or "piper").strip().lower()
    voice = voice or DEFAULT_VOICE
    wav_path.parent.mkdir(parents=True, exist_ok=True)

    if engine == "audio8":
        from video.tts import audio8_engine  # noqa: PLC0415

        # Audio8 کد صدای نامدار ندارد؛ voice فقط اگر مسیر کلیپ مرجع باشد استفاده می‌شود.
        audio8_engine.synth_line(text, wav_path, voice=voice)
        return normalize(wav_path)
    if engine == "piper":
        piper_engine.synth_to_wav(
            text,
            wav_path,
            piper_engine.resolve_voice(voice),
            length_scale=length_scale,
            sentence_silence=sentence_silence,
        )
    elif engine == "hf":
        from video.tts import hf_voices  # noqa: PLC0415

        name = voice or "alifthi_s0"
        hf_voices.synth(text, wav_path, name, length_scale=length_scale)
        return wav_path
    elif engine == "mms":
        from video.tts import torch_tts  # noqa: PLC0415

        torch_tts.mms_line(text, wav_path)
        return normalize(wav_path)
    elif engine == "chatterbox":
        from video.tts import torch_tts  # noqa: PLC0415

        global _CHATTERBOX
        if _CHATTERBOX is None:
            _CHATTERBOX = torch_tts.load_chatterbox()
        torch_tts.chatterbox_generate(_CHATTERBOX, text, wav_path, voice or "voice1")
        return normalize(wav_path)
    else:
        raise SystemExit(f"موتور گویندگی ناشناخته: {engine}")

    return normalize(wav_path)
