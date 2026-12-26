"""صداهای فارسی Hugging Face که با موتور Piper (VITS/ONNX) اجرا می‌شوند.

این ماژول برای «مقایسهٔ صدا» ساخته شده: چند مدل فارسیِ باز که همه روی همان
ماشین خودمان و بدون هیچ سرویس ابری اجرا می‌شوند. فایل‌های مدل یک بار دانلود و
در ``.cache/hf-voices/`` کش می‌شوند (در CI هم کش می‌شود).

مدل‌های ثبت‌شده:

- ``alifthi/persian-TTS`` — VITS سازگار با Piper، ۷ گوینده، ۲۲٫۰۵ کیلوهرتز،
  آموزش‌دیده روی Mana-TTS/FLEURS/GPTInformal (مجوز CC-BY-4.0).
- ``rhasspy/piper-voices`` (صداهای قدیمی fa_IR) به‌عنوان مرجع مقایسه.

نمونه‌ها::

    python -m video.tts.hf_voices list
    python -m video.tts.hf_voices audition --out out/tts2 --text-file video/tts/audition-text.txt
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = Path(os.environ.get("HF_VOICES_DIR", REPO_ROOT / ".cache" / "hf-voices"))

ALIFTHI_BASE = "https://huggingface.co/alifthi/persian-TTS/resolve/main"

# نام صدا → (آدرس onnx، آدرس json، speaker_id، برچسب خوانا)
VOICES: dict[str, dict] = {}
for _sid in range(7):
    VOICES[f"alifthi_s{_sid}"] = {
        "onnx_url": f"{ALIFTHI_BASE}/onnx/model.onnx",
        "json_url": f"{ALIFTHI_BASE}/onnx/model.onnx.json",
        "speaker_id": _sid,
        "label": f"alifthi/persian-TTS · گویندهٔ {_sid}",
    }


def _download(url: str, target: Path) -> Path:
    if target.exists() and target.stat().st_size > 1024:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")
    print(f"[hf] دانلود {url} → {target.name}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=120) as response, open(tmp, "wb") as out:
        while True:
            block = response.read(1 << 20)
            if not block:
                break
            out.write(block)
    tmp.replace(target)
    return target


def ensure_voice(name: str) -> tuple[Path, int | None]:
    """فایل onnx و شناسهٔ گوینده را برمی‌گرداند."""
    if name not in VOICES:
        raise SystemExit(f"صدای ناشناخته: {name} (گزینه‌ها: {', '.join(VOICES)})")
    meta = VOICES[name]
    folder = CACHE_DIR / name
    model = _download(meta["onnx_url"], folder / "model.onnx")
    _download(meta["json_url"], folder / "model.onnx.json")
    return model, meta.get("speaker_id")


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


def normalize_wav(wav_path: Path, target_rate: int = 44100) -> Path:
    """همهٔ نمونه‌ها را مونو و با نرخ نمونهٔ یکسان می‌کند تا مقایسه منصفانه باشد."""
    exe = _ffmpeg()
    if not exe:
        return wav_path
    tmp = wav_path.with_name(wav_path.stem + ".norm.wav")
    subprocess.run(
        [exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path),
         "-ac", "1", "-ar", str(target_rate), "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    tmp.replace(wav_path)
    return wav_path


def to_mp3(wav_path: Path, mp3_path: Path) -> Path:
    exe = _ffmpeg()
    if not exe:
        return wav_path
    subprocess.run(
        [exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-b:a", "128k", str(mp3_path)],
        check=True,
    )
    return mp3_path


def synth(text: str, out_wav: Path, name: str, length_scale: float = 1.0) -> Path:
    """یک خط متن را با صدای انتخاب‌شده می‌سازد."""
    from video.tts import piper_engine  # noqa: PLC0415

    model, speaker_id = ensure_voice(name)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    piper_engine.synth_to_wav(
        text,
        out_wav,
        str(model),
        length_scale=length_scale,
        sentence_silence=0.12,
        speaker_id=speaker_id,
    )
    normalize_wav(out_wav)
    return out_wav


AUDITION_ORDER = ["alifthi_s0", "alifthi_s1", "alifthi_s2", "alifthi_s3",
                  "alifthi_s4", "alifthi_s5", "alifthi_s6"]


def audition(out_dir: Path, text: str, names: list[str] | None = None) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    for name in names or AUDITION_ORDER:
        try:
            wav = synth(text, out_dir / f"{name}.wav", name)
            mp3 = to_mp3(wav, out_dir / f"{name}.mp3")
            seconds = round(wav_seconds(wav), 2)
            results.append({"voice": name, "label": VOICES[name]["label"], "seconds": seconds, "file": mp3.name})
            print(f"[hf] {name} → {seconds:.1f}s", file=sys.stderr)
        except Exception as exc:  # pragma: no cover - شبکه/مدل
            print(f"[warn] {name} ساخته نشد: {exc}", file=sys.stderr)
            results.append({"voice": name, "error": str(exc)})
    (out_dir / "audition.json").write_text(
        json.dumps({"engine": "piper-hf", "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="صداهای فارسی Hugging Face با موتور Piper")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="فهرست صداها")

    p_aud = sub.add_parser("audition", help="ساخت نمونهٔ کوتاه برای مقایسه")
    p_aud.add_argument("--out", required=True, type=Path)
    p_aud.add_argument("--text-file", type=Path, default=REPO_ROOT / "video" / "tts" / "audition-text.txt")
    p_aud.add_argument("--voices", nargs="*", default=None)

    args = parser.parse_args(argv)
    if args.command == "list":
        for key, meta in VOICES.items():
            print(f"{key:16s} {meta['label']}")
        return 0

    text = args.text_file.read_text(encoding="utf-8").strip()
    audition(args.out, text, args.voices)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
