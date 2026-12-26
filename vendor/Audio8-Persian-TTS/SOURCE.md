# منبع این کپی (Audio8-Persian-TTS)

این پوشه یک **کپی وندورشده** است؛ در زمان ساخت ریپو از RenderingReal گرفته شده
و برای ساخت صدای فارسی در همین ریپو استفاده می‌شود. فایل‌های بالادست دست‌نخورده
مانده‌اند (فقط این فایل `SOURCE.md` به آن‌ها اضافه شده است).

| مورد | مقدار |
| --- | --- |
| ریپوی مرجع (قانون ساخت صدا) | https://github.com/raminsangsefidi89-debug/RenderingReal |
| کامیت مرجع | `1e7d65322df82078edb20cc219ad1b7dbc0ecdf6` (شاخه `main`، ۲۰۲۶-۱۲-۲۶) |
| مسیر در ریپوی مرجع | `vendor/Audio8-Persian-TTS/` |
| ریپوی بالادست مدل | https://github.com/ard9/Audio8-Persian-TTS |
| مدل Hugging Face | `ArminRahimi/Audio8-TTS-Persian` |
| لایسنس | Apache 2.0 (فایل `LICENSE` و `NOTICE` همین پوشه) |

## چه چیزی کپی شد و چه چیزی نشد

- **کپی شد:** کل `vendor/Audio8-Persian-TTS/` از RenderingReal (کد، مستندات،
  نوت‌بوک‌ها، نمونه‌ها و تست‌های بالادست) + آداپتر `video/tts/audio8_engine.py`
  (بر پایه‌ی `render/audio8.py` در RenderingReal) + پیکربندی
  `video/tts/audio8.json` (بر پایه‌ی `config/settings.json` بخش `vocal.settings`)
  + اسکریپت‌های `scripts/fetch_audio8.sh` و `scripts/install_audio8.py`.
- **کپی نشد:** بقیه‌ی RenderingReal (رندرر ریل/استوری، فونت‌ها، عکس‌ها، ویدیوها
  و موسیقی) چون به آموزش ریاضی ربطی ندارد و سایت را سنگین می‌کرد. اگر روزی
  لازم شد، از همان ریپوی مرجع گرفته می‌شود.

## به‌روزرسانی کپی

```bash
bash scripts/fetch_audio8.sh   # فقط وقتی vendor/ نیست؛ وگرنه کاری نمی‌کند
```

برای به‌روزرسانی دستی: پوشه را از RenderingReal دوباره کپی کن، `SOURCE.md`
را نگه دار و کامیت مرجع را در جدول بالا تازه کن. مُهر `vendor/Audio8-Persian-TTS/.installed`
(خروجی `scripts/install_audio8.py`) در git نیست.

## استفاده

```bash
python scripts/install_audio8.py
TTS_ENGINE=audio8 python video/lessons/derivative-tangent/build.py --stage final --out out
```

جزئیات کامل در `docs/audio8-tts.md`.
