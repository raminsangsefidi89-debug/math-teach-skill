# ویدیوی معرفی — خط تولید

ساخت ویدیو در **GitHub Actions** انجام می‌شود، نه روی ماشین محلی: Manim به cairo/pango
و کتابخانه‌های گرافیکی نیاز دارد و رانر هر دو را دارد.

## فایل‌ها

| فایل | نقش |
| --- | --- |
| `scenes.py` | صحنه‌ی ۳۰ ثانیه‌ای Manim: شش بخش پیوسته با یک نقطه‌ی نورانی که بین صحنه‌ها دگردیسی می‌شود |
| `build.py` | ساخت فونت TTF از woff2 ریپو، گویندگی `edge-tts`، موسیقی، ترکیب صدا، MP4/WebM/کاور/نسخه‌ی عمودی و زیرنویس `.vtt` |
| `STAGE` | مرحله‌ی بعدی رندر: `storyboard` (کم‌کیفیت، فقط برای بازبینی فریم‌ها) یا `final` (رندر کامل) |
| `requirements.txt` | نسخه‌های Manim، edge-tts، numpy، fonttools |
| `../../.github/workflows/render-intro.yml` | رندر در رانر و انتشار خروجی روی شاخه‌ی `render-artifacts` |

## چرا ویدیو در ریپو نیست

طبق قانون انتشار `AGENTS.md`، فایل‌های ویدیو فقط در **ریلیز GitHub با تگ `YT`** منتشر
می‌شوند و هنگام انتشار Pages، جریان `publish-pages.yml` آن‌ها را از ریلیز دانلود و در
`/media/` خروجی سایت کپی می‌کند. تا زمانی که ریلیز ساخته نشده،
`media/manifest.json` مقدار `intro.available = false` دارد و صفحه‌ی اصلی فقط کاور را
نشان می‌دهد (بدون هیچ درخواست ۴۰۴).

## گویندگی

`edge-tts` با صدای `fa-IR-DilaraNeural`. اگر سرویس در دسترس نباشد، `build.py` هشدار
می‌دهد و ویدیو بدون گویندگی ساخته می‌شود (`report.json` هم همان را ثبت می‌کند).

## موسیقی

موسیقی متن با numpy در همان `build.py` ساخته می‌شود (پدِ آرام از نُت‌های لا ماژور با
فید ورود و خروج). هیچ فایل صوتی ثالثی استفاده نمی‌شود، پس هیچ مجوز بیرونی لازم نیست.

## اجرای دستی

```bash
python video/intro/build.py --stage storyboard --out out   # فریم‌های بازبینی
python video/intro/build.py --stage final      --out out   # خروجی نهایی
```

پیش‌نیاز محلی: ffmpeg، Manim Community، edge-tts، numpy، fonttools.
