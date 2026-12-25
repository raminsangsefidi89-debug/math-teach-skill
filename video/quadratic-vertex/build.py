#!/usr/bin/env python3
"""ساخت ویدیوی «معادله درجه دوم و رأس سهمی» با Manim Community (اجباری طبق AGENTS.md).

مرحله‌ها:
  1) ساخت فونت TTF وزیرمتن از woff2 موجود در ریپو (برای Pango/Manim)
  2) رندر هر صحنه با Manim (scenes.py) — storyboard در کیفیت پایین، final در 1080p30
  3) در final: گویندگی فارسی هر صحنه با edge-tts، کشیدن/پرکردن هر قطعه تا
     اندازه‌ی بزرگ‌تر (تصویر با فریز فریم آخر، صدا با سکوت) و چسباندن قطعه‌ها
  4) خروجی MP4 (H.264 + AAC، +faststart) + کاور webp + زیرنویس .vtt + report.json

اجرا:
  python video/quadratic-vertex/build.py --stage storyboard --out out
  python video/quadratic-vertex/build.py --stage final      --out out
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FONT_SRC = ROOT / "vendor" / "vazirmatn" / "fonts"
FONT_OUT = HERE / "fonts"
SLUG = "quadratic-vertex"
VOICE = os.environ.get("QUADRATIC_VOICE", "fa-IR-DilaraNeural")

# ترتیب صحنه‌ها مطابق SCRIPT.md؛ متن گویندگی هر صحنه (فارسی گفتاری)
SCENES = [
    (
        "ball-hook",
        "BallHook",
        "توپ را پرتاب می‌کنی؛ بالا می‌رود، بالا می‌رود… و درست در یک لحظه، قبل از برگشتن، به اوج می‌رسد. آن لحظه کجاست؟",
    ),
    (
        "symmetry",
        "Symmetry",
        "نمودار هر تابع درجه دوم یک سهمی است و کاملاً قرینه است. اگر از نقطه‌ای به نام رأس، یک خط عمودی بکشی، دو طرف سهمی مثل آینه روی هم می‌افتند. این خط، محور تقارن است.",
    ),
    (
        "main-example",
        "MainExample",
        "مثال اصلی ما: ایگرگ برابر ایکس به توان دو، منهای چهار ایکس، به‌علاوه‌ی سه. چون ضریب ایکس دو، یعنی یک، مثبت است، دهانه رو به بالا باز می‌شود و رأس، پایین‌ترین نقطه‌ی نمودار است.",
    ),
    (
        "find-h",
        "FindH",
        "طول رأس از فرمول اچ برابر منفی ب تقسیم بر دو آ به دست می‌آید. این‌جا دو منفی داریم؛ حواست باشد و با پرانتز بنویس تا اچ برابر دو شود. پس محور تقارن، خط ایکس برابر دو است.",
    ),
    (
        "find-k",
        "FindK",
        "حالا اچ را در خود معادله بگذار تا کا به دست آید: چهار منهای هشت به‌علاوه‌ی سه می‌شود منفی یک. رأس، نقطه‌ی دو و منفی یک است؛ و شکل رأس تابع می‌شود: ایگرگ برابر ایکس منهای دو به توان دو، منهای یک.",
    ),
    (
        "roots",
        "Roots",
        "ریشه‌ها یعنی جاهایی که سهمی محور افقی را قطع می‌کند. با تجزیه، ایکس برابر یک یا سه به دست می‌آید؛ و برخورد با محور عمودی در عدد سه است.",
    ),
    (
        "shortcut-delta",
        "ShortcutDelta",
        "یک راه سریع برای چک‌کردن: طول رأس، دقیقاً میانگین دو ریشه است. و علامت دلتا می‌گوید سهمی چند بار محور را قطع می‌کند؛ این‌جا دلتا مثبت است، پس دو ریشه داریم.",
    ),
    (
        "reverse-ball",
        "ReverseBall",
        "حالا دهانه را برعکس کن؛ مثل مسیر توپ. ضریب ایکس دو منفی است، پس سهمی رو به پایین باز می‌شود و رأس بالاترین نقطه است — همان اوج توپ! رأس این سهمی، سه و چهار است و ریشه‌هایش یک و پنج‌اند.",
    ),
    (
        "summary",
        "Summary",
        "روش در سه قدم: ضرایب را بخوان، رأس را پیدا کن، بعد رسم کن و ریشه‌ها را مشخص کن. و دو خطای رایج را به خاطر بسپار: منفی فرمول را جا نینداز و برای عدد منفی پرانتز بگذار. حالا نوبت توست.",
    ),
]


def log(message: str) -> None:
    print(f"[quadratic-vertex] {message}", flush=True)


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(part) for part in cmd))
    return subprocess.run([str(part) for part in cmd], check=True, **kwargs)


def run_captured(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(part) for part in cmd))
    result = subprocess.run(
        [str(part) for part in cmd], capture_output=True, text=True, **kwargs
    )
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


def probe_duration(path: Path) -> float:
    probe = shutil.which("ffprobe")
    if probe:
        result = subprocess.run(
            [
                probe, "-v", "error", "-show_entries", "format=duration",
                "-of", "json", str(path),
            ],
            capture_output=True, text=True, check=False,
        )
        try:
            return float(json.loads(result.stdout)["format"]["duration"])
        except Exception:
            pass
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
# ۱) فونت وزیرمتن (همان الگوی video/intro/build.py)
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
    fonts_dir = Path.home() / ".fonts"
    fonts_dir.mkdir(parents=True, exist_ok=True)
    for ttf in FONT_OUT.glob("*.ttf"):
        shutil.copy2(ttf, fonts_dir / ttf.name)
    if shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f", str(fonts_dir)], check=False)
    return FONT_OUT


# ---------------------------------------------------------------------------
# ۲) رندر Manim (اجباری)
# ---------------------------------------------------------------------------


def render_manim_scene(class_name: str, slug: str, media_dir: Path, resolution: str, fps: int) -> Path:
    env = dict(os.environ)
    env["QUADRATIC_FONT_DIR"] = str(FONT_OUT)
    cmd = [
        sys.executable, "-m", "manim", "render",
        str(HERE / "scenes.py"), class_name,
        "-o", f"{slug}.mp4",
        "--media_dir", str(media_dir),
        "-r", resolution,
        "--fps", str(fps),
        "-v", "WARNING",
    ]
    log("$ " + " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), env=env)
    if result.stdout:
        print(result.stdout[-3000:])
    if result.returncode != 0:
        print(result.stderr[-6000:])
        raise SystemExit(f"رندر Manim برای صحنه‌ی {class_name} شکست خورد")
    found = sorted(
        media_dir.glob(f"videos/**/{slug}.mp4"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if not found:
        raise SystemExit(f"خروجی Manim صحنه‌ی {class_name} پیدا نشد")
    return found[0]


# ---------------------------------------------------------------------------
# ۳) گویندگی فارسی هر صحنه با edge-tts (صدای بی‌صدا در صورت خطا)
# ---------------------------------------------------------------------------


def silent_wav(path: Path, seconds: float) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(44100 * max(seconds, 0.1))
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(44100)
        handle.writeframes(b"\x00\x00" * frames)
    return path


def synthesize_narration(slug: str, text: str, wav_dir: Path, fallback_seconds: float) -> tuple[Path, float, bool]:
    media = wav_dir / f"{slug}.mp3"
    ok = True
    try:
        run([
            sys.executable, "-m", "edge_tts",
            "--voice", VOICE,
            "--text", text,
            "--write-media", str(media),
        ])
    except subprocess.CalledProcessError as exc:
        ok = False
        log(f"[warn] edge-tts برای {slug} شکست خورد ({exc}); قطعه بی‌صدا می‌ماند")
    if ok and media.exists():
        return media, probe_duration(media), True
    silent = silent_wav(wav_dir / f"{slug}-silent.wav", fallback_seconds)
    return silent, fallback_seconds, False


# ---------------------------------------------------------------------------
# ۴) storyboard: فریم میانی و پایانی هر صحنه در کیفیت پایین
# ---------------------------------------------------------------------------


def extract_frame(video: Path, at: float, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    run([
        ffmpeg_bin(), "-y", "-v", "error",
        "-ss", f"{max(at, 0.0):.2f}", "-i", str(video),
        "-frames:v", "1", "-vf", "scale=960:-2", str(target),
    ])
    return target


def stage_storyboard(out: Path) -> dict:
    media_dir = out / "manim-media-storyboard"
    frames_dir = out / "storyboard"
    report_scenes = []
    for index, (slug, class_name, _text) in enumerate(SCENES, start=1):
        video = render_manim_scene(class_name, slug, media_dir, "960,540", 15)
        duration = probe_duration(video)
        mid = extract_frame(video, duration * 0.55, frames_dir / f"scene-{index:02d}-mid.png")
        end = extract_frame(video, max(duration - 0.4, 0.0), frames_dir / f"scene-{index:02d}-end.png")
        # نسخه‌ی خام کم‌کیفیت هر صحنه هم برای پیش‌نمایش نگه داشته می‌شود
        preview = out / f"preview-{index:02d}-{slug}.mp4"
        shutil.copy2(video, preview)
        report_scenes.append({
            "index": index, "slug": slug, "class": class_name,
            "duration": round(duration, 3),
            "mid_frame": str(mid), "end_frame": str(end),
            "preview": str(preview),
        })
        log(f"storyboard صحنه‌ی {index} ({class_name}): {duration:.1f}s")
    return {"stage": "storyboard", "scenes": report_scenes}


# ---------------------------------------------------------------------------
# ۵) final: رندر 1080p + گویندگی + چسباندن + کاور + زیرنویس
# ---------------------------------------------------------------------------


def format_vtt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def stage_final(out: Path) -> dict:
    media_dir = out / "manim-media-final"
    segments_dir = out / "segments"
    wav_dir = out / "narration"
    segments_dir.mkdir(parents=True, exist_ok=True)
    wav_dir.mkdir(parents=True, exist_ok=True)

    report_scenes = []
    segment_files: list[Path] = []
    cues: list[tuple[float, float, str]] = []
    cursor = 0.0
    poster_source: Path | None = None

    for index, (slug, class_name, text) in enumerate(SCENES, start=1):
        video = render_manim_scene(class_name, slug, media_dir, "1920,1080", 30)
        video_duration = probe_duration(video)
        audio, audio_duration, has_voice = synthesize_narration(
            slug, text, wav_dir, video_duration
        )
        target_duration = max(video_duration, audio_duration)
        segment = segments_dir / f"segment-{index:02d}-{slug}.mp4"
        run([
            ffmpeg_bin(), "-y", "-v", "error",
            "-i", str(video), "-i", str(audio),
            "-filter_complex",
            "[0:v]tpad=stop_mode=clone:stop_duration="
            f"{max(target_duration - video_duration, 0):.3f},"
            f"trim=duration={target_duration:.3f},setpts=PTS-STARTPTS[v];"
            f"[1:a]apad,atrim=duration={target_duration:.3f},asetpts=PTS-STARTPTS[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-profile:v", "high",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
            str(segment),
        ])
        segment_files.append(segment)
        cues.append((cursor, cursor + target_duration, text))
        cursor += target_duration
        if class_name == "FindK":
            poster_source = video
        report_scenes.append({
            "index": index, "slug": slug, "class": class_name,
            "video_duration": round(video_duration, 3),
            "audio_duration": round(audio_duration, 3),
            "has_voice": has_voice,
            "segment_duration": round(target_duration, 3),
            "start": round(cues[-1][0], 3),
        })
        log(f"final صحنه‌ی {index} ({class_name}): ویدیو {video_duration:.1f}s صدا {audio_duration:.1f}s")

    list_file = out / "concat.txt"
    list_file.write_text(
        "".join(f"file '{item.resolve()}'\n" for item in segment_files), encoding="utf-8"
    )
    final_mp4 = out / f"{SLUG}.mp4"
    run([
        ffmpeg_bin(), "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", str(final_mp4),
    ])

    # زیرنویس فارسی
    vtt = out / f"{SLUG}.fa.vtt"
    lines = ["WEBVTT", ""]
    for start, end, text in cues:
        lines += [f"{format_vtt_time(start)} --> {format_vtt_time(end)}", text, ""]
    vtt.write_text("\n".join(lines), encoding="utf-8")

    # کاور از صحنه‌ی FindK
    poster = out / f"{SLUG}-poster.webp"
    if poster_source is not None:
        duration = probe_duration(poster_source)
        png = out / f"{SLUG}-poster.png"
        extract_frame(poster_source, max(duration - 0.6, 0.0), png)
        try:
            from PIL import Image

            with Image.open(png) as image:
                image.convert("RGB").resize((1280, 720)).save(poster, "WEBP", quality=88)
        except Exception as exc:
            log(f"[warn] ساخت کاور webp ناموفق ({exc})؛ png نگه داشته می‌شود")
            poster = png

    return {
        "stage": "final",
        "voice": VOICE,
        "total_duration": round(cursor, 3),
        "mp4": str(final_mp4),
        "vtt": str(vtt),
        "poster": str(poster),
        "scenes": report_scenes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ساخت ویدیوی رأس سهمی با Manim")
    parser.add_argument("--stage", choices=["storyboard", "final"], default="storyboard")
    parser.add_argument("--out", default="out")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    prepare_fonts()
    report = stage_storyboard(out) if args.stage == "storyboard" else stage_final(out)
    report_path = out / "report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    log(f"گزارش: {report_path}")
    log(f"مرحله‌ی {args.stage} تمام شد")


if __name__ == "__main__":
    main()
