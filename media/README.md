# پوشهٔ رسانه

## قانون پخش

ویدیوی هر درس باید **از همین پوشه سرو شود**، چون فایل فقط در ریلیز `YT` باشد کافی
نیست: لینک مستقیم دارایی ریلیز (`github.com/…/releases/download/…`) با `302` به
آدرس موقت و سرصفحهٔ `Content-Disposition: attachment` تمام می‌شود؛ مرورگر آن را
«دانلود» می‌بیند نه «ویدیوی قابل پخش»، تگ `<video>` خطا می‌دهد و پخش‌کننده پیام
«در دسترس نیست» را نشان می‌دهد. (دقیقاً همان چیزی که یک بار سایت را خراب کرد.)

پس برای هر درس دو فایل می‌سازیم:

| مسیر | چه چیزی | commit |
| --- | --- | --- |
| `media/<topic-slug>.mp4` | ۷۲۰p فشرده (`crf 30`) — همان‌که مرورگر پخش می‌کند | بله |
| `out/av/<topic-slug>.mp4` | ۱۰۸۰p کامل — بایگانی روی ریلیز `YT` (`archive` در manifest) | نه |

به‌جز این، ریلیز `YT` جای بایگانی و دانلود است و حجم کل `media/` باید زیر ۱
گیگابایت سایت Pages بماند. کاور (`.webp`) و زیرنویس (`.vtt`) همیشه commit
می‌شوند.

## manifest.json

`manifest.json` وضعیت «موجود بودن» فایل را به پخش‌کننده می‌گوید:

- تا وقتی `available` برابر `false` است، پخش‌کننده فقط کاور را نشان می‌دهد و پیام
  «در دسترس نیست» را می‌گذارد؛ مرورگر هیچ درخواستی برای فایل ویدیو نمی‌فرستد.
- مسیرهای نسبی نسبت به **ریشهٔ سایت** نوشته می‌شوند (`./media/x`)؛ `app.js` همان
  را به ریشهٔ سایت (نه به پوشهٔ `lessons/`) می‌بندد، پس از صفحهٔ درس هم درست کار
  می‌کند. آدرس کامل (`https://…`) دست‌نخورده می‌ماند — یعنی اگر روزی بیرون از
  سایت میزبانی شد، همان آدرس استفاده می‌شود.
- برای هر درس: `mp4` = فایل هم‌ریشه برای پخش، `archive` = لینک ریلیز برای دانلود،
  `siteFile` = همان فایل هم‌ریشه (برای زمانی که منبع Pages به «GitHub Actions»
  عوض شود و فایل از ریلیز به خروجی سایت کپی شود).

## وضعیت فعلی

| کلید | فایل پخش | بایگانی | وضعیت |
| --- | --- | --- | --- |
| `absoluteValueGeometry` | `absolute-value-geometry.mp4` (۴:۴۱، ۷۲۰p، ۵٫۴ مگابایت) | ریلیز `YT` (۱۰۸۰p، ۱۸٫۳ مگابایت) | منتشر شده، پخش از `media/` |
| `intro` | `intro.mp4` + لوپ `hero-loop.*` | — | در ریپو commit شده، بدون ریلیز |

## تازه‌سازی ویدیوی یک درس

```bash
python3 video/absolute-value-geometry/build.py --stage check    # فریم‌های بازبینی
python3 video/absolute-value-geometry/build.py --stage final    # ۱۰۸۰p در out/av + ۷۲۰p در media/
gh release upload YT out/av/absolute-value-geometry.mp4 --clobber   # بایگانی (اختیاری)
git add media/absolute-value-geometry.mp4 media/manifest.json
```

اگر از این محیط به `uploads.github.com` دسترسی نباشد، به‌جای `gh release upload`
جریان `.github/workflows/render-lesson.yml` را با `stage=final` و
`publish=true` اجرا کن؛ همان فایل را در رانر می‌سازد و روی ریلیز `YT` می‌گذارد.

اگر برای commit بزرگ بود، دوباره فشرده‌اش کن — برای ۵ دقیقه ۷۲۰p اسلایدی، ۵ تا ۱۰
مگابایت کافی است:

```bash
ffmpeg -i out/av/absolute-value-geometry.mp4 -vf scale=-2:720 \
  -c:v libx264 -preset slower -crf 32 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -movflags +faststart media/absolute-value-geometry.mp4
```

بعد از هر تغییر، پیش از گفتن «منتشر شد» این سه را اجرا کن (شرح کامل در
`AGENTS.md`):

```bash
node tests/graph-smoke.mjs      # تختهٔ JSXGraph + آدرس ویدیو، روی سرور محلی
node tests/live-lesson-qa.mjs   # همان بررسی در Chromium
```
