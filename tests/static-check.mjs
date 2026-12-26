#!/usr/bin/env node
/**
 * بررسی ایستای سایت: مسیرهای نسبی، نبود درخواست خارجی، و سلامت ارجاع‌ها.
 *
 * ۱) هر src/href که در صفحه‌ها هست باید روی دیسک پیدا شود (بدون ۴۰۴).
 * ۲) هیچ ارجاع بیرونی مجاز نیست؛ نه http/https و نه پروتکل‌نسبی //
 * ۳) صفحه‌های بدون نمودار نباید JSXGraph بارگذاری کنند و صفحه‌های نموداردار
 *    نباید تگ دستی JSXGraph داشته باشند.
 * ۴) index.html نباید بخش [data-graph] داشته باشد (قالب درس استثنا است).
 *
 * اجرا: node tests/static-check.mjs [پایگاه سرور، مثلاً http://127.0.0.1:8000]
 * اگر پایه داده شود، فایل‌های رسانه‌ای (ویدیو/زیرنویس) با درخواست HTTP بررسی می‌شوند.
 */

import { readFileSync, existsSync, statSync, readdirSync } from "node:fs";
import { dirname, resolve, relative } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const base = process.argv[2] || "";

const pages = ["index.html", "lessons/_template.html"]
  .concat(readdirSync(resolve(ROOT, "lessons")).filter((f) => f.endsWith(".html") && !f.startsWith("_")).map((f) => "lessons/" + f));

let errors = 0;
let warnings = 0;
const fail = (msg) => {
  errors += 1;
  console.log("خطا: " + msg);
};
const warn = (msg) => {
  warnings += 1;
  console.log("هشدار: " + msg);
};

// درس‌های اعلام‌شده در lessons.js
const lessonsSrc = readFileSync(resolve(ROOT, "assets/lessons.js"), "utf8");
const declared = [...lessonsSrc.matchAll(/file:\s*"([^"]+)"/g)].map((m) => m[1]);
for (const f of declared) {
  if (!existsSync(resolve(ROOT, f))) fail(`مدخل lessons.js به فایل نبودنی اشاره می‌کند: ${f}`);
}

const external = /(src|href)="(https?:)?\/\/[^"]+"/g;

