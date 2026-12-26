#!/usr/bin/env bash
# ساخت پوشهٔ انتشار سایت برای GitHub Pages / Cloudflare Pages
# فقط فایل‌های عمومی کپی می‌شوند؛ تست‌ها، اسکریپت‌های ساخت ویدیو و ابزارها نه.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist}"
case "$OUT" in
  /*) : ;;
  *) OUT="$ROOT/$OUT" ;;
esac

rm -rf "$OUT"
mkdir -p "$OUT"
cd "$ROOT"

for item in index.html 404.html robots.txt sitemap.xml site.webmanifest favicon.ico CNAME assets vendor lessons media; do
  if [ -e "$item" ]; then
    cp -R "$item" "$OUT"/
  fi
done

# کد TTS وندورشده (Audio8) برای سایت لازم نیست؛ داخل dist/ منتشر نمی‌شود.
rm -rf "$OUT/vendor/Audio8-Persian-TTS"

# سرآیندها و تغییرمسیرهای Cloudflare Pages
cp scripts/cloudflare/_headers "$OUT/_headers"
cp scripts/cloudflare/_redirects "$OUT/_redirects"

echo "[build-site] خروجی: $OUT"
du -sh "$OUT" 2>/dev/null || true
