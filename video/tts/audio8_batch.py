#!/usr/bin/env python3
"""خواندن دسته‌ای چند خط با Audio8، با یک بار بارگذاری مدل.

اجرای خط‌به‌خط باعث می‌شد برای هر جملهٔ گویندگی، مدل چند گیگابایتی از نو
بارگذاری شود و رندر یک ویدیو بی‌دلیل طول بکشد. این اسکریپت همهٔ متن‌ها را در
یک فرایند می‌خواند و فقط یک بار مدل را بالا می‌آورد.

ورودی: یک فایل JSON با کلیدهای model/lang/temperature/seed و فهرست lines
(هر خط با key، text و out). خروجی: JSON فهرست نتیجه‌ها روی stdout.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENDOR_SRC = ROOT / "vendor" / "Audio8-Persian-TTS" / "src"
sys.path.insert(0, str(VENDOR_SRC))

import fa_tools as fa  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", required=True, help="مسیر فایل JSON ورودی")
    args = parser.parse_args()

    payload = json.loads(Path(args.payload).read_text(encoding="utf-8"))
    model_dir = Path(str(payload.get("model") or "ArminRahimi/Audio8-TTS-Persian"))
    if not model_dir.is_dir():
        from huggingface_hub import snapshot_download

        model_dir = Path(snapshot_download(str(model_dir), token=fa.hf_token()))

    import soundfile as sf

    model, processor = fa.load_for_inference(model_dir, None)
    lang = str(payload.get("lang") or "fa")
    temperature = float(payload.get("temperature") or 0.8)
    seed = int(payload.get("seed") or 1234)
    max_frames = int(payload.get("max_frames") or 1200)

    results = []
    for item in payload.get("lines") or []:
        out = Path(item["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            audio, rate, finished = fa.synthesize(
                model,
                processor,
                str(item["text"]),
                max_frames=max_frames,
                temperature=temperature,
                seed=seed,
                lang=lang,
            )
            sf.write(str(out), audio, rate)
            results.append(
                {"key": item.get("key"), "ok": True,
                 "seconds": round(len(audio) / rate, 3), "finished": bool(finished)}
            )
        except Exception as exc:  # noqa: BLE001
            results.append({"key": item.get("key"), "ok": False, "error": str(exc)[-400:]})
    print(json.dumps(results, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
