"""آزمون سلامت گویندگی Audio8 روی رانر.

هدف: بفهمیم چرا ویدیوها بی‌صدا منتشر می‌شوند. سه چیز را گزارش می‌کند:

1. نسخه‌ی torch و وضعیت ``torch.jit.script`` (عامل خطای شناخته‌شده).
2. نتیجه‌ی ``patch_torch`` از ``scripts/audio8_torch_shim.py``.
3. یک جمله‌ی کوتاه فارسی را با CLI بالادست می‌خواند (از طریق شیم) و
   طول و بلندی صدا (RMS) را می‌نویسد تا سکوت از خطا جدا شود.

اجرا:

    python scripts/tts_probe.py --out out/probe
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIM = REPO_ROOT / "scripts" / "audio8_torch_shim.py"
CLI = REPO_ROOT / "vendor" / "Audio8-Persian-TTS" / "scripts" / "synthesize.py"
CACHE = Path(os.environ.get("HF_AUDIO8_DIR", REPO_ROOT / ".cache" / "hf-audio8"))

SENTENCE = (
    "کِتابِ شیمیِ یازْدَهُم، فَصْلِ دُوَّم: دَر پِیِ غَذایِ سالِم. "
    "اِمْروز با هَم، اَنْرژیِ خوراک را می‌سِنْجیم."
)


def wav_stats(path: Path) -> dict:
    with wave.open(str(path), "rb") as fh:
        frames = fh.getnframes()
        rate = fh.getframerate()
        raw = fh.readframes(frames)
    width = 2
    samples = memoryview(raw).cast("h") if raw else []
    peak = max((abs(s) for s in samples), default=0)
    rms = (sum(s * s for s in samples) / max(1, len(samples))) ** 0.5 if samples else 0.0
    return {"seconds": round(frames / float(rate), 2), "rate": rate, "peak": peak, "rms": round(rms, 1)}


def announce(message: str) -> None:
    """خطای قابل‌دیدن در صفحهٔ ران (annotation) — لاگ‌ها همیشه دانلود نمی‌شوند."""
    flat = " ".join(str(message).split())[:900]
    print(flat)
    print("::error title=TTS probe::" + flat.replace("%", "%25").replace("\r", "").replace("\n", " "))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="out/probe")
    parser.add_argument("--text", default=SENTENCE)
    parser.add_argument("--plain", action="store_true", help="بدون شیم: CLI را مثل CI فعلی صدا بزن")
    args = parser.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "probe.txt"
    report_path.write_text("started\n", encoding="utf-8")
    try:
        return _run(args, out_dir, report_path)
    except Exception as exc:  # pragma: no cover - تشخیصی
        report_path.write_text("exception: " + repr(exc), encoding="utf-8")
        announce("exception: " + repr(exc))
        return 9


def _run(args, out_dir: Path, report_path: Path) -> int:

    print("== وضعیت تورچ ==")
    report = subprocess.run([sys.executable, str(SHIM), "--report"], capture_output=True, text=True)
    print(report.stdout.strip() or report.stderr.strip())

    print("== CLI موجود؟ ==", CLI.exists())
    if not CLI.exists():
        announce("CLI Audio8 پیدا نشد: " + str(CLI))
        report_path.write_text("cli missing", encoding="utf-8")
        return 1

    wav = out_dir / "probe.wav"
    launcher = [sys.executable, str(CLI)] if args.plain else [sys.executable, str(SHIM), str(CLI)]
    cmd = [
        *launcher,
        "--model",
        "ArminRahimi/Audio8-TTS-Persian",
        "--text",
        args.text,
        "--output",
        str(wav),
        "--lang",
        "fa",
        "--temperature",
        "0.8",
        "--seed",
        "1234",
    ]
    env = dict(os.environ)
    env.setdefault("HF_HUB_CACHE", str(CACHE))
    env.setdefault("HF_HOME", str(CACHE))
    print("== اجرای گویندگی ==")
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    print(result.stdout[-4000:])
    if result.returncode != 0:
        print("STDERR:", result.stderr[-6000:])
        report_path.write_text(
            f"returncode={result.returncode}\n\nstdout:\n{result.stdout}\n\nstderr:\n{result.stderr}",
            encoding="utf-8",
        )
        announce("گویندگی شکست خورد (rc=" + str(result.returncode) + "): " + result.stderr[-600:])
        return 2
    if not wav.exists():
        announce("wav ساخته نشد")
        report_path.write_text("no wav", encoding="utf-8")
        return 3
    stats = wav_stats(wav)
    print("== آمار صدا ==", stats)
    report_path.write_text(
        f"returncode={result.returncode}\nstats={stats}\n\nstdout:\n{result.stdout}\n\nstderr:\n{result.stderr}",
        encoding="utf-8",
    )
    ok = stats["rms"] > 50 and stats["seconds"] > 0.5
    if not ok:
        announce("صدای تولیدشده سکوت است: " + str(stats))
    return 0 if ok else 4


if __name__ == "__main__":
    raise SystemExit(main())
