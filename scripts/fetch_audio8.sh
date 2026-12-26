#!/usr/bin/env bash
# دریافت Audio8-Persian-TTS در vendor/ (کپی از RenderingReal).
# اگر کپیِ وندورشده از قبل در ریپو هست، کاری نمی‌کند.
# منبع بالادست: https://github.com/ard9/Audio8-Persian-TTS
# مرجع قانون: https://github.com/raminsangsefidi89-debug/RenderingReal
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/vendor/Audio8-Persian-TTS"
if [ -d "$DEST/.git" ] || [ -f "$DEST/README.md" ]; then
  echo "audio8 already present"
  exit 0
fi
mkdir -p "$ROOT/vendor"
git clone --depth 1 https://github.com/ard9/Audio8-Persian-TTS "$DEST"
rm -rf "$DEST/.git"
echo "audio8 fetched"