for (const page of pages) {
  const file = resolve(ROOT, page);
  if (!existsSync(file)) {
    fail(`صفحه نبود: ${page}`);
    continue;
  }
  const html = readFileSync(file, "utf8");

  if (external.test(html)) {
    html.replace(external, (m) => {
      fail(`${page}: ارجاع بیرونی ممنوع → ${m}`);
      return m;
    });
  }
  external.lastIndex = 0;

  const hasGraph = /\sdata-graph[\s>]/.test(html);
  if (/vendor\/jsxgraph/i.test(html) && !/assets\/app\.js/.test(html)) {
    fail(`${page}: فراخوانی دستی JSXGraph؛ بارگذاری باید از app.js باشد`);
  }
  if (page === "index.html" && hasGraph) {
    fail(`${page}: نباید بخش [data-graph] داشته باشد`);
  }
  if (/<style[\s>]/i.test(html)) fail(`${page}: تگ style ممنوع است (CSS فقط در assets/styles.css)`);

  const refs = [...html.matchAll(/(?:src|href|poster|data-src)="([^"]+)"/g)]
    .map((m) => m[1])
    .filter((u) => !/^(#|mailto:|tel:|javascript:)/.test(u) && !/^https?:/i.test(u));

  for (const raw of refs) {
    const clean = raw.split("#")[0].split("?")[0];
    if (!clean) continue;
    const target = resolve(dirname(file), clean);
    if (!existsSync(target)) {
      if (/\.(mp4|webm|webp|vtt)$/i.test(clean)) {
        warn(`${page}: فایل رسانه هنوز ساخته/منتشر نشده → ${relative(ROOT, target)}`);
      } else {
        fail(`${page}: مسیر شکسته → ${clean}`);
      }
    } else if (statSync(target).isDirectory()) {
      fail(`${page}: مسیر به پوشه می‌رسد → ${clean}`);
    }
    if (base) {
      try {
        const url = new URL("/" + relative(ROOT, target).split("\\").join("/"), base);
        const res = await fetch(url, { method: "HEAD" });
        if (!res.ok) fail(`${page}: پاسخ ${res.status} برای ${url.pathname}`);
      } catch (e) {
        warn(`درخواست ${base} ممکن نشد: ${e.message}`);
      }
    }
  }
}

// CSS: کلاس‌های استفاده‌شده در صفحه‌ی جدید باید تعریف شده باشند
const css = readFileSync(resolve(ROOT, "assets/styles.css"), "utf8");
const lessonPage = existsSync(resolve(ROOT, "lessons/absolute-value-geometry.html"))
  ? readFileSync(resolve(ROOT, "lessons/absolute-value-geometry.html"), "utf8")
  : "";
const usedClasses = new Set();
for (const m of lessonPage.matchAll(/class="([^"]+)"/g)) {
  m[1].split(/\s+/).forEach((c) => c && usedClasses.add(c));
}
// کلاس‌های ساختاری که استایل مستقیم ندارند (اندازه‌ی ویدیو را .player__video می‌دهد
// که هنگام راه‌اندازی پخش‌کننده به همان تگ video افزوده می‌شود).
const HOOKS = new Set(["lesson-page", "lesson-video__media"]);
const missing = [...usedClasses].filter((c) => !HOOKS.has(c) && !css.includes("." + c));
for (const c of missing) warn(`کلاس ${c} در CSS پیدا نشد`);

// جریان‌های GitHub Actions: کلید تکراری در یک نگاشت یعنی فایل نامعتبر، و آن
// جریان بی‌سروصدا «۰ شغل / شکست» می‌شود. (یک بار continue-on-error دوباره
// نوشته شد و هیچ آزمون مرورگری اجرا نمی‌شد، بدون هیچ پیامی.)
const wfDir = resolve(ROOT, ".github/workflows");
if (existsSync(wfDir)) {
  for (const wf of readdirSync(wfDir).filter((n) => n.endsWith(".yml") || n.endsWith(".yaml"))) {
    const lines = readFileSync(resolve(wfDir, wf), "utf8").split("\n");
    const frames = []; // پشتهٔ نگاشت‌ها: { indent, keys: Map<key, line> }
    let skipIndent = -1; // کلیدِ block scalar (run: |) که بدنه‌اش متن خام است

    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i];
      if (!raw.trim() || raw.trim().startsWith("#")) continue;
      const indent = raw.match(/^ */)[0].length;

      if (skipIndent >= 0) {
        if (indent > skipIndent) continue; // هنوز داخل بدنهٔ متن خام
        skipIndent = -1; // خطِ کم‌فرورفت‌تر، block را بست
      }

      let body = raw.trim();
      let effective = indent;

      if (body.startsWith("-")) {
        // عضو فهرست: نگاشتِ تازه است و عضو قبلیِ همان فهرست بسته می‌شود
        const dashLen = /^[-\s]*/.exec(body)[0].length;
        effective = indent + dashLen;
        while (frames.length && frames[frames.length - 1].indent >= effective) frames.pop();
        frames.push({ indent: effective, keys: new Map() });
        body = body.slice(dashLen);
        if (!body) continue;
      }

      const m = /^([^:\s][^:]*):(.*)$/.exec(body);
      if (!m) continue;
      const key = m[1].trim();
      const value = m[2];

      if (/^\s*[|>][-+\d]*\s*$/.test(value)) {
        skipIndent = effective; // بدنهٔ این کلید کلیدِ YAML نیست
        continue;
      }
      if (key === "on") continue; // در YAML واقعی true می‌شود؛ بی‌خیال

      while (frames.length && frames[frames.length - 1].indent > effective) frames.pop();
      if (!frames.length || frames[frames.length - 1].indent < effective) {
        frames.push({ indent: effective, keys: new Map() });
      }
      const frame = frames[frames.length - 1];
      if (frame.keys.has(key)) {
        fail(
          wf + ": کلید «" + key + "» در خط " + (i + 1) + " تکراری است (بار اول خط " +
            frame.keys.get(key) + ") — فایل جریان نامعتبر است و هیچ شغلی اجرا نمی‌شود"
        );
        continue;
      }
      frame.keys.set(key, i + 1);
    }
  }
}

/* ---------- سازگاری media/manifest.json با فایل‌های واقعی ----------
   ویدیوی این درس یک بار باز‌ساخته شد (گویندگی تازه: ۴:۴۱ → ۳:۳۲) و اعلام‌ها
   جا ماندند. پس پیش از هر چیز: فایلی که manifest معرفی می‌کند باید وجود داشته
   باشد، طول و اندازهٔ اعلامی با سرصفحهٔ همان فایل بخواند، و دو منبع یک ویدیو
   (webm و mp4) یک فیلم باشند، نه یک نسخهٔ کهنه در کنار نسخهٔ تازه. */
