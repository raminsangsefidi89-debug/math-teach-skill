#!/usr/bin/env python3
"""ساخت ویدیوی درس «مشتق و خط مماس» (بر پایه‌ی خط تولید ویدیوی معرفی).

مرحله‌ها:
  1) ساخت فونت TTF از woff2 موجود در ریپو (برای Pango/Manim)
  2) گویندگی فارسی با مدل محلی Piper — بدون هیچ API ابری
     (صدا با متغیر PIPER_VOICE یا خروجی `python -m video.tts.piper_engine voices` انتخاب می‌شود)
  3) موسیقی آزاد: پد محیطی ساخته‌شده با numpy
  4) رندر صحنه با Manim Community
  5) ترکیب صدا، ساخت MP4/WebM/کاور/نسخه‌ی عمودی و زیرنویس VTT

اجرا:
  python video/lessons/derivative-tangent/build.py --stage storyboard --out out
  python video/lessons/derivative-tangent/build.py --stage final --out out
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FONT_SRC = ROOT / "vendor" / "vazirmatn" / "fonts"
FONT_OUT = HERE / "fonts"

FPS = 30
TOTAL = 58.0
VOICE = os.environ.get("PIPER_VOICE", "fa_IR-gyro-medium")

# متن گویندگی و زمان شروع هر خط (ثانیه) — با بازه‌های صحنه در scenes.py هم‌خوان است
NARRATION = [
    (
        "s1",
        "برای این‌که بفهمیم شیب منحنی در یک نقطه یعنی چه، سهمیِ ایکس به توان دو را رسم می‌کنیم "
        "و نقطهٔ یک و یک را روی آن علامت می‌زنیم، همان نقطه‌ای که می‌خواهیم شیبش را حساب کنیم.",
        0.55,
    ),
    (
        "s2",
        "حالا یک نقطهٔ دوم روی منحنی می‌گذاریم و خطی می‌کشیم که از هر دو نقطه بگذرد، "
        "به این خط، خط قاطع می‌گوییم و شیبش را با تقسیم تغییر ارتفاع بر تغییر افقی حساب می‌کنیم.",
        9.55,
    ),
    (
        "s3",
        "حالا نقطهٔ دوم را آرام آرام به نقطهٔ اول نزدیک می‌کنیم، هر چه نزدیک‌تر می‌شود خط قاطع "
        "بیشتر به منحنی می‌چسبد، تا جایی که در حدِ صفر شدن فاصله، همان خط مماس می‌شود.",
        19.05,
    ),
    (
        "s4",
        "شیب خط قاطع می‌شود ایکس به علاوهٔ اچ، منهای ایکس، تقسیم بر اچ، که ساده می‌شود به دو ایکس "
        "به علاوهٔ اچ، و وقتی اچ به سمت صفر می‌رود، فقط دو ایکس می‌ماند، یعنی شیب مماس.",
        28.05,
    ),
    (
        "s5",
        "در نقطهٔ یک و یک، شیب مماس دو می‌شود، پس معادلهٔ خط مماس می‌شود ایگرگ برابر دو ایکس "
        "منهای یک، خطی که در همان نقطه فقط منحنی را لمس می‌کند.",
        38.05,
    ),
    (
        "s6",
        "و این‌جاست که به جانِ مطلب می‌رسیم، مشتق همین شیب خط مماس است، "
        "ابزاری که نرخ تغییر را در هر لحظه به ما می‌گوید.",
        48.55,
    ),
]

# بازه‌ی هر صحنه برای زیرنویس
SCENE_SPANS = [
    ("شیب در یک نقطه", 0.0, 9.0),
    ("خط قاطع", 9.0, 18.0),
    ("قاطع نزدیک می‌شود", 18.0, 28.0),
    ("فرمول مشتق", 28.0, 38.0),
    ("خط مماس در A", 38.0, 48.0),
    ("مشتق = شیب مماس", 48.0, 58.0),
]

STORYBOARD_TIMES = [4.5, 13.5, 23.0, 33.0, 43.0, 54.0]


def log(message: str) -> None:
    print(f"[intro] {message}", flush=True)


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(part) for part in cmd))
    return subprocess.run([str(part) for part in cmd], check=True, **kwargs)


def run_captured(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    """اجرا با گرفتن خروجی؛ در خطا، متن خطا در لاگ چاپ می‌شود."""
    log("$ " + " ".join(str(part) for part in cmd))
    result = subprocess.run([str(part) for part in cmd], capture_output=True, text=True, **kwargs)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if result.returncode != 0:
        print("[error] خروجی خطای دستور:")
        print((result.stderr or "")[-4000:])
        raise SystemExit(result.returncode)
    return result


def ffmpeg_bin() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover
        raise SystemExit(f"ffmpeg پیدا نشد: {exc}")


def ffprobe_bin() -> str | None:
    found = shutil.which("ffprobe")
    return found


def probe_duration(path: Path) -> float:
    probe = ffprobe_bin()
    if probe:
        result = subprocess.run(
            [
                probe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            return float(json.loads(result.stdout)["format"]["duration"])
        except Exception:
            pass
    # جایگزین: از طریق ffmpeg و پارس stderr
    result = subprocess.run(
        [ffmpeg_bin(), "-i", str(path)], capture_output=True, text=True, check=False
    )
    for line in result.stderr.splitlines():
        if "Duration:" in line:
            stamp = line.split("Duration:")[1].split(",")[0].strip()
            hours, minutes, seconds = stamp.split(":")
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return 0.0


# ---------------------------------------------------------------------------
# ۱) فونت
# ---------------------------------------------------------------------------


def prepare_fonts() -> Path:
    FONT_OUT.mkdir(parents=True, exist_ok=True)
    try:
        from fontTools.ttLib import TTFont
    except Exception as exc:
        log(f"fontTools در دسترس نیست ({exc})؛ از فونت نصب‌شده‌ی سیستم استفاده می‌شود")
        return FONT_OUT

    made = 0
    for woff in sorted(FONT_SRC.glob("*.woff2")):
        target = FONT_OUT / (woff.stem + ".ttf")
        if target.exists() and target.stat().st_size > 1000:
            continue
        try:
            font = TTFont(str(woff))
            font.flavor = None
            font.save(str(target))
            made += 1
        except Exception as exc:
            log(f"[warn] تبدیل فونت ناموفق {woff.name}: {exc}")
    log(f"{made} فونت TTF ساخته شد در {FONT_OUT}")

    # ثبت در fontconfig تا Pango هم ببیند
    fonts_dir = Path.home() / ".fonts"
    fonts_dir.mkdir(parents=True, exist_ok=True)
    for ttf in FONT_OUT.glob("*.ttf"):
        shutil.copy2(ttf, fonts_dir / ttf.name)
    if shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f", str(fonts_dir)], check=False)
    return FONT_OUT


# ---------------------------------------------------------------------------
# ۲) گویندگی
# ---------------------------------------------------------------------------


def _scene_windows() -> dict[str, tuple[float, float]]:
    """پنجرهٔ زمانی هر خط: از شروع گویندگی تا کمی پیش از پایان همان صحنه."""
    windows: dict[str, tuple[float, float]] = {}
    starts = [item[2] for item in NARRATION]
    for index, (key, _text, start) in enumerate(NARRATION):
        if index + 1 < len(NARRATION):
            end = NARRATION[index + 1][2] - 0.15
        else:
            end = TOTAL - 1.2
        windows[key] = (start, end)
    del starts
    return windows


def synthesize(out_dir: Path) -> list[dict]:
    """گویندگی محلی با موتور انتخاب‌شده؛ برای هر صحنه، طول صدا خودکار تنظیم می‌شود."""
    sys.path.insert(0, str(ROOT))
    from video.tts import speak  # noqa: PLC0415

    tts_dir = out_dir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)
    engine = os.environ.get("TTS_ENGINE", "piper")
    voice = VOICE or os.environ.get("PIPER_VOICE") or os.environ.get("TTS_VOICE") or ""
    windows = _scene_windows()
    log(f"گویندگی محلی با موتور {engine} و صدای {voice or 'پیش‌فرض'}")

    clips: list[dict] = []
    for key, text, start in NARRATION:
        wav = tts_dir / f"{key}.wav"
        window = windows[key]
        budget = max(2.5, window[1] - window[0])
        duration = 0.0
        scale = 0.97
        try:
            speak.synth_line(text, wav, voice=voice, engine=engine, length_scale=scale)
            duration = speak.wav_seconds(wav)
            # اگر صدا از پنجرهٔ صحنه بلندتر شد، یک بار تندتر خوانده می‌شود تا مکث نماند
            if duration > budget:
                scale = max(0.82, scale * budget / duration)
                log(f"[info] {key} بلندتر از پنجره بود ({duration:.2f}s/{budget:.2f}s)؛ با سرعت {scale:.2f} دوباره")
                speak.synth_line(text, wav, voice=voice, engine=engine, length_scale=scale)
                duration = speak.wav_seconds(wav)
        except Exception as exc:  # pragma: no cover - مدل/شبکه
            log(f"[warn] گویندگی {key} شکست خورد ({exc}); این خط بی‌صدا می‌ماند")
        clips.append(
            {
                "key": key,
                "text": text,
                "start": start,
                "duration": round(duration, 3),
                "length_scale": round(scale, 3),
                "file": str(wav) if duration > 0 else None,
            }
        )
        silence = max(0.0, budget - duration)
        log(f"گویندگی {key}: {duration:.2f}s (پنجره {budget:.2f}s، سکوت پرشده {silence:.2f}s)")
    (out_dir / "voice.txt").write_text(f"{engine}:{voice}\n", encoding="utf-8")
    return clips


# ---------------------------------------------------------------------------
# ۳) موسیقی آزاد (ساخته‌شده با numpy؛ بدون فایل ثالث)
# ---------------------------------------------------------------------------


def make_music(path: Path, seconds: float = TOTAL) -> Path:
    rate = 44100
    t = np.linspace(0.0, seconds, int(rate * seconds), endpoint=False)
    # آکورد گرم لا ماژور با ارتعاش آرام
    voices = []
    for freq, gain in ((110.0, 0.5), (164.81, 0.32), (220.0, 0.22), (277.18, 0.12)):
        lfo = 0.85 + 0.15 * np.sin(2 * math.pi * 0.07 * t + freq * 0.01)
        voices.append(gain * lfo * np.sin(2 * math.pi * freq * t + np.sin(2 * math.pi * 0.05 * t)))
    pad = np.sum(voices, axis=0)
    # نرم‌سازی ساده و حذف خش‌خش‌های نمونه‌برداری
    kernel = np.ones(64) / 64.0
    pad = np.convolve(pad, kernel, mode="same")
    fade = np.minimum(1.0, np.minimum(t / 3.0, (seconds - t) / 4.0))
    pad = pad * np.clip(fade, 0.0, 1.0) * 0.16
    stereo = np.stack([pad, np.roll(pad, 480)], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm.tobytes())
    log(f"موسیقی ساخته شد: {path} ({seconds:.0f}s)")
    return path


# ---------------------------------------------------------------------------
# ۴) رندر Manim
# ---------------------------------------------------------------------------


def render_scene(media_dir: Path, resolution: str, fps: int) -> Path:
    cmd = [
        sys.executable,
        "-m",
        "manim",
        "render",
        str(HERE / "scenes.py"),
        "DerivativeTangent",
        "-o",
        "derivative-tangent.mp4",
        "--media_dir",
        str(media_dir),
        "-r",
        resolution,
        "--fps",
        str(fps),
        "--disable_caching",
        "-v",
        "WARNING",
    ]
    run_captured(cmd, cwd=str(ROOT))
    found = sorted(
        media_dir.glob("videos/**/derivative-tangent.mp4"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if not found:
        found = sorted(
            media_dir.glob("videos/**/DerivativeTangent.mp4"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
    if not found:
        raise SystemExit("خروجی Manim پیدا نشد")
    log(f"ویدیوی خام Manim: {found[0]}")
    return found[0]


# ---------------------------------------------------------------------------
# ۵) صدا، زیرنویس و کدگذاری وب
# ---------------------------------------------------------------------------


def mix_audio(video: Path, clips: list[dict], music: Path, target: Path) -> Path:
    inputs: list[str] = ["-i", str(video)]
    filters: list[str] = []
    index = 1
    mix_labels: list[str] = []
    for clip in clips:
        if not clip["file"]:
            continue
        inputs += ["-i", clip["file"]]
        delay = int(round(clip["start"] * 1000))
        filters.append(f"[{index}:a]adelay={delay}|{delay},volume=1.0[a{index}]")
        mix_labels.append(f"[a{index}]")
        index += 1

    inputs += ["-i", str(music)]
    music_index = index
    filters.append(f"[{music_index}:a]volume=0.28[amusic]")
    mix_labels.append("[amusic]")

    if len(mix_labels) > 1:
        filters.append(
            "".join(mix_labels)
            + f"amix=inputs={len(mix_labels)}:duration=longest:normalize=0,"
            + "alimiter=limit=0.95,aresample=48000[aout]"
        )
    else:
        filters.append("[amusic]alimiter=limit=0.95,aresample=48000[aout]")

    cmd = [ffmpeg_bin(), "-y", *inputs, "-filter_complex", ";".join(filters),
           "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
           "-shortest", str(target)]
    run(cmd)
    return target


def write_vtt(path: Path, clips: list[dict]) -> Path:
    """زیرنویس از متن واقعی گویندگی ساخته می‌شود (نه از عنوان صحنه)."""

    def stamp(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

    lines = ["WEBVTT", ""]
    index = 0
    for clip in clips:
        if clip["duration"] <= 0:
            continue
        index += 1
        start = clip["start"]
        end = min(start + clip["duration"] + 0.4, start + clip["duration"] + 1.2)
        lines.append(str(index))
        lines.append(f"{stamp(start)} --> {stamp(end)} line:86% position:50% align:middle")
        lines.append(clip["text"])
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    log(f"زیرنویس نوشته شد: {path}")
    return path


def encode_mp4(source: Path, target: Path) -> Path:
    run(
        [
            ffmpeg_bin(), "-y", "-i", str(source),
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
            "-movflags", "+faststart", "-r", str(FPS), str(target),
        ]
    )
    return target


def encode_webm(source: Path, target: Path, max_bytes: int = 5 * 1024 * 1024) -> Path:
    for video_bitrate in (1100, 850, 650, 480):
        audio_bitrate = 96
        cmd_base = [
            ffmpeg_bin(), "-y", "-i", str(source),
            "-c:v", "libvpx-vp9", "-b:v", f"{video_bitrate}k",
            "-maxrate", f"{int(video_bitrate * 1.3)}k", "-bufsize", f"{video_bitrate * 2}k",
            "-row-mt", "1", "-tile-columns", "2", "-g", "240", "-pix_fmt", "yuv420p",
            "-c:a", "libopus", "-b:a", f"{audio_bitrate}k", "-ar", "48000",
            "-deadline", "good", "-cpu-used", "2",
        ]
        passlog = Path("/tmp/vp9-intro")
        run(cmd_base + ["-pass", "1", "-passlogfile", str(passlog), "-an", "-f", "null", "/dev/null"])
        run(cmd_base + ["-pass", "2", "-passlogfile", str(passlog), str(target)])
        size = target.stat().st_size
        log(f"WebM با {video_bitrate}k: {size / 1024 / 1024:.2f} MB")
        if size <= max_bytes:
            return target
    log("[warn] WebM به زیر ۵ مگابایت نرسید؛ آخرین خروجی نگه داشته شد")
    return target


def make_poster(source: Path, target: Path, at: float, width: int = 1280) -> Path:
    run(
        [
            ffmpeg_bin(), "-y", "-ss", f"{at}", "-i", str(source),
            "-frames:v", "1", "-vf", f"scale={width}:-2", "-c:v", "libwebp",
            "-quality", "82", str(target),
        ]
    )
    return target


def make_vertical(source: Path, target: Path) -> Path:
    filter_graph = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "boxblur=42:2,crop=1080:1920[bg];"
        "[0:v]scale=1040:-2[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)*0.40"
    )
    run(
        [
            ffmpeg_bin(), "-y", "-i", str(source),
            "-filter_complex", filter_graph,
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", "-r", str(FPS), str(target),
        ]
    )
    return target


def extract_storyboard(source: Path, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for index, moment in enumerate(STORYBOARD_TIMES, start=1):
        frame = out_dir / f"scene-{index}.png"
        run(
            [
                ffmpeg_bin(), "-y", "-ss", f"{moment}", "-i", str(source),
                "-frames:v", "1", "-vf", "scale=960:-2", str(frame),
            ]
        )
        frames.append(frame)
    log(f"{len(frames)} فریم استوری‌بورد ساخته شد")
    return frames


# ---------------------------------------------------------------------------
# اجرای اصلی
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="storyboard", choices=["storyboard", "final"])
    parser.add_argument("--out", default="out")
    parser.add_argument("--skip-tts", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    media_dir = ROOT / ".media"

    fonts_dir = prepare_fonts()
    os.environ["INTRO_FONT_DIR"] = str(fonts_dir)

    clips = []
    if args.stage == "final" and not args.skip_tts:
        clips = synthesize(out_dir)
        (out_dir / "timings.json").write_text(
            json.dumps(clips, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    if args.stage == "storyboard":
        raw = render_scene(media_dir, "960,540", 15)
        frames = extract_storyboard(raw, out_dir / "storyboard")
        (out_dir / "storyboard.md").write_text(
            "\n".join(
                [
                    "# استوری‌بورد ویدیوی مشتق و خط مماس",
                    "",
                    "یک فریم از هر صحنه‌ی ویدیوی «مشتق و خط مماس» (رندر کم‌کیفیت برای بازبینی).",
                    "",
                    *[
                        f"- صحنه‌ی {i + 1} — {span[0]} ({span[1]:.0f}–{span[2]:.0f}s): `{path.name}`"
                        for i, (path, span) in enumerate(zip(frames, SCENE_SPANS))
                    ],
                ]
            ),
            encoding="utf-8",
        )
        log("استوری‌بورد آماده است")
        return 0

    # مرحله‌ی نهایی
    raw = render_scene(media_dir, "1920,1080", FPS)
    music = make_music(out_dir / "music.wav")
    with_audio = mix_audio(raw, clips, music, out_dir / "derivative-tangent-with-audio.mp4")

    name = "derivative-tangent"
    encode_mp4(with_audio, out_dir / f"{name}.mp4")
    encode_webm(with_audio, out_dir / f"{name}.webm", max_bytes=8 * 1024 * 1024)
    make_vertical(with_audio, out_dir / f"{name}-vertical.mp4")
    make_poster(with_audio, out_dir / "poster.webp", at=43.5, width=1280)
    make_poster(out_dir / f"{name}-vertical.mp4", out_dir / "poster-vertical.webp", at=43.5, width=720)
    write_vtt(out_dir / f"{name}.fa.vtt", clips)
    extract_storyboard(with_audio, out_dir / "storyboard")

    durations = {clip["key"]: clip["duration"] for clip in clips}
    missing = [key for key, value in durations.items() if value <= 0]
    report = {
        "voice": VOICE,
        "total_seconds": probe_duration(with_audio),
        "files": {
            item.name: round(item.stat().st_size / 1024, 1)
            for item in (
                out_dir / "derivative-tangent.mp4",
                out_dir / "derivative-tangent.webm",
                out_dir / "derivative-tangent-vertical.mp4",
                out_dir / "poster.webp",
            )
            if item.exists()
        },
        "narration_seconds": durations,
        "missing_narration": missing,
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    log(json.dumps(report, ensure_ascii=False))
    if missing:
        log(f"[warn] این خطوط گویندگی ندارند: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
