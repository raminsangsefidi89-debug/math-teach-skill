"""گویندگی فارسی با مدل محلی Piper.

مدل روی همان ماشینی اجرا می‌شود که ویدیو را می‌سازد (GitHub Actions یا لپ‌تاپ
خودت) و هیچ درخواستی به هیچ سرویس گویندگی ابری نمی‌رود. صداها یک بار دانلود و
در `.cache/piper-voices/` نگه داشته می‌شوند.

نمونه‌ها:

    python -m video.tts.piper_engine voices
    python -m video.tts.piper_engine audition --out out/tts-audition
    python -m video.tts.piper_engine synth --lines lines.json --out out/tts --voice fa_IR-gyro-medium
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VOICES_DIR = Path(os.environ.get("PIPER_VOICES_DIR", REPO_ROOT / ".cache" / "piper-voices"))

# ترتیب ترجیح صداهای فارسی؛ هر کدام نبود، بعدی امتحان می‌شود.
PREFERRED_VOICES = [
    "fa_IR-gyro-medium",
    "fa_IR-amir-medium",
    "fa_IR-reza_ibrahim-medium",
    "fa_IR-amir-x_low",
]


def _piper():
    try:
        import piper  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "piper-tts نصب نیست. با «pip install piper-tts» نصبش کن."
        ) from exc
    return piper


def available_voices() -> list[str]:
    """همهٔ صداهای فارسی موجود در مخزن رسمی صداهای Piper."""
    from piper.download_voices import get_voices  # noqa: PLC0415

    try:
        data = get_voices()
    except Exception as exc:  # pragma: no cover - شبکه
        print(f"[warn] فهرست صداها خوانده نشد: {exc}", file=sys.stderr)
        return []
    return sorted(name for name in data if name.startswith("fa_") or name.startswith("fa-"))


VOICE_NAME_RE = re.compile(r"^[a-z]{2,3}_[A-Z]{2,3}-[A-Za-z0-9_']+-[A-Za-z0-9_]+$")


def is_valid_voice_name(name: str | None) -> bool:
    return bool(name) and bool(VOICE_NAME_RE.match(name.strip()))


def resolve_voice(requested: str | None = None) -> str:
    """صدای خواسته‌شده یا اولین صدای فارسی موجود.

    نام نامعتبر (مثلاً با خط تیره به‌جای زیرخط که Piper نمی‌پذیرد) نادیده گرفته
    می‌شود تا گویندگی بی‌صدا نماند.
    """
    for candidate in (requested, os.environ.get("PIPER_VOICE")):
        if candidate and is_valid_voice_name(candidate):
            return candidate.strip()
        if candidate:
            print(
                f"[warn] نام صدا نامعتبر است ({candidate!r})؛ صدای پیش‌فرض انتخاب می‌شود.",
                file=sys.stderr,
            )
    found = available_voices()
    for candidate in PREFERRED_VOICES:
        if candidate in found:
            return candidate
    if found:
        return found[0]
    return PREFERRED_VOICES[0]


def ensure_model(voice_name: str) -> Path:
    """مدل صدا را (در صورت نبود) دانلود و مسیر فایل onnx را برمی‌گرداند."""
    from piper.download_voices import download_voice  # noqa: PLC0415

    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    model_path = VOICES_DIR / f"{voice_name}.onnx"
    if not model_path.exists():
        print(f"[tts] دانلود صدای {voice_name} …", file=sys.stderr)
        download_voice(voice_name, VOICES_DIR)
    if not model_path.exists():
        raise SystemExit(f"مدل {voice_name} پیدا نشد در {VOICES_DIR}")
    return model_path


def synth_to_wav(
    text: str,
    wav_path: Path,
    voice_name: str,
    length_scale: float = 1.0,
    noise_scale: float = 0.667,
    noise_w_scale: float = 0.8,
    sentence_silence: float = 0.18,
    speaker_id: int | None = None,
) -> Path:
    """یک خط متن را به WAV تبدیل می‌کند.

    ``speaker_id`` برای مدل‌های چندگوینده (مثل alifthi/persian-TTS) استفاده می‌شود.
    """
    piper = _piper()
    model_path = ensure_model(voice_name) if not Path(voice_name).exists() else Path(voice_name)
    voice = piper.PiperVoice.load(str(model_path))
    options = dict(
        length_scale=length_scale,
        noise_scale=noise_scale,
        noise_w_scale=noise_w_scale,
        normalize_audio=True,
        sentence_silence=sentence_silence,
    )
    if speaker_id is not None:
        options["speaker_id"] = int(speaker_id)
    try:
        config = piper.SynthesisConfig(**options)
    except TypeError:  # نسخه‌های قدیمی‌تر speaker_id ندارند
        options.pop("speaker_id", None)
        config = piper.SynthesisConfig(**options)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as handle:
        voice.synthesize_wav(text, handle, syn_config=config)
    return wav_path


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate() or 22050
    return frames / float(rate)


def _ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg  # noqa: PLC0415

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover
        return shutil.which("ffmpeg")


def to_mp3(wav_path: Path, mp3_path: Path) -> Path:
    exe = _ffmpeg()
    if not exe:
        print("[warn] ffmpeg نبود؛ WAV می‌ماند.", file=sys.stderr)
        return wav_path
    subprocess.run(
        [exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-b:a", "128k", str(mp3_path)],
        check=True,
    )
    return mp3_path


def audition(out_dir: Path, text: str, voices: list[str] | None = None) -> list[dict]:
    """برای هر صدای فارسی یک نمونهٔ کوتاه می‌سازد تا با گوش انتخاب شود."""
    out_dir.mkdir(parents=True, exist_ok=True)
    names = voices or available_voices() or PREFERRED_VOICES
    results: list[dict] = []
    for name in names:
        try:
            wav = out_dir / f"{name}.wav"
            synth_to_wav(text, wav, name)
            mp3 = to_mp3(wav, out_dir / f"{name}.mp3")
            results.append(
                {"voice": name, "seconds": round(wav_seconds(wav), 2), "file": mp3.name}
            )
            print(f"[tts] {name} → {wav_seconds(wav):.1f}s", file=sys.stderr)
        except Exception as exc:  # pragma: no cover - شبکه/مدل
            print(f"[warn] صدای {name} ساخته نشد: {exc}", file=sys.stderr)
            results.append({"voice": name, "error": str(exc)})
    (out_dir / "audition.json").write_text(
        json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return results


def synth_lines(lines: list[dict], out_dir: Path, voice: str, **kwargs) -> dict:
    """فهرست {"id","text"} را به WAV تبدیل و مدت‌زمان‌ها را برمی‌گرداند."""
    out_dir.mkdir(parents=True, exist_ok=True)
    durations: dict[str, float] = {}
    for line in lines:
        wav = out_dir / f"{line['id']}.wav"
        synth_to_wav(line["text"], wav, voice, **kwargs)
        durations[line["id"]] = round(wav_seconds(wav), 3)
    (out_dir / "durations.json").write_text(
        json.dumps({"voice": voice, "durations": durations}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return durations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="گویندگی فارسی محلی با Piper")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("voices", help="فهرست صداهای فارسی موجود")

    aud = sub.add_parser("audition", help="نمونهٔ صداهای فارسی")
    aud.add_argument("--out", default="out/tts-audition")
    aud.add_argument("--text")
    aud.add_argument("--text-file")
    aud.add_argument("--voices", nargs="*")

    syn = sub.add_parser("synth", help="ساخت WAV هر خط از یک فایل JSON")
    syn.add_argument("--lines", required=True)
    syn.add_argument("--out", required=True)
    syn.add_argument("--voice")
    syn.add_argument("--length-scale", type=float, default=1.0)

    args = parser.parse_args(argv)

    if args.command == "voices":
        voices = available_voices()
        print(json.dumps(voices, ensure_ascii=False, indent=2))
        return 0

    if args.command == "audition":
        text = args.text
        if not text and args.text_file:
            text = Path(args.text_file).read_text(encoding="utf-8").strip()
        if not text:
            text = (
                "سلام. این نمونهٔ صدای محلی است. من روی همین رایانه اجرا می‌شوم و "
                "برای آموزش ریاضی می‌خوانم؛ مشتق، خط مماس و شیب منحنی."
            )
        audition(Path(args.out), text, args.voices)
        return 0

    if args.command == "synth":
        payload = json.loads(Path(args.lines).read_text(encoding="utf-8"))
        voice = resolve_voice(args.voice)
        durations = synth_lines(
            payload["lines"], Path(args.out), voice, length_scale=args.length_scale
        )
        print(json.dumps({"voice": voice, "durations": durations}, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