const manifestPath = resolve(ROOT, "media/manifest.json");
if (existsSync(manifestPath)) {
  const { probeMedia, parseClock, MB } = await import("./media-info.mjs");
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
  } catch (err) {
    fail("media/manifest.json JSON نیست: " + String(err.message).slice(0, 120));
  }

  const walkEntries = (node, pathName) => {
    if (!node || typeof node !== "object") return;
    const files = {};
    for (const kind of ["webm", "mp4", "vtt", "poster", "siteFile", "verticalPoster", "hero"]) {
      const value = node[kind];
      if (kind === "hero") {
        walkEntries(value, pathName + ".hero");
        continue;
      }
      if (typeof value !== "string" || !value) continue;
      if (/^https?:/i.test(value)) {
        if (kind === "mp4" || kind === "webm") {
          fail(pathName + "." + kind + " آدرس بیرونی دارد (" + value.slice(0, 70) + ") — پخش باید از فایل هم‌ریشهٔ media/ باشد، نه لینک ریلیز");
        }
        continue;
      }
      const rel = value.replace(/^\.?\//, "");
      const abs = resolve(ROOT, rel);
      if (!existsSync(abs)) {
        fail(pathName + "." + kind + " فایلش روی دیسک نیست: " + rel);
        continue;
      }
      files[kind] = abs;
    }

    const probed = {};
    for (const kind of ["webm", "mp4"]) {
      if (!files[kind]) continue;
      const r = { ...(probeCache.get(files[kind]) || {}) };
      probed[kind] = r;
    }

    const claim = node.duration ? parseClock(node.duration) : null;
    for (const kind of ["webm", "mp4"]) {
      const r = probed[kind];
      if (!r || !r.bytes) continue;
      if (r.seconds === null) {
        warn(pathName + "." + kind + ": طول فایل از سرصفحهٔ " + r.kind + " خوانده نشد (کانتینر غیرمعمول؟)");
        continue;
      }
      if (claim !== null && Math.abs(r.seconds - claim) > 3) {
        fail(pathName + ": duration اعلامی «" + node.duration + "» (" + claim + "s) با " + kind + " واقعی (" + r.seconds.toFixed(1) + "s) نمی‌خواند — متن درس و README هم همین عدد را تکرار می‌کنند");
      }
    }
    if (probed.webm && probed.mp4 && probed.webm.seconds !== null && probed.mp4.seconds !== null) {
      const diff = Math.abs(probed.webm.seconds - probed.mp4.seconds);
      if (diff > 1.5) {
        fail(pathName + ": دو منبع یک ویدیو یکی نیستند (webm " + probed.webm.seconds.toFixed(1) + "s، mp4 " + probed.mp4.seconds.toFixed(1) + "s)");
      }
    }

    if (typeof node.size === "string") {
      for (const mm of node.size.matchAll(/([\d.]+)\s*MB[^)]*\((mp4|webm)\)/gi)) {
        const claimed = Number(mm[1]);
        const kind = mm[2].toLowerCase();
        const r = probed[kind];
        if (!r || !r.bytes) continue;
        const actual = r.bytes / MB;
        if (Math.abs(actual - claimed) > Math.max(0.4, actual * 0.2)) {
          fail(pathName + ": size اعلامی برای " + kind + " «" + claimed + "MB» است ولی فایل " + actual.toFixed(1) + "MB است");
        }
      }
    }
  };

  const probeCache = new Map();
  for (const rel of ["media/absolute-value-geometry.mp4", "media/absolute-value-geometry.webm", "media/derivative-tangent.mp4", "media/derivative-tangent.webm", "media/hero-loop.mp4", "media/hero-loop.webm", "media/intro.mp4"]) {
    const abs = resolve(ROOT, rel);
    if (existsSync(abs)) probeCache.set(abs, await probeMedia(abs));
  }
  // هر فایل دیگری که manifest معرفی می‌کند هم سنجیده شود
  for (const [key, entry] of Object.entries(manifest)) {
    if (!entry || typeof entry !== "object") continue;
    for (const kind of ["webm", "mp4", "siteFile", "hero"]) {
      const v = entry[kind];
      if (typeof v !== "string" || /^https?:/i.test(v)) continue;
      const abs = resolve(ROOT, v.replace(/^\.?\//, ""));
      if (existsSync(abs) && !probeCache.has(abs)) probeCache.set(abs, await probeMedia(abs));
    }
  }
  for (const [key, entry] of Object.entries(manifest)) {
    if (!entry || typeof entry !== "object") continue;
    walkEntries(entry, "manifest." + key);
  }
}

console.log(`\nبررسی پایان یافت: ${errors} خطا، ${warnings} هشدار`);
process.exit(errors ? 1 : 0);
