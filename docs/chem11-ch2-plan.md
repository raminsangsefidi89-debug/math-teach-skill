# شیمی ۲ — پایهٔ یازدهم، فصل ۲: در پی غذای سالم

این فصل یک **درس جامع** است، نه ده درس کوتاه: یک صفحهٔ بلند با یازده بخش، هشت آزمایشگاه
تعاملی و یک ویدیوی بیست‌دقیقه‌ای. ساختار از بخش‌های ۲-۱ تا ۲-۶ کتاب درسی گرفته شده است.

| لایه | مسیر | ابزار ساخت |
|---|---|---|
| صفحهٔ جامع (متن + آزمایشگاه + کوییز) | `lessons/chem11-ch2-jame.html` | دستی، با `assets/jame.js` |
| موتور تعاملی | `assets/jame.js` | `window.JameUI {init, destroy, version}` |
| ویدیوی جامع | `video/lessons/chem11-ch2-jame/` | `python video/lessons/chem11-ch2-jame/build.py` |
| چک خودکار صفحه | `.arena/jame-check.mjs` | jsdom (بدون مرورگر) |

## نقشهٔ یازده بخش

| # | بخش | مبحث کتاب |
|---|---|---|
| ۱ | انرژی، دما، گرما | ۲-۱ |
| ۲ | گرمای ویژه و ظرفیت گرمایی | ۲-۱ |
| ۳ | گرماده و گرماگیر | ۲-۲ |
| ۴ | آنتالپی و نشانهٔ آن | ۲-۲ |
| ۵ | آنتالپی پیوند | ۲-۳ |
| ۶ | گروه‌های عاملی و سوختن | ۲-۳ |
| ۷ | قانون هس | ۲-۴ |
| ۸ | آنتالپی تشکیل | ۲-۴ |
| ۹ | سرعت واکنش | ۲-۵ |
| ۱۰ | آنزیم و کاتالیزگر | ۲-۵ |
| ۱۱ | غذا، پسماند و ردپای کربن | ۲-۶ |

## هشت آزمایشگاه تعاملی

`data-lab` ∈ `calorimetry · energy · bonds · fuel · hess · kinetics · food · carbon`

هر آزمایشگاه یک ورودی/کشویی دارد و خروجی را در `[data-out]` می‌نویسد؛ همهٔ محاسبه‌ها در
مرورگر و بدون شبکه انجام می‌شود. کوییز هشت‌پرسشی با `[data-quiz-score]` نمایش داده می‌شود.

## ویدیو

`video/lessons/chem11-ch2-jame/build.py` یازده فصل و ۸۱ ضرب می‌سازد:

- تصویر: رندر **فریم‌به‌فریم** (۲۴ فریم بر ثانیه) با یازده نوع ویژوال (`kpis`، `bars`، `energy`،
  `heat`، `bonds`، `hess`، `curve`، `particles`، `flow`، `timeline`، `formula`)؛ هر ویژوال
  انیمیشن ورود/حرکت خودش را دارد و صحنه هالهٔ نفس‌کشنده، نوار نور، وینیت و دانهٔ فیلم دارد.
- حلقه‌های کوتاه webm برای صفحه: `--loops-only` سیزده حلقهٔ ۶۴۰×۳۶۰ (ping-pong، بدون صدا،
  مجموعاً ~۲ مگابایت) در `media/jame-loops/` می‌سازد و صفحه با `data-jame-loop` و
  `IntersectionObserver` فقط وقتی دیده شوند پخش می‌کند.
- فونت: وزیرمتن از `vendor/vazirmatn` (woff2 → ttf با brotli)؛ Pillow سندباکس raqm ندارد،
  پس شکل‌دهی فارسی با `arabic_reshaper` + `python-bidi` انجام می‌شود.
- نمادهای یونانی/عملگر (Δ، Σ، °، ·، ↑، ↓) در وزیرمتن نیستند؛ `draw_sci` آن‌ها را با
  DejaVu رسم می‌کند و فرمول‌های لاتین هم چپ‌به‌راست (نه با shaper فارسی) کشیده می‌شوند.
- گویندگی فقط Audio8 (`TTS_ENGINE=audio8`، `TTS_VOICE=voice1`).
- خروجی: `chem11-ch2-jame.mp4`، `.webm`، `.fa.vtt`، `-poster.webp`، `poster.webp`، `timing.json`.

## گام‌های انتشار

```bash
gh workflow run render-lesson-videos.yml -f slug=chem11-ch2-jame -f stage=final -f engine=audio8
python3 scripts/publish_hesaban1_media.py chem11-ch2-jame
node tests/static-check.mjs && node .arena/jame-check.mjs
```
