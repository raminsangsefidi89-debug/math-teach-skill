"""موتورهای گویندگی فارسی مبتنی بر PyTorch برای مقایسهٔ صدا.

دو موتور ثبت‌شده:

- ``mms``: ``facebook/mms-tts-fas`` (VITS از Meta، ۱۶ کیلوهرتز، گویندهٔ ثابت).
- ``chatterbox``: ``amirzandi/Chatterbox-Persian-TTS`` — فاین‌تیون فارسی چترباکس
  (MIT) با دو نمونهٔ صدای واقعی فارسی داخل مخزن مدل (``demo/voice1.wav`` و
  ``demo/voice2.wav``) که به‌عنوان «صدای مرجع» استفاده می‌شوند.

همه چیز روی همان ماشین خودمان اجرا می‌شود؛ هیچ درخواستی به سرویس گویندگی نمی‌رود
(فقط دانلود وزن‌ها از Hugging Face).

نمونه‌ها::

    python -m video.tts.torch_tts mms --out out/tts2
    python -m video.tts.torch_tts chatterbox --out out/tts2
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = Path(os.environ.get("HF_VOICES_DIR", REPO_ROOT / ".cache" / "hf-voices"))

MMS_MODEL = "facebook/mms-tts-fas"
CHATTERBOX_REPO = "amirzandi/Chatterbox-Persian-TTS"
CHATTERBOX_T3 = "t3_persian_v1.safetensors"
CHATTERBOX_PROMPTS = ["demo/voice1.wav", "demo/voice2.wav"]


def _hf_download(repo: str, filename: str) -> Path:
    from huggingface_hub import hf_hub_download  # noqa: PLC0415

    target = Path(hf_hub_download(repo_id=repo, filename=filename, cache_dir=str(CACHE_DIR)))
    return target


def _write_wav(path: Path, samples, rate: int) -> Path:
    import numpy as np  # noqa: PLC0415
    import soundfile as sf  # noqa: PLC0415

    path.parent.mkdir(parents=True, exist_ok=True)
    data = samples.detach().cpu().numpy() if hasattr(samples, "detach") else np.asarray(samples)
    data = np.squeeze(data)
    peak = float(np.max(np.abs(data))) or 1.0
    if peak > 1.0:
        data = data / peak
    sf.write(str(path), data.astype("float32"), rate)
    return path


def _post(wav: Path) -> dict:
    from video.tts.hf_voices import normalize_wav, to_mp3, wav_seconds  # noqa: PLC0415

    normalize_wav(wav)
    mp3 = to_mp3(wav, wav.with_suffix(".mp3"))
    return {"seconds": round(wav_seconds(wav), 2), "file": mp3.name}


_MMS_CACHE = None
_CHATTERBOX_CACHE = None


def mms_line(text: str, wav_path: Path) -> Path:
    """یک خط متن با ``facebook/mms-tts-fas`` (مدل یک بار بارگذاری می‌شود)."""
    global _MMS_CACHE
    import torch  # noqa: PLC0415
    from transformers import AutoTokenizer, VitsModel  # noqa: PLC0415

    if _MMS_CACHE is None:
        tokenizer = AutoTokenizer.from_pretrained(MMS_MODEL)
        model = VitsModel.from_pretrained(MMS_MODEL)
        model.eval()
        _MMS_CACHE = (tokenizer, model)
    tokenizer, model = _MMS_CACHE
    with torch.no_grad():
        inputs = tokenizer(text, return_tensors="pt")
        waveform = model(**inputs).waveform
    rate = int(getattr(model.config, "sampling_rate", 16000))
    return _write_wav(wav_path, waveform, rate)


def load_chatterbox():
    """مدل چترباکس فارسی را یک بار می‌سازد و برمی‌گرداند."""
    global _CHATTERBOX_CACHE
    if _CHATTERBOX_CACHE is not None:
        return _CHATTERBOX_CACHE
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # noqa: PLC0415
    from safetensors.torch import load_file  # noqa: PLC0415

    weights = _hf_download(CHATTERBOX_REPO, CHATTERBOX_T3)
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    state = load_file(str(weights))
    cleaned = {k[3:] if k.startswith("t3.") else k: v for k, v in state.items()}
    missing, unexpected = model.t3.load_state_dict(cleaned, strict=False)
    print(f"[chatterbox] missing={len(missing)} unexpected={len(unexpected)}", file=sys.stderr)
    model.t3.to("cpu").eval()
    _CHATTERBOX_CACHE = model
    return model


def chatterbox_generate(model, text: str, wav_path: Path, voice: str = "voice1") -> Path:
    """یک خط متن با چترباکس و صدای مرجع انتخاب‌شده."""
    import torch  # noqa: PLC0415
    from chatterbox.mtl_tts import punc_norm  # noqa: PLC0415

    prompt = _hf_download(CHATTERBOX_REPO, f"demo/{voice}.wav")
    with torch.no_grad():
        wav_tensor = model.generate(
            punc_norm(text),
            language_id=None,
            audio_prompt_path=str(prompt),
            temperature=0.6,
            repetition_penalty=1.5,
        )
    return _write_wav(wav_path, wav_tensor, int(model.sr))


def run_mms(text: str, out_dir: Path) -> list[dict]:
    wav = mms_line(text, out_dir / "mms_fas.wav")
    return [{"voice": "mms_fas", "label": f"{MMS_MODEL} (VITS)", **_post(wav)}]


def run_chatterbox(text: str, out_dir: Path) -> list[dict]:
    model = load_chatterbox()
    results: list[dict] = []
    for prompt_name in CHATTERBOX_PROMPTS:
        label = prompt_name.split("/")[-1].replace(".wav", "")
        try:
            wav = chatterbox_generate(model, text, out_dir / f"chatterbox_{label}.wav", label)
            results.append({"voice": f"chatterbox_{label}", "label": f"{CHATTERBOX_REPO} · {label}", **_post(wav)})
        except Exception as exc:  # pragma: no cover - مدل سنگین
            print(f"[warn] chatterbox {label} شکست خورد: {exc}", file=sys.stderr)
            results.append({"voice": f"chatterbox_{label}", "error": str(exc)})
    return results

ENGINES = {"mms": run_mms, "chatterbox": run_chatterbox}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="مقایسهٔ موتورهای گویندگی فارسی (PyTorch)")
    parser.add_argument("engine", choices=sorted(ENGINES))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--text-file", type=Path, default=REPO_ROOT / "video" / "tts" / "audition-text.txt")
    args = parser.parse_args(argv)

    text = args.text_file.read_text(encoding="utf-8").strip()
    args.out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    try:
        results = ENGINES[args.engine](text, args.out)
    except Exception as exc:  # pragma: no cover - نصب/مدل
        print(f"[error] موتور {args.engine} اجرا نشد: {exc}", file=sys.stderr)
        results = [{"voice": args.engine, "error": str(exc)}]
    (args.out / f"audition-{args.engine}.json").write_text(
        json.dumps({"engine": args.engine, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
