#!/usr/bin/env python3
"""ساخت ویدیوی درس «مجموع اعداد دو رقمی مضرب ۶» (بر پایه‌ی خط تولید ویدیوی معرفی).

مرحله‌ها:
  1) ساخت فونت TTF از woff2 موجود در ریپو (برای Pango/Manim)
  2) گویندگی فارسی با مدل محلی — بدون هیچ API ابری
     پیش‌فرض: ``chatterbox`` با صدای ``voice1`` از ``amirzandi/Chatterbox-Persian-TTS``
     (تغییر با متغیرهای TTS_ENGINE و TTS_VOICE؛ مثلاً piper یا hf یا mms)
  3) موسیقی آزاد: پد محیطی ساخته‌شده با numpy
  4) رندر صحنه با Manim Community
  5) ترکیب صدا، ساخت MP4/WebM/کاور/نسخه‌ی عمودی و زیرنویس VTT

اجرا:
  python video/lessons/hesaban1-final-quadratic-delta/build.py --stage storyboard --out out
  python video/lessons/hesaban1-final-quadratic-delta/build.py --stage final --out out
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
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
TOTAL = 34.0
# گویندگی: فقط Audio8 فارسی (Chatterbox از پروژه حذف شد)؛ Piper تنها پشتیبان اضطراری است
# قانون: متن گویندگی با اعراب نوشته می‌شود و مکث‌های طبیعی با «،» و PAUSES ساخته می‌شوند.
ENGINE = os.environ.get("TTS_ENGINE", "audio8").strip().lower()
DEFAULT_VOICES = {
    "audio8": "voice1",
    "piper": "fa_IR-gyro-medium",
    "hf": "alifthi_s0",
    "mms": "mms_fas",
}
VOICE = (
    os.environ.get("TTS_VOICE")
    or os.environ.get("PIPER_VOICE")
    or DEFAULT_VOICES.get(ENGINE, "")
).strip()

# متن گویندگی و زمان شروع هر خط (ثانیه) — با بازه‌های صحنه در scenes.py هم‌خوان است
# متن هر صحنه یک نفسِ پیوسته است (ویرگول به‌جای نقطه) تا مکثِ اضافه نماند.
# زمان شروع هر خط پس از ساخت صدا و از روی طول واقعیِ آن محاسبه می‌شود.
NARRATION: list[tuple[str, str, float | None]] = [
    ("s1", "این هم همان معادلهٔ سؤال یک آزمون نهایی حسابان یک، خرداد هزار و چهارصد و سه است؛ این‌بار می‌خواهیم ریشه‌های چهار ایکس مربع منهای سه ایکس منهای هفت را پیدا کنیم.", None),
    ("s2", "کلید حل معادلهٔ درجه دوم، دلتاست: بی مربع منهای چهار ای سی؛ علامت دلتا می‌گوید چند ریشهٔ حقیقی داریم.", None),
    ("s3", "دلتا را حساب می‌کنیم: منهای سه به توان دو می‌شود نه، منهای چهار ضربدر چهار ضربدر منهای هفت می‌شود صد و دوازده، جمعشان صد و بیست و یک.", None),
    ("s4", "ریشهٔ صد و بیست و یک یازده است؛ پس ایکس می‌شود منهای بی به‌علاوه یا منهای رادیکال دلتا، تقسیم بر دو ای، یعنی سه به‌علاوه یا منهای یازده تقسیم بر هشت.", None),
    ("s5", "پس دو ریشه داریم: هفت چهارم و منهای یک.", None),
    ("s6", "با فرمول ویتا هم چک می‌کنیم: جمعشان سه چهارم است و ضربشان منهای هفت چهارم؛ دقیقاً همان چیزی که ضرایب می‌گفتند.", None),]

# مکث‌های اختیاری بعد از هر خط (ثانیه) — برای نفس‌گرفتن‌های طبیعی و تأکید
PAUSES: dict[str, float] = {}

LEAD_IN = 0.5      # پیش از اولین جمله
GAP = 0.5          # بین دو جمله (کوتاه: مکثِ اضافه نماند)
TAIL = 1.6         # نگه‌داشتن کارت پایانی بعد از آخرین جمله
MIN_SCENE = 5.6    # کمترین زمان هر صحنه تا پویانمایی‌ها جا شوند
MAX_GAP = 1.0      # بیشترین مکث بین دو جمله (فاصلهٔ اضافه در پایان پخش می‌شود)
DESIGN_SCENE = 9.5  # طول صحنه‌ای که پویانمایی‌ها برایش تنظیم شده‌اند
MAX_TOTAL = 50.0   # سقف طول ویدیو؛ بیشتر از این، گویندگی کمی جمع می‌شود
TRIM = 0.10        # سکوتی که از دو سر هر خط زده می‌شود (ثانیه)
EST_RATE = 3.6     # کلمه بر ثانیه برای برآورد طول، وقتی صدای واقعی در دست نیست

# بازه‌ی هر صحنه برای زیرنویس (پس از ساخت صدا با plan_timing پر می‌شود)
SCENE_SPANS: list[tuple[str, float, float]] = []
STORYBOARD_TIMES: list[float] = [4.0, 11.0, 18.5, 26.0, 33.5, 41.0]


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


def plan_timing(clips: list[dict] | None = None, out_dir: Path | None = None) -> dict:
    """زمان‌بندی صحنه‌ها را از طول واقعی گویندگی می‌سازد.

    نتیجه: نه سکوتِ چندثانیه‌ای بین جمله‌ها می‌ماند، نه تصویر از صدا جدا می‌شود.
    """
    global TOTAL, STORYBOARD_TIMES, SCENE_SPANS

    durations = {clip["key"]: max(0.0, float(clip["duration"])) for clip in (clips or [])}
    line_count = len(NARRATION)
    estimated = [
        round(max(1.6, len(text.split()) / EST_RATE), 3) for _key, text, _start in NARRATION
    ]
    # خطی که صدایش ساخته نشده (مثلاً --skip-tts)، با برآوردِ تعداد کلمه زمان می‌گیرد
    need = [
        durations[key] if durations.get(key) else estimated[index]
        for index, (key, _text, _start) in enumerate(NARRATION)
    ]
    measured = sum(1 for index, (key, _t, _s) in enumerate(NARRATION) if durations.get(key))
    for index, (key, _text, _start) in enumerate(NARRATION):
        durations[key] = need[index]

    # اگر پویانمایی هر صحنه به کمترین زمان (MIN_SCENE) نیاز دارد، زیادیِ زمان
    # بین جمله‌ها (تا سقف MAX_GAP) و کارت پایانی پخش می‌شود تا نه جمله‌ها به هم
    # بچسبند و نه آخرِ ویدیو سکوتِ طولانی بماند.
    natural_total = LEAD_IN + sum(need) + GAP * max(0, line_count - 1) + TAIL
    min_total = MIN_SCENE * line_count
    extra = max(0.0, min_total - natural_total)
    gap = GAP
    if extra > 0 and line_count > 1:
        gap = min(MAX_GAP, GAP + extra / (line_count - 1))
        extra -= (gap - GAP) * (line_count - 1)
    tail = TAIL + max(0.0, extra)

    starts: list[float] = []
    cursor = LEAD_IN
    for index in range(line_count):
        starts.append(round(cursor, 3))
        key = NARRATION[index][0]
        cursor += need[index] + gap + max(0.0, float(PAUSES.get(key, 0.0)))
    total = round(cursor - gap + tail, 3)

    boundaries = [0.0]
    for start in starts[1:]:
        boundaries.append(round(max(boundaries[-1] + MIN_SCENE, start - gap / 2), 3))
    seg = [[boundaries[index], 0.0] for index in range(len(starts))]
    for index in range(len(seg) - 1):
        seg[index][1] = boundaries[index + 1]
    seg[-1][1] = round(max(seg[-2][1] + MIN_SCENE, total), 3)
    total = seg[-1][1]

    speed = max(0.55, min(1.0, (total / len(seg)) / DESIGN_SCENE))

    NARRATION[:] = [
        (key, text, starts[index]) for index, (key, text, _old) in enumerate(NARRATION)
    ]
    TOTAL = round(total, 3)
    labels = ["سؤال", "دنباله", "تعداد جمله", "جفت‌کردن", "جمع", "فرمول"]
    SCENE_SPANS = [
        (labels[index], round(seg[index][0], 1), round(seg[index][1], 1))
        for index in range(len(seg))
    ]
    STORYBOARD_TIMES = [round((a + b) / 2, 2) for a, b in seg]

    timing = {
        "seg": [[round(a, 3), round(b, 3)] for a, b in seg],
        "total": TOTAL,
        "speed": round(speed, 3),
        "starts": starts,
        "durations": durations,
        "measured_lines": measured,
        "gap": round(gap, 3),
        "tail": round(tail, 3),
        "engine": ENGINE,
        "voice": VOICE,
    }
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "timing.json"
        path.write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
        os.environ["LESSON_TIMING"] = str(path)
    os.environ["LESSON_SPEED"] = f"{speed:.3f}"
    if clips:
        by_key = {clip["key"]: clip for clip in clips}
        for key, _text, start in NARRATION:
            if key in by_key:
                by_key[key]["start"] = start
    log(
        f"زمان‌بندی: {TOTAL:.1f}s، سرعت پویانمایی {speed:.2f}، "
        f"صحنه‌ها {[round(b - a, 1) for a, b in seg]}"
    )
    return timing


def poster_moment() -> float:
    """لحظه‌ای که خط مماس و فرمول روی صفحه کامل است (برای کاور)."""
    first, last = SCENE_SPANS[4][1], SCENE_SPANS[4][2]
    return round(max(first + 1.2, min(TOTAL - 1.2, last - 1.0)), 2)


def _ffmpeg_quiet(args: list[str]) -> bool:
    """اجرای ffmpeg بدون پرتاب خطا؛ True اگر موفق بود."""
    try:
        exe = ffmpeg_bin()
    except SystemExit:
        return False
    result = subprocess.run(
        [exe, "-y", "-hide_banner", "-loglevel", "error", *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        log(f"[warn] ffmpeg: {result.stderr.strip()[:200]}")
        return False
    return True


def trim_silence(wav: Path) -> Path:
    """سکوت دو سر هر خط را می‌زند تا مکثِ اضافه بین جمله‌ها نماند."""
    tmp = wav.with_name(wav.stem + ".trim.wav")
    graph = (
        "silenceremove=start_periods=1:start_threshold=-45dB:"
        f"start_silence={TRIM:.2f}:stop_periods=-1:stop_threshold=-45dB:"
        f"stop_silence={TRIM:.2f}"
    )
    ok = _ffmpeg_quiet(
        ["-i", str(wav), "-af", graph, "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(tmp)]
    )
    if not ok or not tmp.exists() or tmp.stat().st_size <= 44:
        tmp.unlink(missing_ok=True)
        return wav
    tmp.replace(wav)
    return wav


def speed_up(wav: Path, factor: float) -> Path:
    """گویندگی را کمی جمع می‌کند (بدون تغییر زیر و بمی) تا ویدیو از حد نگذرد."""
    if factor <= 1.01:
        return wav
    tmp = wav.with_name(wav.stem + ".fast.wav")
    ok = _ffmpeg_quiet(
        ["-i", str(wav), "-filter:a", f"atempo={factor:.3f}", "-ac", "1", "-ar", "44100",
         "-c:a", "pcm_s16le", str(tmp)]
    )
    if not ok or not tmp.exists() or tmp.stat().st_size <= 44:
        tmp.unlink(missing_ok=True)
        return wav
    tmp.replace(wav)
    return wav


def speaker() -> tuple[str, str]:
    """موتور و صدای گویندگی؛ اگر موتور پیش‌فرض نصب نبود، به Piper برمی‌گردیم."""
    global ENGINE, VOICE

    if ENGINE == "audio8":
        try:
            import video.tts.audio8_engine  # noqa: F401,PLC0415
        except Exception as exc:
            log(f"[warn] Audio8 در دسترس نیست ({exc})؛ گویندگی با piper انجام می‌شود")
            ENGINE = "piper"
            VOICE = os.environ.get("PIPER_VOICE", DEFAULT_VOICES["piper"])
    return ENGINE, VOICE


def _concat_wavs(parts: list[Path], target: Path) -> Path:
    """چسباندن چند WAV هم‌فرمت (برای وقتی یک جمله را تکه‌تکه می‌خوانیم)."""
    with wave.open(str(target), "wb") as out:
        first = True
        for part in parts:
            with wave.open(str(part), "rb") as handle:
                if first:
                    out.setnchannels(handle.getnchannels())
                    out.setsampwidth(handle.getsampwidth())
                    out.setframerate(handle.getframerate())
                    first = False
                out.writeframes(handle.readframes(handle.getnframes()))
    return target


def _synth_once(text: str, wav: Path, engine: str, voice: str, attempts: int) -> float:
    """چند تلاش برای یک تکهٔ متن؛ خطای چترباکس تصادفی است، پس تکرار جواب می‌دهد."""
    from video.tts import speak  # noqa: PLC0415

    last: object = "نامشخص"
    for attempt in range(1, attempts + 1):
        try:
            speak.synth_line(text, wav, voice=voice or None, engine=engine)
            trim_silence(wav)
            duration = speak.wav_seconds(wav)
            if duration > 0.4:
                return duration
            last = "خروجی خالی"
        except Exception as exc:  # noqa: BLE001 - خطای مدل/توکنایزر
            last = exc
            log(f"[warn] تلاش {attempt} شکست خورد ({exc})")
    raise RuntimeError(str(last))


def _split(parts: list[str], limit: int = 3) -> list[list[str]]:
    """شکستن یک جمله به گروه‌های حداکثر ``limit`` کلمه‌ای."""
    words = " ".join(parts).split()
    groups = [" ".join(words[i:i + limit]) for i in range(0, len(words), limit)]
    return [[group] for group in groups if group]


def _synth_chunks(chunks: list[list[str]], wav: Path, engine: str, voice: str) -> float:
    """هر تکه را جدا می‌خواند و صداها را به هم می‌چسباند."""
    pieces: list[Path] = []
    for index, chunk in enumerate(chunks):
        piece = wav.with_name(f"{wav.stem}-part{index + 1}.wav")
        _synth_once(" ".join(chunk), piece, engine, voice, attempts=3)
        pieces.append(piece)
    _concat_wavs(pieces, wav)
    for piece in pieces:
        piece.unlink(missing_ok=True)
    return speak_seconds(wav)


def speak_seconds(wav: Path) -> float:
    from video.tts import speak  # noqa: PLC0415

    return speak.wav_seconds(wav)


def text_variants(text: str) -> list[str]:
    """گونه‌های جزئیِ همان جمله (فقط نشانه‌گذاری) برای وقتی مدل روی یک رشته گیر می‌کند."""
    variants = [text]
    for old, new in (("،", "."), ("؛", "."), ("؟", "."), ("هٔ", "هی"), ("ٔ", "")):
        if old in text:
            variants.append(text.replace(old, new))
    if "،" in text:
        variants.append(text.replace("،", ".").replace("هٔ", "هی"))
    unique: list[str] = []
    for variant in variants:
        if variant not in unique:
            unique.append(variant)
    return unique


def synth_robust(text: str, wav: Path, engine: str, voice: str, attempts: int = 3) -> float:
    """گویندگی یک خط با چند لایه پشتیبان.

    ۱) کل جمله با چند گونهٔ نشانه‌گذاری، ۲) شکستن از «،» و خواندن هر تکه،
    ۳) گروه‌های سه‌کلمه‌ای.
    خطای «index out of range in self» در چترباکس تصادفی است و تکرار/تکه‌تکه کردن
    عملاً همیشه صدای سالم می‌دهد.
    """
    last: object = "نامشخص"
    for index, variant in enumerate(text_variants(text)):
        try:
            return _synth_once(variant, wav, engine, voice, attempts if index == 0 else 2)
        except Exception as exc:  # noqa: BLE001
            last = exc
            if index == 0:
                log(f"[warn] این خط با متن اصلی خوانده نشد ({exc})؛ گونه‌های دیگر امتحان می‌شود")

    clauses = [piece.strip() for piece in re.split(r"[،؛:]", text) if piece.strip()]
    plans = [
        ("جمله به تکه‌های کوتاه", [[clause] for clause in clauses]),
        ("جمله به گروه‌های سه‌کلمه‌ای", _split(clauses)),
    ]
    for label, chunks in plans:
        if len(chunks) < 2:
            continue
        log(f"[info] {label} شکسته شد ({len(chunks)} تکه) تا صدا ساخته شود")
        try:
            return _synth_chunks(chunks, wav, engine, voice)
        except Exception as exc:  # noqa: BLE001
            last = exc
            log(f"[warn] {label} هم شکست خورد ({exc})")
    raise RuntimeError(str(last))


def synthesize(out_dir: Path) -> list[dict]:
    """گویندگی محلی با موتور انتخاب‌شده؛ طول هر خط از خودِ صدا اندازه‌گیری می‌شود."""
    sys.path.insert(0, str(ROOT))
    from video.tts import speak  # noqa: PLC0415

    tts_dir = out_dir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)
    engine, voice = speaker()
    log(f"گویندگی محلی با موتور {engine} و صدای {voice or 'پیش‌فرض'}")

    # Audio8: همهٔ خط‌ها با یک بار بارگذاری مدل خوانده می‌شوند (خط‌به‌خط بسیار کند بود)
    if engine == "audio8":
        try:
            from video.tts import audio8_engine  # noqa: PLC0415

            batch = audio8_engine.prefetch(
                [(key, text, tts_dir / f"{key}.wav") for key, text, _ in NARRATION], voice
            )
            log(f"[info] گویندگی دسته‌ای Audio8: {len(batch)} خط در یک اجرا")
        except Exception as exc:  # noqa: BLE001
            log(f"[warn] گویندگی دسته‌ای Audio8 انجام نشد ({exc})؛ خط‌به‌خط ادامه می‌دهیم")

    clips: list[dict] = []
    for key, text, start in NARRATION:
        wav = tts_dir / f"{key}.wav"
        expected = max(1.6, len(text.split()) / EST_RATE)
        duration = 0.0
        try:
            duration = probe_duration(wav) if wav.exists() and wav.stat().st_size > 5000 else 0.0
            if duration <= 0.4:
                duration = synth_robust(text, wav, engine, voice)
            if duration > expected * 1.9:
                # خروجی پرت (تکرار/کشیدگی): یک بار دیگر خوانده می‌شود
                log(f"[warn] {key} خروجی پرت داد ({duration:.1f}s ≈ {expected:.1f}s)؛ یک بار دیگر")
                duration = synth_robust(text, wav, engine, voice)
        except Exception as exc:  # pragma: no cover - مدل/شبکه
            log(f"[warn] گویندگی {key} شکست خورد ({exc}); این خط بی‌صدا می‌ماند")
            duration = 0.0
        clips.append(
            {
                "key": key,
                "text": text,
                "start": start,
                "duration": round(duration, 3),
                "file": str(wav) if duration > 0 else None,
            }
        )
        log(f"گویندگی {key}: {duration:.2f}s (برآورد {expected:.2f}s)")

    # گذر دوم: خطی که در دور اول بی‌صدا ماند، دوباره (با تلاش بیشتر) خوانده می‌شود
    silent = [clip for clip in clips if clip["duration"] <= 0]
    if silent:
        log(f"[info] گذر دوم گویندگی برای {len(silent)} خط بی‌صدا")
        for clip in silent:
            wav = tts_dir / f"{clip['key']}.wav"
            try:
                duration = synth_robust(clip["text"], wav, engine, voice, attempts=4)
                clip["duration"] = round(duration, 3)
                clip["file"] = str(wav)
                log(f"گویندگی {clip['key']} (گذر دوم): {duration:.2f}s")
            except Exception as exc:  # noqa: BLE001
                log(f"[warn] {clip['key']} در گذر دوم هم بی‌صدا ماند ({exc})")

    # سقف طول: اگر مجموع گویندگی از بودجهٔ MAX_TOTAL بیشتر شد، همهٔ خط‌ها کمی جمع می‌شوند
    speech = sum(clip["duration"] for clip in clips)
    budget = MAX_TOTAL - LEAD_IN - GAP * max(0, len(clips) - 1) - TAIL
    if speech > budget > 0:
        factor = min(1.3, speech / budget)
        log(f"[info] گویندگی {speech:.1f}s از بودجهٔ {budget:.1f}s بیشتر است؛ {factor:.2f}× جمع می‌شود")
        for clip in clips:
            if clip["file"]:
                path = Path(clip["file"])
                speed_up(path, factor)
                clip["duration"] = round(speak.wav_seconds(path), 3)

    (out_dir / "voice.txt").write_text(f"{ENGINE}:{VOICE}\n", encoding="utf-8")
    return clips


# ---------------------------------------------------------------------------
# ۳) موسیقی آزاد (ساخته‌شده با numpy؛ بدون فایل ثالث)
# ---------------------------------------------------------------------------


def make_music(path: Path, seconds: float | None = None) -> Path:
    seconds = float(seconds or TOTAL)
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
        "QuadraticDelta",
        "-o",
        "hesaban1-final-quadratic-delta.mp4",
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
        media_dir.glob("videos/**/hesaban1-final-quadratic-delta.mp4"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if not found:
        found = sorted(
            media_dir.glob("videos/**/QuadraticDelta.mp4"),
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
            + "alimiter=limit=0.95,aresample=48000,apad[aout]"
        )
    else:
        filters.append("[amusic]alimiter=limit=0.95,aresample=48000,apad[aout]")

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
    for position, clip in enumerate(clips):
        start = float(clip.get("start") or 0.0)
        duration = float(clip.get("duration") or 0.0)
        if duration <= 0:
            # بعضی موتورهای گویندگی طول هر خط را برنمی‌گردانند؛ در آن حالت
            # انتهای cue را از شروع خط بعدی می‌گیریم تا زیرنویس هیچ‌وقت خالی نماند.
            if position + 1 < len(clips):
                duration = max(1.2, float(clips[position + 1].get("start") or start) - start - 0.15)
            else:
                duration = 4.0
        if start + duration <= 0:
            continue
        index += 1
        end = min(start + duration + 0.4, start + duration + 1.2)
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
    if not args.skip_tts:
        # در استوری‌بورد هم صدا ساخته می‌شود تا بازهٔ صحنه‌ها با طول واقعی صدا هم‌خوان باشد
        clips = synthesize(out_dir)
    plan_timing(clips, out_dir)
    if clips:
        (out_dir / "timings.json").write_text(
            json.dumps(clips, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    if args.stage == "storyboard":
        raw = render_scene(media_dir, "960,540", 15)
        frames = extract_storyboard(raw, out_dir / "storyboard")
        (out_dir / "storyboard.md").write_text(
            "\n".join(
                [
                    "# استوری‌بورد ویدیوی «مجموع اعداد دو رقمی مضرب ۶»",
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
    rendered = probe_duration(raw)
    if rendered and rendered > TOTAL + 0.4:
        log(
            f"[warn] رندر {rendered:.1f}s از زمان‌بندی ({TOTAL:.1f}s) بلندتر شد؛ "
            "پویانمایی یک صحنه جا نشده است"
        )
    music = make_music(out_dir / "music.wav", seconds=max(TOTAL, rendered or 0) + 1.0)
    with_audio = mix_audio(raw, clips, music, out_dir / "hesaban1-final-quadratic-delta-with-audio.mp4")

    name = "hesaban1-final-quadratic-delta"
    encode_mp4(with_audio, out_dir / f"{name}.mp4")
    encode_webm(with_audio, out_dir / f"{name}.webm", max_bytes=8 * 1024 * 1024)
    make_vertical(with_audio, out_dir / f"{name}-vertical.mp4")
    poster_at = poster_moment()
    make_poster(with_audio, out_dir / "poster.webp", at=poster_at, width=1280)
    make_poster(out_dir / f"{name}-vertical.mp4", out_dir / "poster-vertical.webp", at=poster_at, width=720)
    write_vtt(out_dir / f"{name}.fa.vtt", clips)
    extract_storyboard(with_audio, out_dir / "storyboard")

    durations = {clip["key"]: clip["duration"] for clip in clips}
    missing = [key for key, value in durations.items() if value <= 0]
    report = {
        "engine": ENGINE,
        "voice": VOICE,
        "voice_label": f"{ENGINE}:{VOICE}",
        "total_seconds": probe_duration(with_audio),
        "planned_seconds": TOTAL,
        "rendered_seconds": rendered,
        "poster_at": poster_at,
        "files": {
            item.name: round(item.stat().st_size / 1024, 1)
            for item in (
                out_dir / "hesaban1-final-quadratic-delta.mp4",
                out_dir / "hesaban1-final-quadratic-delta.webm",
                out_dir / "hesaban1-final-quadratic-delta-vertical.mp4",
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
