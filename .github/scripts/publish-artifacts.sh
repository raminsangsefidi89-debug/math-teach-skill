#!/usr/bin/env bash
# انتشار خروجی‌ها روی شاخه‌ی render-artifacts
# استفاده: publish-artifacts.sh <نام پوشه در شاخه> <پوشه‌ی منبع>
# پیش‌نیاز: متغیرهای GITHUB_TOKEN و GITHUB_REPOSITORY

set -euo pipefail

FOLDER="${1:?نام پوشه لازم است}"
SOURCE="${2:?پوشه‌ی منبع لازم است}"
# مسیر مطلق، چون در ادامه به پوشه‌ی موقت می‌رویم
SOURCE="$(cd "$SOURCE" && pwd)"
REMOTE="https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
BRANCH="render-artifacts"

work="$(mktemp -d)"
cd "$work"
git init -q
git remote add origin "$REMOTE"
git config user.name "arena-bot"
git config user.email "arena-bot@users.noreply.github.com"

if git fetch -q --depth 1 origin "$BRANCH" 2>/dev/null; then
  git checkout -q -B "$BRANCH" FETCH_HEAD
else
  git checkout -q -B "$BRANCH"
fi

mkdir -p "$FOLDER"
find "$FOLDER" -mindepth 1 -delete
cp -R "$SOURCE"/. "$FOLDER"/

if [ ! -f README.md ]; then
  printf '# خروجی‌های خودکار\n\nاین شاخه فقط برای برداشتن خروجی رندر و آزمون‌ها ساخته می‌شود و در سایت منتشر نمی‌شود.\n' > README.md
fi

git add -A
if git commit -q -m "artifacts($FOLDER): ${GITHUB_SHA:-local}" 2>/dev/null; then
  echo "کامیت ساخته شد"
else
  echo "تغییری نبود"
fi

for attempt in 1 2 3 4 5; do
  if git push -q origin "$BRANCH"; then
    echo "انتشار انجام شد (تلاش $attempt)"
    exit 0
  fi
  echo "تلاش $attempt ناموفق؛ همگام‌سازی دوباره…"
  git pull -q --rebase --depth 1 origin "$BRANCH" || true
  sleep 3
done

echo "انتشار روی $BRANCH ناموفق ماند" >&2
exit 1
