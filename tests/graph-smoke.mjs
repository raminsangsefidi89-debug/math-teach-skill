#!/usr/bin/env node
/**
 * دودِ تخته‌ی تعاملی با JSXGraph واقعی روی HTTP (مثل GitHub Pages).
 *
 * چرا این تست لازم است: تست‌های file:// نمی‌توانند بگیرند که یک درس روی سایت
 * زنده نمودار نمی‌سازد. اینجا صفحه را از یک سرور محلی با پیشوند ریپو
 * (همان شکل آدرس Pages: /math-teach-skill/lessons/…) بار می‌کنیم، `app.js` را
 * واقعاً اجرا می‌کنیم و JSXGraph واقعی را از `vendor/` می‌گیریم؛ بعد می‌پرسیم:
 *   ۱) چند تخته ساخته شد و آیا پیام «در حال آماده‌سازی» پنهان شده؟
 *   ۲) چند گره‌ی گراف (خط/مسیر/متن) رسم شده؟
 *   ۳) آیا fetch مانیفست ویدیو به فایل هم‌ریشه بسته شد؟
 *   ۴) چه درخواست‌هایی ۴۰۴ گرفتند؟
 *
 * اجرا:
 *   node tests/graph-smoke.mjs
 *   SMOKE_URL=http://127.0.0.1:8130/math-teach-skill/lessons/absolute-value-geometry.html node tests/graph-smoke.mjs
 */

import { JSDOM, VirtualConsole } from "jsdom";

process.on("unhandledRejection", (reason) => {
  const text = reason && reason.stack ? reason.stack : String(reason);
  console.log("::error title=graph-smoke::unhandledRejection " + text.replace(/\n/g, " ").slice(0, 700));
  console.log(text);
  process.exit(1);
});
import { readFile, readdir } from "node:fs/promises";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");

const BASE = process.env.SMOKE_BASE_URL || "http://127.0.0.1:8130/math-teach-skill/";
/* صفحه‌ها از روی فهرست lessons/ پیدا می‌شوند (نه فهرست دستی)، تا هر درس تازه‌ی
   نموداردار خودکار پوشش بگیرد؛ قالب (_template) رد می‌شود. */
