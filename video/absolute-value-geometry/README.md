# ویدیوی «روش هندسی حل معادله‌های قدر مطلق» — خط تولید

یک فایل ویدیو برای کل مبحث، با گویندگی فارسی، زیرنویس فارسی و انیمیشن‌های
ساخته‌شده با همان رنگ‌ها و فونت سایت (وزیرمتن). خروجی: `1920×1080`، H.264 + AAC،
با `+faststart`، به‌همراه تصویر کاور `.webp` و زیرنویس `.vtt`.

## چرا Pillow به‌جای Manim؟

قانون `AGENTS.md` Manim را پیشنهاد می‌کند، اما Manim روی cairo/pango و TeX می‌نشیند
و در ماشین محلی این جلسه نصب نبود. `build.py` همان کار را با Pillow + numpy + ffmpeg
انجام می‌دهد: پیش‌نیازها فقط از PyPI می‌آیند، رندر قابل بازتولید است و فریم‌ها مستقیم
به ffmpeg لوله می‌شوند (فایل میانی روی دیسک نوشته نمی‌شود).

متن فارسی با `arabic-reshaper` + `python-bidi` شکل‌دهی می‌شود (اتصال حروف و جهت)، چون
Pillow بدون raqm/HarfBuzz متن RTL را درست رسم نمی‌کند. فرمول‌ها جدا و چپ‌به‌راست با
ارقام لاتین نوشته می‌شوند، دقیقاً مثل قرارداد صفحه‌های درس.

## فایل‌ها

| فایل | نقش |
| --- | --- |
| `SCRIPT.md` | فیلم‌نامه، جدول صحنه‌ها و بررسی درستی ریاضی |
| `build.py` | زمان‌بندی، رندر، صدای مستر، زیرنویس، کاور |
| `narration/scene-NN.mp3` | قطعه‌های گویندگی فارسی (ورودی خط ساخت) |
| `requirements.txt` | نسخه‌های پایتون |
| `fonts/` | TTFهای ساخته‌شده از `vendor/vazirmatn` (تولیدی، commit نمی‌شود) |

## اجرا

```bash
python video/absolute-value-geometry/build.py --stage storyboard --out out   # فریم‌های بازبینی
python video/absolute-value-geometry/build.py --stage check --frames 12 --out out
python video/absolute-value-geometry/build.py --stage final --out out        # خروجی نهایی
```

جریان `.github/workflows/render-lesson.yml` همان دستورات را در رانر اجرا می‌کند و
خروجی را روی شاخه‌ی `render-artifacts` می‌گذارد.

## گویندگی

`AGENTS.md` صدای `edge-tts` را پیشنهاد کرده بود، اما سرویس‌های بیرونی (از جمله
`shenasa.ai` و سرویس‌های آریانا/مایکروسافت) از این محیط در دسترس نبودند؛ صدای
نریشن با موتور تبدیل متن به گفتار فارسی همین محیط ساخته شد و کاربر خود صدا را انتخاب
کرد. فایل‌های MP3 در `narration/` ذخیره شده‌اند تا رندر دوباره، همان صدا را بدهد.

## انتشار

طبق قانون انتشار، ویدیو commit نمی‌شود. فایل نهایی با نام
`absolute-value-geometry.mp4` در ریلیز GitHub با تگ `YT` منتشر شده است و کلید
`absoluteValueGeometry` در `media/manifest.json` مقدار `available: true` دارد.

انتخاب آدرس پخش: Pages این ریپو از شاخه‌ی `main` ساخته می‌شود و فایل‌های
ریلیز به‌طور خودکار داخل `media/` سایت کپی نمی‌شوند (این کار جریان
`publish-pages.yml` است، که فقط با منبع Pages = «GitHub Actions» اجرا می‌شود).
پس فعلاً `mp4` در manifest همان آدرس دارایی ریلیز است تا ویدیو بدون تغییر
تنظیمات ریپو پخش شود. اگر بعداً منبع Pages به Actions عوض شد، کافی است در
manifest همان `siteFile` (یعنی `./media/absolute-value-geometry.mp4`) را جای
`mp4` بگذارید.

بازانتشار: جریان `Render lesson videos` را با ورودی‌های `stage=final` و
`publish=true` اجرا کنید؛ فایل را در ریلیز `YT` جایگزین می‌کند.
