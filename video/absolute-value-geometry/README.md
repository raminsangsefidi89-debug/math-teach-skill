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

گویندگی امروز با مدل محلی Piper ساخته می‌شود (صدای فارسی `fa_IR-gyro-medium`
با `video/tts/piper_engine.py`)؛ اجرای دوباره‌ی رندر در GitHub Actions با
`--piper-voice` یا متغیر محیطی `PIPER_VOICE` قطعه‌های `narration/` را از نو
می‌سازد و مدل صدا روی رانر دانلود و در `.cache/piper-voices/` کش می‌شود. هیچ
سرویس ابری برای صدا لازم نیست. (نسخه‌ی اول ویدیو با موتور تبدیل متن به گفتار
محیط آریانا ساخته شده بود و با Piper جایگزین شد.)

## انتشار: دو خروجی، دو کارکرد

`build.py --stage final` دو فایل می‌سازد:

| مسیر | چه چیزی | چه‌کار می‌شود |
| --- | --- | --- |
| `out/av/absolute-value-geometry.mp4` | ۱۰۸۰p کامل (≈ ۱۹ مگابایت) | بایگانی روی ریلیز `YT` |
| `media/absolute-value-geometry.mp4` | ۷۲۰p فشرده (≈ ۴٫۳ مگابایت، ۳:۳۲) | **commit می‌شود؛ مرورگر از همین پخش می‌کند** |

فشرده‌سازی ۷۲۰p با ffmpeg در همان اجرای `--stage final` انجام می‌شود؛ اگر ffmpeg
در دسترس نبود، اسکریپت هشدار می‌دهد و فایل `media/` ساخته نمی‌شود.

**چرا فایل در `media/` لازم است:** لینک مستقیم دارایی ریلیز
(`github.com/…/releases/download/…`) با `302` به آدرس موقت و سرصفحه‌ی
`Content-Disposition: attachment` تمام می‌شود. مرورگر آن را «دانلود» می‌بیند نه
«ویدیوی قابل پخش»؛ نتیجه‌اش این بود که تگ `<video>` بی‌صدا گیر می‌کرد و پیام
«ویدیو منتشر نشده است» روی صفحه می‌ماند. ریلیز برای بایگانی و دانلود است، پخش
در صفحه از همان `media/` انجام می‌شود. `media/manifest.json` هر دو را نگه
می‌دارد (`mp4` = لینک دانلود، `siteFile` = فایل سایت) و `assets/app.js` برای
پلیر از `siteFile` می‌خواند.

اینجا از قانون «ویدیو commit نمی‌شود» استثنا داریم، چون راه دیگری نبود: منبع
Pages این ریپو شاخه‌ی `main` است و جریان `publish-pages.yml` (که فایل‌های ریلیز
را به `media/` سایت کپی می‌کند) با منبع branch اجرا نمی‌شود.

بازانتشار یک درس:

```bash
python3 video/absolute-value-geometry/build.py --stage check
python3 video/absolute-value-geometry/build.py --stage final
gh release upload YT media/absolute-value-geometry.fa.vtt --clobber
git add media/absolute-value-geometry.mp4 && git commit
```

جریان `Render lesson videos` با `stage=final` و `publish=true` همان کار را در رانر
می‌کند (روی `main`)؛ جریان `Lesson QA in real browser` با Chromium بررسی می‌کند که
انیمیشن و ویدیوی همان فایل واقعاً پخش می‌شوند.

## بررسی‌های انجام‌شده

| چیزی که بررسی شد | چگونه | نتیجه |
| --- | --- | --- |
| ریاضی مراحل | جدول `SCRIPT.md` + بازخوانی `tests/dom-qa.mjs` روی مقادیر پیش‌فرض | هر هفت مرحله درست |
| فریم‌ها و صدا | `--stage check --frames 12` (۲۴ بررسی)؛ مقایسهٔ `duration` هر MP3 با `SCENES[n].dur` | ۲۴/۲۴ درست، بیشترین اختلاف زمان ۰٫۱۶ ثانیه |
| جهت و اتصال حروف در ویدیوی واقعی | استخراج فریم از `t=41s` و `t=262s` و نگاه‌کردن به تصویر | فارسی راست‌به‌چپ و لاتین چپ‌به‌راست، اعداد فرمول لاتین |
| کانتینر ویدیو | `ffprobe` | `h264` + `aac`، `1920×1080@30`، `+faststart`؛ پس از گویندگی Piper (commit ‏ec2eb2e) طول فیلم ۳:۳۲.۵ شد و نسخهٔ `media/` ۷۲۰p است |
| صفحه در مرورگر | `node tests/live-lesson-qa.mjs` (Chromium) | نمودار ساخته می‌شود، انیمیشن جلو می‌رود، ویدیو پخش می‌شود |
| دسترس‌پذیری صفحه | `node tests/dom-qa.mjs` | بدون خطا: برچسب‌ها، نقش‌ها، `aria-value*`، `sr-only` |
| لینک‌های داخلی | `node tests/static-check.mjs` | بدون خطا و بدون هشدار |
| ناوبری SPA | `node tests/spa-navigation.mjs` در CI | ۴ پیکربندی، بدون خطای کنسول |