async function lessonPages() {
  const fromArgs = process.argv
    .slice(2)
    .map((a) => (a.startsWith("lessons/") ? a : "lessons/" + a.replace(/^\/math-teach-skill\//, "")));
  if (fromArgs.length) return fromArgs;
  const files = await readdir(resolve(ROOT, "lessons"));
  const out = [];
  for (const file of files) {
    if (!file.endsWith(".html") || file.startsWith("_")) continue;
    const text = await readFile(join(ROOT, "lessons", file), "utf-8");
    if (text.includes("data-graph") || text.includes("data-video-player")) out.push("lessons/" + file);
  }
  return out.sort();
}

const targets = (await lessonPages()).map((rel) => new URL(rel, BASE).href);

const errors = [];
const notes = [];

function bail(msg) {
  console.log("::error title=graph-smoke::" + String(msg).replace(/\n/g, " ").slice(0, 900));
  console.log(String(msg));
  process.exit(1);
}

/* اگر سرور محلی بالا نباشد، نتیجه معنایی ندارد: باید همان چیزی که مرورگر
   می‌گیرد بار شود (css/js/media). پس اول یک برگشتی می‌زنیم. */
async function ensureServer() {
  try {
    const res = await fetch(new URL("index.html", BASE), { method: "GET" });
    if (res.ok) return true;
  } catch (_) {}
  if (process.env.GITHUB_ACTIONS) {
    console.log("::error title=graph-smoke::سرور محلی با پیشوند ریپو بالا نیست: " + BASE);
  }
  console.log(
    [
      "سرور محلی با پیشوند ریپو بالا نیست: " + BASE,
      "",
      "این را در یک پایانه‌ی دیگر اجرا کن (همان شکلی که GitHub Pages آدرس می‌دهد):",
      "  mkdir -p /tmp/site && ln -sfn \"$PWD\" /tmp/site/" + new URL(BASE).pathname.replace(/^\/|\/$/g, ""),
      "  (cd /tmp/site && python3 -m http.server " + new URL(BASE).port + " --bind 127.0.0.1 &)",
      "  node tests/graph-smoke.mjs",
      "",
      "بدون سرور، CSS و app.js بار نمی‌شوند و «تخته ساخته نشد» خطای تست است نه سایت.",
    ].join("\n")
  );
  return false;
}

if (!(await ensureServer())) process.exit(2);

for (const url of targets) {
  let html;
  try {
    html = await fetchHtml(url);
  } catch (error) {
    const msg = `${url} بار نشد: ${error && error.message ? error.message : error}`;
    errors.push(msg);
    if (process.env.GITHUB_ACTIONS) console.log("::error title=graph-smoke::" + msg.slice(0, 400));
    continue;
  }
  const vc = new VirtualConsole();
  const consoleErrors = [];
  vc.on("jsdomError", (e) => {
    // «Not implemented»های خود jsdom (مثل load() روی تگ ویدیو) خطای سایت نیستند
    if (/Not implemented/i.test(e.message)) return;
    consoleErrors.push(`jsdomError: ${e.message}`);
  });
  vc.on("error", (...a) => consoleErrors.push(`console.error: ${a.join(" ")}`));

  const missing = new Set();
  const dom = new JSDOM(html, {
    url,
    contentType: "text/html",
    pretendToBeVisual: true,
    runScripts: "dangerously",
    resources: {
      fetch: async (requestParams, options) => {
        const href = typeof requestParams === "string" ? requestParams : requestParams.url;
        try {
          return await fetch(href, { headers: options?.headers });
        } catch (error) {
          missing.add(new URL(href, url).pathname);
          throw error;
        }
      },
    },
    virtualConsole: vc,
    beforeParse(window) {
      /* jsdom چندگانهٔ SVG را پیاده نکرده؛ JSXGraph برای اندازه‌گیری متن به آن
         نیاز دارد. تخمین ثابت کافی است تا ساخت تخته و مراحل اجرا شود. */
      const proto = window.SVGElement ? window.SVGElement.prototype : null;
      if (proto) {
        proto.getBBox = function () {
          const len = (this.textContent || "").length;
          return { x: 0, y: -10, width: Math.max(12, len * 7), height: 16 };
        };
        proto.getScreenCTM = function () {
          return { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0, inverse: () => this.getScreenCTM() };
        };
      }
      if (!window.matchMedia) {
        window.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
      }
      window.ResizeObserver = window.ResizeObserver || class { observe() {} unobserve() {} disconnect() {} };
      window.HTMLMediaElement.prototype.play = function () {
        return Promise.resolve();
      };
      /* jsdom fetch ندارد؛ همان fetch نود را با آدرس مطلق نسبت به صفحه وصل می‌کنیم
         تا مسیر manifest و پلیر مثل مرورگر واقعی اجرا شود. */
      window.fetch = function (input, init) {
        const href = typeof input === "string" ? input : (input && input.url) || String(input);
        return globalThis.fetch(new URL(href, window.location.href), init).then((res) => {
          return {
            ok: res.ok,
            status: res.status,
            headers: { get: (k) => res.headers.get(k) },
            json: () => res.json(),
            text: () => res.text(),
          };
        });
      };
      window.addEventListener("error", (e) => consoleErrors.push(`window.onerror: ${e.message}`));
    },
  });

  await new Promise((r) => setTimeout(r, 1400));
  const doc = dom.window.document;

  const boards = [...doc.querySelectorAll("[data-graph]")].map((host) => {
    const svg = host.querySelector("svg");
    const loader = host.parentElement.querySelector(".graph-loading");
    return {
      type: host.getAttribute("data-graph-type"),
      svg: !!svg,
      nodes: svg ? svg.querySelectorAll("line,path,circle,polygon,text,rect").length : 0,
      loadingShown: loader ? !loader.hidden && getComputedStyleSafe(loader) !== "none" : null,
    };
  });

  const abs = (u) => (u ? new URL(u, url).href : null);
  const players = [...doc.querySelectorAll("main video")].map((v) => {
    const src =
      v.currentSrc ||
      v.src ||
      (v.querySelector("source[src]") || {}).src ||
      (v.querySelector("source[data-src]") || {}).getAttribute("data-src") ||
      null;
    const noteEl =
      (v.closest(".player") || v.parentElement || doc).querySelector(".player__note");
    return {
      src: abs(src),
      playerBuilt: !!v.closest(".player"),
      noteVisible: noteEl ? !noteEl.hidden : null,
      noteText: noteEl && !noteEl.hidden ? noteEl.textContent.trim().slice(0, 90) : null,
      track: (() => {
        const t = v.querySelector("track");
        return t ? abs(t.getAttribute("src") || t.getAttribute("data-src")) : null;
      })(),
    };
  });

  const label = new URL(url).pathname.split("/").pop();
  notes.push(`--- ${label}`);
  notes.push(`  boards: ${JSON.stringify(boards)}`);
  notes.push(`  players: ${JSON.stringify(players)}`);
  notes.push(`  missing (404/خطای شبکه): ${[...missing].join(", ") || "هیچ"}`);
  notes.push(`  console: ${consoleErrors.slice(0, 4).join(" | ") || "تمیز"}`);

  for (const b of boards) {
    if (!b.svg) errors.push(`${label}: تخته‌ی ${b.type} اصلاً svg نساخت`);
    else if (b.nodes < 8) errors.push(`${label}: تخته‌ی ${b.type} خالی است (${b.nodes} گره)`);
    if (b.loadingShown !== false) errors.push(`${label}: پیام «در حال آماده‌سازی» هنوز روی ${b.type} دیده می‌شود`);
  }

  for (const p of players) {
    if (!p.src) errors.push(`${label}: منبع ویدیو بسته نشد (خالی)`);
    if (p.playerBuilt === false) errors.push(`${label}: پلیر ساخته نشد`);
    if (p.noteVisible === true) errors.push(`${label}: پلیر پیام «در دسترس نیست» نشان می‌دهد: ${p.noteText || ""}`);
    if (p.src) await probeVideoFile(label, p.src);
    if (p.track) checkRow(`  زیرنویس: ${p.track}`);
  }

  if (consoleErrors.length) errors.push(`${label}: ${consoleErrors.length} خطای جاوااسکریپت در اجرا`);
  dom.window.close();
}

/** سرصفحهٔ فایل ویدیو: جعبهٔ ftyp برای mp4 یا EBML برای webm */
function looksLikeVideo(buf) {
  if (!buf || buf.length < 12) return false;
  const box = buf.toString("latin1", 4, 8);
  if (box === "ftyp" || box === "moov" || box === "mdat") return true;
  return buf[0] === 0x1a && buf[1] === 0x45 && buf[2] === 0xdf && buf[3] === 0xa3;
}

/* فایل ویدیو را همان‌طور که مرورگر می‌گیرد بررسی می‌کند: اگر سرور محلی بالا باشد
   از راه HTTP (با نوع و سرصفحه)، وگرنه مستقیم از دیسک. در هر دو حالت باید
   bytes=0..1023 یک جعبهٔ ftyp باشد و نوع رسانه video/* باشد. */
async function probeVideoFile(label, src) {
  if (/^https?:/i.test(src) && !/127\.0\.0\.1|localhost/.test(src)) {
    errors.push(`${label}: آدرس ویدیو بیرون از سایت است (${src}) — لینک ریلیز در <video> پخش نمی‌شود`);
    return;
  }
  try {
    const res = await fetch(src, { method: "GET", headers: { Range: "bytes=0-1023" } });
    const type = res.headers.get("content-type") || "";
    const disp = res.headers.get("content-disposition") || "";
    checkRow(`  ویدیو: ${src} → HTTP ${res.status} ${type}${disp ? " | " + disp : ""}`);
    if (res.status >= 400) errors.push(`${label}: فایل ویدیو ${res.status} می‌دهد`);
    if (type && !/video\//.test(type)) {
      errors.push(`${label}: نوع رسانه ${type} است؛ مرورگر آن را در <video> پخش نمی‌کند`);
    }
    if (/attachment/i.test(disp)) {
      errors.push(`${label}: سرور ویدیو را با Content-Disposition: attachment می‌فرستد`);
    }
    const buf = Buffer.from(await res.arrayBuffer());
    if (!looksLikeVideo(buf)) {
      errors.push(`${label}: ۱۰۲۴ بایت اول ویدیو سرصفحهٔ mp4/webm نیست (${buf.length}B، ${buf.subarray(0, 4).toString("hex")})`);
    }
    return;
  } catch {
    /* سرور محلی نیست → از دیسک */
  }
  const rel = new URL(src).pathname.replace(/^\/math-teach-skill\//, "").replace(/^\//, "");
  try {
    const buf = await readFile(join(ROOT, rel));
    checkRow(`  ویدیو (دیسک): ${rel} → ${(buf.length / 1024 / 1024).toFixed(1)}MB، جعبه=${looksLikeVideo(buf) ? "درست" : "نامشخص"}`);
    if (!looksLikeVideo(buf)) errors.push(`${label}: فایل ویدیو روی دیسک معتبر نیست (${rel})`);
  } catch (error) {
    errors.push(`${label}: فایل ویدیو وجود ندارد (${rel}: ${error.code || error.message})`);
  }
}

/* سناریوی «JSXGraph نیامد»: اگر بارگذاری vendor شکست بخورد، پیام باید صادقانه
   عوض شود و هرگز «در حال آماده‌سازی نمودار…» تا ابد روی صفحه نماند. (این همان
   باگی بود که روی سایت زنده دیدیم؛ guard در loadJsxGraphAssets آن را می‌بندد.) */
async function runBrokenVendorScenario() {
  const pageRel = "lessons/absolute-value-geometry.html";
  const url = new URL(pageRel, BASE).href;
  let html;
  try {
    html = await fetchHtml(url);
  } catch (error) {
    checkRow(`--- vendor شکسته: صفحه پیدا نشد (${error.message}) — رد می‌شود`);
    errors.push(`vendor شکسته: صفحه‌ی ${pageRel} خوانده نشد`);
    return;
  }
  if (!html.includes('data-root="../"')) {
    checkRow('--- vendor شکسته: صفحه data-root="../" ندارد؛ سناریو تغییر کرده');
    errors.push("vendor شکسته: الگوی data-root در صفحه پیدا نشد");
    return;
  }
  const broken = html.replace('data-root="../"', 'data-root="../نبود/"');

  const vc = new VirtualConsole();
  const jsErrors = [];
  vc.on("jsdomError", (e) => {
    if (/Not implemented|Could not load/i.test(e.message)) return;
    jsErrors.push(e.message);
  });
  const dom = new JSDOM(broken, {
    url,
    contentType: "text/html",
    pretendToBeVisual: true,
    runScripts: "dangerously",
    resources: {
      fetch: async (requestParams, options) => {
        const href = typeof requestParams === "string" ? requestParams : requestParams.url;
        return fetch(href, { headers: options?.headers });
      },
    },
    virtualConsole: vc,
    beforeParse(window) {
      if (window.SVGElement) {
        window.SVGElement.prototype.getBBox = function () {
          const len = (this.textContent || "").length;
          return { x: 0, y: -10, width: Math.max(12, len * 7), height: 16 };
        };
      }
      window.ResizeObserver = window.ResizeObserver || class { observe() {} unobserve() {} disconnect() {} };
      window.fetch = (input, init) =>
        globalThis.fetch(new URL(typeof input === "string" ? input : input.url, url), init).then((res) => ({
          ok: res.ok,
          status: res.status,
          headers: { get: (k) => res.headers.get(k) },
          json: () => res.json(),
          text: () => res.text(),
        }));
    },
  });

  // مسیر ۴۰۴ ممکن است چند صد میلی‌ثانیه طول بکشد؛ guard مانع تعلیق ابدی است
  await new Promise((r) => setTimeout(r, 3000));
  const loader = dom.window.document.querySelector(".graph-loading");
  const text = loader ? loader.textContent.trim() : "";
  checkRow(`--- vendor شکسته → پیام تخته: «${text}»`);
  if (!loader) {
    errors.push("vendor شکسته: پیام «در حال آماده‌سازی» را پیدا نکردیم");
  } else if (/در حال آماده‌سازی/.test(text)) {
    errors.push("vendor شکسته: تخته روی «در حال آماده‌سازی نمودار…» گیر کرده (باید پیام خطا بیاید)");
  }
  if (jsErrors.length) checkRow(`  خطای اجرا: ${jsErrors.slice(0, 2).join(" | ")}`);
  dom.window.close();
}

await runBrokenVendorScenario();

function checkRow(text) {
  notes.push(text);
}

function getComputedStyleSafe(el) {
  const d = el.ownerDocument;
  try {
    return d.defaultView.getComputedStyle(el).display;
  } catch {
    return el.style.display || "block";
  }
}

async function fetchHtml(url) {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.text();
  } catch (error) {
    // سرور محلی بالا نیست؛ از روی دیسک بخوان تا تست بی‌شبکه هم کار کند
    const rel = new URL(url).pathname.replace(/^\/math-teach-skill\//, "");
    return await readFile(join(ROOT, rel), "utf-8");
  }
}

console.log(notes.join("\n"));
const errs = [...new Set(errors)];
if (errs.length) {
  console.log(`\n✗ ${errs.length} خطا:`);
  for (const e of errs) {
    console.log("  " + e);
    // در CI لاگ از بیرون خوانده نمی‌شود؛ annotation جای خواندنی است
    if (process.env.GITHUB_ACTIONS) {
      console.log("::error title=graph-smoke::" + e.replace(/\n/g, " ").slice(0, 400));
    }
  }
  process.exit(1);
}
console.log("\n✓ تخته‌ها ساخته شدند، پیام بارگذاری پنهان شد و ویدیو به فایل هم‌ریشه بسته شد.");
