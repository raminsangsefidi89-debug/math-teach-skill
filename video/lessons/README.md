# ویدیوهای درس

هر مبحث یک پوشه دارد با `scenes.py` (Manim) و `build.py` (خط تولید: فونت، گویندگی محلی، موسیقی، رندر، کدگذاری).

```bash
# گویندگی محلی: فهرست صداهای فارسی
python -m video.tts.piper_engine voices

# نمونه‌گیری صداها برای انتخاب با گوش
python -m video.tts.piper_engine audition --out out/tts-audition

# استوری‌بورد (فریم از هر صحنه) و سپس رندر نهایی
python video/lessons/derivative-tangent/build.py --stage storyboard --out out
python video/lessons/derivative-tangent/build.py --stage final --out out

# انتخاب صدا با متغیر محیطی
PIPER_VOICE=fa_IR-ganji-medium python video/lessons/derivative-tangent/build.py --stage final --out out
```

خروجی‌ها: `<slug>.mp4`، `<slug>.webm`، `<slug>-vertical.mp4`، `poster.webp`، `poster-vertical.webp` و `<slug>.fa.vtt`.
رندر فقط در GitHub Actions انجام می‌شود (workflow `render-lesson-videos.yml`) و خروجی روی شاخه‌ی `render-artifacts` می‌نشیند.

**صدا:** هیچ API ابری در کار نیست؛ مدل [Piper](https://github.com/OHF-Voice/piper1-gpl) روی همان رانر اجرا می‌شود و صداهای فارسی از مخزن رسمی صداهای Piper دانلود و در `.cache/piper-voices/` کش می‌شوند. صدا را با `PIPER_VOICE` یا متغیر مخزن `PIPER_VOICE` عوض کن.

---

## درس آماده‌شده: «مشتق و خط مماس»

| مورد | مقدار |
| --- | --- |
| اسلاگ | `derivative-tangent` |
| مدت | ۵۸ ثانیه، ۶ صحنه |
| صدا | `fa_IR-gyro-medium` از مدل محلی Piper (روی رانر) |
| خروجی‌ها | روی سایت: `media/derivative-tangent.mp4` + `-poster.webp` + `.fa.vtt` + `derivative-tangent.json`؛ بقیه (`webm`, `-vertical.mp4`, کاور عمودی) فقط در artifact همان اجرا |
| روی سایت | بخش «ویدیوی آموزشی» در `index.html` با پخش‌کنندهٔ خودمان |

نکته‌ها:

- زیرنویس (`vet`) از **متن گویندگی** ساخته می‌شود، نه از عنوان صحنه؛ مدت هر خط از طول فایل صوتی همان خط می‌آید.
- نام صدا باید قالب `<lang>_<REGION>-<name>-<quality>` را داشته باشد (مثل `fa_IR-gyro-medium`)؛ `video/tts/piper_engine.py` نام نامعتبر را رد می‌کند تا ویدیو بی‌صدا منتشر نشود.
- پخش‌کنندهٔ سایت کلید `entry` در فایل manifest (`media/derivative-tangent.json`) را می‌خواند و تنها وقتی `available: true` باشد منبع‌ها را وصل می‌کند.
