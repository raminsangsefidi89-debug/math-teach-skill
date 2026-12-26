#!/usr/bin/env bash
# انتشار خروجی‌ها روی شاخه‌ی render-artifacts
# استفاده: publish-artifacts.sh <نام پوشه در شاخه> <پوشه‌ی منبع>
# پیش‌نیاز: متغیرهای GITHUB_TOKEN و GITHUB_REPOSITORY
#
# نکته‌ی مهم: پیش از هر تلاش، شاخه دوباره با نوکِ فعلی origin همگام می‌شود و بعد
# فقط پوشه‌ی خودمان جای‌گذاری می‌شود. این‌طور اگر چند workflow هم‌زمان منتشر کنند،
# کامیتِ ما پوشه‌های دیگران را پاک نمی‌کند (مشکل rebase روی نسخه‌ی قدیمی).

set -euo pipefail

FOLDER="${1:?نام پوشه لازم است}"
SOURCE="${2:?پوشه‌ی منبع لازم است}"
SOURCE="$(cd "$SOURCE" && pwd)"
REMOTE="https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
BRANCH="render-artifacts"

if [ -z "$(find "$SOURCE" -type f -print -quit)" ]; then
  echo "پوشه‌ی منبع خالی است؛ چیزی منتشر نشد و آرتیفکت‌های قبلی دست‌نخورده ماندند" >&2
  exit 0
fi

work="$(mktemp -d)"
stage="$(mktemp -d)"
cp -R "$SOURCE"/. "$stage"/

cd "$work"
git init -q
git remote add origin "$REMOTE"
git config user.name "arena-bot"
git config user.email "arena-bot@users.noreply.github.com"

sync_branch() {
  if git fetch -q --depth 1 origin "$BRANCH" 2>/dev/null; then
    git checkout -q -B "$BRANCH" FETCH_HEAD
    git reset -q --hard FETCH_HEAD
  else
    git checkout -q -B "$BRANCH"
  fi
  rm -rf "$FOLDER"
  mkdir -p "$FOLDER"
  cp -R "$stage"/. "$FOLDER"/
  if [ ! -f README.md ]; then
    printf '# خروجی‌های خودکار\n\nاین شاخه فقط برای برداشتن خروجی رندر و آزمون‌ها ساخته می‌شود و در سایت منتشر نمی‌شود.\n' > README.md
  fi
  git add -A
}

sync_branch

if git commit -q -m "artifacts($FOLDER): ${GITHUB_SHA:-local}" 2>/dev/null; then
  echo "کامیت ساخته شد"
else
  echo "تغییری نبود"
  exit 0
fi

for attempt in 1 2 3 4 5; do
  if git push -q origin "$BRANCH"; then
    echo "انتشار انجام شد (تلاش $attempt)"
    exit 0
  fi
  echo "تلاش $attempt ناموفق؛ همگام‌سازی دوباره…"
  sleep 3
  sync_branch
  git commit -q -m "artifacts($FOLDER): ${GITHUB_SHA:-local} (retry $attempt)" || true
done

echo "انتشار روی $BRANCH ناموفق ماند" >&2
exit 1
