# گویندگی فارسی با Audio8 (از RenderingReal)

Audio8-Persian-TTS «ساخت صدای» ریپوی
[RenderingReal](https://github.com/raminsangsefidi89-debug/RenderingReal)
است. کد آن در این ریپو کپی شده تا همان مدل و همان منطق ساخت صدا در ویدیوهای
درس‌ها هم استفاده شود. مدل روی همین ماشین اجرا می‌شود و هیچ API ابری در کار
نیست.

## اجزا

| مسیر | نقش |
| --- | --- |
| `vendor/Audio8-Persian-TTS/` | کپی وندورشده‌ی کد بالادست (Apache 2.0). جزئیات منبع در `SOURCE.md` همان پوشه |
| `video/tts/audio8_engine.py` | آداپتر: یک خط متن → یک WAV؛ شکستن متن بلند در مرز پاراگراف و چسباندن تکه‌ها |
| `video/tts/audio8.json` | تنظیمات مدل: `ArminRahimi/Audio8-TTS-Persian`، زبان `fa`، دما `0.8`، بذر `1234` |
| `video/tts/speak.py` | درگاه مشترک؛ موتور `audio8` را با `TTS_ENGINE=audio8` انتخاب می‌کند |
| `scripts/fetch_audio8.sh` | اگر `vendor/Audio8-Persian-TTS` نبود، از `ard9/Audio8-Persian-TTS` می‌گیرد |
| `scripts/install_audio8.py` | یک بار `requirements.txt` بالادست را نصب و مُهر `.installed` می‌زند |

## نصب (یک بار)

```bash
bash scripts/fetch_audio8.sh        # فقط اگر vendor/ کامل نیست
python scripts/install_audio8.py    # torch، transformers و وابستگی‌های Audio8
```

وزن‌های مدل در اولین اجرا از Hugging Face دانلود و در `.cache/hf-audio8/`
ذخیره می‌شوند (زیر `.cache/` و در git نیست).

## استفاده

```bash
# تک‌جمله برای آزمایش
python -m video.tts.audio8_engine --text "سلام، این یک آزمایش است." --output out/test.wav

# ساخت ویدیوی درس با Audio8 به‌جای Chatterbox
TTS_ENGINE=audio8 python video/lessons/derivative-tangent/build.py --stage final --out out
```

پیش‌فرض ریپو از این پس **فقط Audio8** است (`TTS_ENGINE=audio8`، `TTS_VOICE=voice1`)؛ chatterbox از پروژه حذف شد. Audio8 فعال می‌شود
که `TTS_ENGINE=audio8` بگذاری.

## نکته‌ها

- **صدای نام‌دار ندارد.** Audio8 با `TTS_VOICE` انتخاب نمی‌شود. اگر `TTS_VOICE`
  مسیر یک فایل صوتی موجود باشد، به‌عنوان کلیپ مرجع برای شبیه‌سازی صدا استفاده
  می‌شود؛ در این حالت `reference_text` در `video/tts/audio8.json` باید متن دقیق
  همان کلیپ باشد.
- **برچسب احساس** مثل `[خندیدن]` بدون تغییر به مدل داده می‌شود.
- **سایت استاتیک:** پوشه‌ی `vendor/Audio8-Persian-TTS` در `dist/` منتشر نمی‌شود
  (`scripts/build-site.sh` آن را حذف می‌کند).
- **مجوز:** کد بالادست Apache 2.0 است. ریپوی RenderingReal خودش فایل LICENSE
  ندارد؛ کپی ما از خود کد بالادست و فایل‌های `LICENSE`/`NOTICE` آن همراه است.
- **تست نشده روی CI:** اجرای واقعی مدل به دانلود وزن‌ها از Hugging Face و
  torch نیاز دارد؛ قبل از استفاده در ویدیو یک بار با `audio8_engine` تست کنید.
