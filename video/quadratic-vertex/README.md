# ویدیوی «معادله درجه دوم و رأس سهمی» — خط تولید Manim

ساخت این ویدیو با **Manim Community اجباری** است (قانون `AGENTS.md` بخش ۳)؛
صحنه‌ها در `scenes.py` نوشته و با Manim رندر می‌شوند و Pillow جایگزین Manim نیست.

| فایل | نقش |
| --- | --- |
| `SCRIPT.md` | فیلم‌نامه‌ی ۹ صحنه، متن گویندگی و بررسی درستی ریاضی |
| `scenes.py` | ۹ کلاس Manim (یک صحنه برای هر بخش فیلم‌نامه)؛ متن فارسی با وزیرمتن، فرمول با `MathTex` |
| `build.py` | ساخت فونت TTF، رندر Manim، گویندگی `edge-tts`، چسباندن قطعه‌ها، کاور و زیرنویس با ffmpeg |
| `requirements.txt` | نسخه‌های پایتون (مثل `video/intro/`) |
| `STAGE` | مرحله‌ی پیش‌فرض رندر (`storyboard`؛ بعد از تأیید فریم‌ها `final`) |
| `fonts/` | TTFهای ساخته‌شده از `vendor/vazirmatn` (تولیدی، commit نمی‌شود) |

## اجرا

```bash
python video/quadratic-vertex/build.py --stage storyboard --out out   # پیش‌نمایش کم‌کیفیت + فریم هر صحنه
python video/quadratic-vertex/build.py --stage final      --out out   # خروجی نهایی 1080p با گویندگی و زیرنویس
```

پیش‌نیاز سیستمی: ffmpeg، cairo/pango و LaTeX (برای `MathTex`) — در GitHub
Actions جریان `Render quadratic vertex video` نصب می‌شوند و همان دستور را اجرا می‌کند.

## ترتیب کار

۱) فیلم‌نامه و درستی ریاضی (در `SCRIPT.md`) ← ۲) رندر storyboard و بازبینی
فریم‌ها ← ۳) فقط بعد از تأیید، رندر `final`. خروجی نهایی commit نمی‌شود و
در ریلیز `YT` با نام `quadratic-vertex.mp4` منتشر خواهد شد.
