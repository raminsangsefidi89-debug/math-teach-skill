"""گویندگی فارسی با Audio8-Persian-TTS (کپی‌شده از RenderingReal).

این ماژول آداپتر ریپوی ``math-teach-skill`` روی کپیِ وندورشده‌ی
``vendor/Audio8-Persian-TTS`` است. منطق آن از ``render/audio8.py`` در
https://github.com/raminsangsefidi89-debug/RenderingReal آمده و فقط با
قرارداد ``video/tts/speak.py`` (یک خط متن → یک WAV) هم‌خوان شده است:

- مدل پیش‌فرض ``ArminRahimi/Audio8-TTS-Persian`` (همان ``config/settings.json``
  در RenderingReal) با زبان ``fa``، دمای ``0.8`` و بذر ``1234``.
- متن بلند در مرز پاراگراف (هرگز وسط کلمه) به تکه‌های حداکثر ۱۲۰۰ نویسه‌ای
  شکسته می‌شود؛ هر تکه جدا خوانده و WAVها به هم چسبانده می‌شوند.
- برچسب‌های احساسی مثل ``[خندیدن]`` دست‌نخورده به مدل می‌رسند.
- همه‌چیز روی همان ماشین اجرا می‌شود؛ فقط وزن‌های مدل از Hugging Face
  دانلود می‌شوند (کش در ``.cache/hf-audio8/``) و هیچ API ابری برای ساخت
  صدا در کار نیست.

نمونه:

    TTS_ENGINE=audio8 python video/lessons/derivative-tangent/build.py --stage final --out out
    python -m video.tts.audio8_engine --text "سلام دنیا" --output out/hello.wav

نصب وابستگی‌ها (یک بار):

    bash scripts/fetch_audio8.sh        # اگر vendor/ نبود، از ard9 می‌گیرد
    python scripts/install_audio8.py    # pip install -r vendor/Audio8-Persian-TTS/requirements.txt
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VENDOR_DIR = REPO_ROOT / "vendor" / "Audio8-Persian-TTS"
CLI = VENDOR_DIR / "scripts" / "synthesize.py"
BATCH_CLI = REPO_ROOT / "video" / "tts" / "audio8_batch.py"
# پل سازگاری تورچ: تورچ‌های ۲٫۱۶ به بعد نام‌های عمومی torch.jit را برداشته‌اند و
# کد کدِک Audio8 در زمان import می‌شکند؛ اجرای اسکریپت‌ها از این شیم می‌گذرد.
SHIM = REPO_ROOT / "scripts" / "audio8_torch_shim.py"
CONFIG_PATH = Path(__file__).resolve().parent / "audio8.json"
CACHE_DIR = Path(os.environ.get("HF_AUDIO8_DIR", REPO_ROOT / ".cache" / "hf-audio8"))

DEFAULT_MODEL = "ArminRahimi/Audio8-TTS-Persian"
DEFAULT_CHUNK_CHARS = 1200


def load_config() -> dict:
    """تنظیمات Audio8 را از ``video/tts/audio8.json`` می‌خواند."""
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:  # pragma: no cover - پیکربندی خراب
        return {}


def is_available() -> bool:
    """آیا کپی وندورشده‌ی Audio8 در ریپو هست؟"""
    return CLI.exists()


def paragraph_chunks(text: str, limit: int = DEFAULT_CHUNK_CHARS) -> list[str]:
    """شکستن متن در مرز پاراگراف؛ هرگز وسط کلمه بریده نمی‌شود."""
    paras = [p.strip() for p in str(text or "").split("\n") if p.strip()]
    chunks: list[str] = []
    cur = ""
    for para in paras:
        if not cur:
            cur = para
        elif len(cur) + 1 + len(para) <= limit:
            cur += "\n" + para
        else:
            chunks.append(cur)
            cur = para
        while len(cur) > limit:  # یک پاراگراف خیلی بزرگ: در فاصله‌ها بشکن
            cut = cur.rfind(" ", 0, limit)
            if cut <= 0:
                cut = limit
            chunks.append(cur[:cut].strip())
            cur = cur[cut:].strip()
    if cur:
        chunks.append(cur)
    return chunks or [str(text or "").strip()]


def concat_wavs(paths: list[Path], out: Path) -> Path:
    """چسباندن WAVهای هم‌فرمت (بالادست همه را با یک نرخ نمونه می‌نویسد)."""
    params = None
    frames: list[bytes] = []
    for p in paths:
        with wave.open(str(p), "rb") as handle:
            if params is None:
                params = handle.getparams()
            frames.append(handle.readframes(handle.getnframes()))
    with wave.open(str(out), "wb") as handle:
        handle.setparams(params)  # type: ignore[arg-type]
        for frame in frames:
            handle.writeframes(frame)
    return out


def _synth_chunk(text: str, out: Path, cfg: dict) -> Path:
    """یک تکه متن را با CLI بالادست به WAV تبدیل می‌کند."""
    launcher = [sys.executable, str(SHIM), str(CLI)] if SHIM.exists() else [sys.executable, str(CLI)]
    cmd = [
        *launcher,
        "--model",
        str(cfg.get("model") or DEFAULT_MODEL),
        "--text",
        text,
        "--output",
        str(out),
        "--lang",
        str(cfg.get("language") or "fa"),
    ]
    if cfg.get("reference_audio"):
        cmd += ["--reference-audio", str(cfg["reference_audio"])]
    if cfg.get("reference_text"):
        cmd += ["--reference-text", str(cfg["reference_text"])]
    for key in ("temperature", "seed"):
        if cfg.get(key) is not None:
            cmd += [f"--{key}", str(cfg[key])]
    env = dict(os.environ)
    # وزن‌های مدل در کش ریپو می‌مانند تا رندرهای بعدی آفلاین باشند.
    env.setdefault("HF_HUB_CACHE", str(CACHE_DIR))
    env.setdefault("HF_HOME", str(CACHE_DIR))
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[-2000:]
        raise RuntimeError(f"Audio8 ناموفق بود: {detail}")
    return out


def synth_line(text: str, wav_path: Path, voice: str | None = None) -> Path:
    """یک خط متن را با Audio8 به WAV تبدیل می‌کند.

    ``voice`` برای Audio8 نام صدا نیست: اگر مسیر یک فایل صوتی مرجع باشد،
    به‌عنوان ``reference_audio`` (شبیه‌سازی صدا) استفاده می‌شود؛ در غیر
    این صورت صدای پیش‌فرض مدل خوانده می‌شود. متن مرجع از پیکربندی
    (``reference_text``) می‌آید و باید دقیقاً متن همان کلیپ باشد.
    """
    if not is_available():
        raise SystemExit(
            "کپی Audio8 در vendor/Audio8-Persian-TTS نیست؛ "
            "bash scripts/fetch_audio8.sh را اجرا کن."
        )
    cfg = load_config()
    if voice and Path(voice).exists():
        cfg = dict(cfg)
        cfg["reference_audio"] = voice
    limit = int(cfg.get("chunk_chars") or DEFAULT_CHUNK_CHARS)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    chunks = paragraph_chunks(text, limit=limit)
    if len(chunks) == 1:
        return _synth_chunk(chunks[0], wav_path, cfg)
    pieces: list[Path] = []
    for index, chunk in enumerate(chunks):
        piece = wav_path.with_name(f"{wav_path.stem}-audio8-{index + 1}.wav")
        pieces.append(_synth_chunk(chunk, piece, cfg))
    try:
        return concat_wavs(pieces, wav_path)
    finally:
        for piece in pieces:
            piece.unlink(missing_ok=True)


def prefetch(lines: list[tuple[str, str, Path]], voice: str | None = None) -> dict[str, float]:
    """همهٔ خط‌های گویندگی را در یک فرایند می‌خواند (یک بار بارگذاری مدل).

    ``lines`` فهرستی از (کلید، متن، مسیر WAV) است. خروجی، نگاشت کلید به طول
    ثانیهٔ صدای ساخته‌شده است؛ خط‌هایی که شکست بخورند در نگاشت نمی‌آیند تا
    مسیر خط‌به‌خط قبلی (با تلاش دوباره) آن‌ها را بخواند.
    """
    if not lines:
        return {}
    cfg = load_config()
    model = str(cfg.get("model") or DEFAULT_MODEL)
    payload = {
        "model": model,
        "lang": str(cfg.get("language") or "fa"),
        "temperature": cfg.get("temperature"),
        "seed": cfg.get("seed"),
        "lines": [{"key": key, "text": text, "out": str(path)} for key, text, path in lines],
    }
    reference = voice if voice and Path(voice).exists() else cfg.get("reference_audio")
    if reference:
        payload["reference_audio"] = str(reference)
        if cfg.get("reference_text"):
            payload["reference_text"] = str(cfg["reference_text"])
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        payload_path = Path(tmp) / "audio8-batch.json"
        payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ)
        env.setdefault("HF_HUB_CACHE", str(CACHE_DIR))
        env.setdefault("HF_HOME", str(CACHE_DIR))
        result = subprocess.run(
            (
                [sys.executable, str(SHIM), str(BATCH_CLI), "--payload", str(payload_path)]
                if SHIM.exists()
                else [sys.executable, str(BATCH_CLI), "--payload", str(payload_path)]
            ),
            capture_output=True, text=True, env=env,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[-1200:]
        raise RuntimeError(f"Audio8 دسته‌ای ناموفق بود: {detail}")
    try:
        rows = json.loads(result.stdout.strip().splitlines()[-1])
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"خروجی دسته‌ای Audio8 خوانده نشد: {exc}") from exc
    durations: dict[str, float] = {}
    for row in rows:
        if row.get("ok"):
            durations[str(row.get("key"))] = float(row.get("seconds") or 0.0)
        else:
            print(f"[audio8] خط {row.get('key')} در حالت دسته‌ای خوانده نشد: {row.get('error')}", file=sys.stderr)
    return durations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="گویندگی فارسی با Audio8-Persian-TTS")
    parser.add_argument("--text", required=True, help="متن فارسی برای خواندن")
    parser.add_argument("--output", required=True, type=Path, help="مسیر خروجی WAV")
    parser.add_argument("--voice", default=None, help="مسیر کلیپ مرجع برای شبیه‌سازی صدا (اختیاری)")
    args = parser.parse_args(argv)
    synth_line(args.text, args.output, voice=args.voice)
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
