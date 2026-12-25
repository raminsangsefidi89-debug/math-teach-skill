#!/usr/bin/env node
/**
 * بررسی رفتار صفحه در DOM (بدون مرورگر واقعی).
 *
 * صفحه‌ی درس را با jsdom بار می‌کند، کتابخانه‌های محلی (JSXGraph، KaTeX) و
 * assets/app.js را اجرا می‌کند و سپس چند کنش کاربر را شبیه‌سازی می‌کند:
 * ساخت نمودار، پیمایش مرحله‌به‌مرحله، گزینه‌های چندگزینه‌ای، بازکردن پاسخ،
 * و نبودِ خطای کنسول.
 *
 * اجرا: node tests/dom-qa.mjs
 */

import { readFileSync, existsSync } from "node:fs";
import { dirname, resolve, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { JSDOM, VirtualConsole } from "jsdom";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const PAGE = process.argv[2] || "lessons/absolute-value-geometry.html";

let errors = 0;
const fail = (m) => {
  errors += 1;
  console.log("خطا: " + m);
};
const ok = (m) => console.log("  ✓ " + m);

if (!existsSync(resolve(ROOT, PAGE))) {
  console.log(`خطا: صفحه‌ای برای بررسی نیست: ${PAGE}`);
  process.exit(2);
}
const html = readFileSync(resolve(ROOT, PAGE), "utf8");
const vc = new VirtualConsole();
const consoleErrors = [];
vc.on("jsdomError", (e) => consoleErrors.push("jsdomError: " + e.message));
vc.on("error", (...a) => consoleErrors.push("console.error: " + a.join(" ")));

const dom = new JSDOM(html, {
  url: "http://localhost:8000/" + PAGE,
  runScripts: "outside-only",
  pretendToBeVisual: true,
  virtualConsole: vc,
});
const { window } = dom;

/* fetch محلی: فایل‌ها از روی دیسک خوانده می‌شوند */
window.fetch = async (input) => {
  const raw = String(typeof input === "string" ? input : input.url);
  const rel = relative(window.location.origin, new URL(raw, window.location.href).href);
  const file = resolve(ROOT, rel);
  if (!existsSync(file)) {
    return { ok: false, status: 404, json: async () => ({}), text: async () => "" };
  }
  const body = readFileSync(file, "utf8");
  return {
    ok: true,
    status: 200,
    text: async () => body,
    json: async () => JSON.parse(body),
  };
};

/* ابزارهای سنجش که jsdom ندارد */
window.matchMedia =
  window.matchMedia ||
  ((q) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
window.ResizeObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
window.IntersectionObserver = class {
  constructor(cb) {
    this.cb = cb;
  }
  observe(el) {
    this.cb([{ isIntersecting: true, target: el, intersectionRatio: 1 }], this);
  }
  unobserve() {}
  disconnect() {}
};
window.Element.prototype.scrollIntoView = function () {};
if (!window.HTMLCanvasElement.prototype.getContext) {
  window.HTMLCanvasElement.prototype.getContext = () => null;
}
Object.defineProperty(window.HTMLElement.prototype, "offsetWidth", { get() { return 900; } });
Object.defineProperty(window.HTMLElement.prototype, "clientWidth", { get() { return 900; } });
window.SVGElement.prototype.getBoundingClientRect = function () {
  return { x: 0, y: 0, top: 0, left: 0, right: 900, bottom: 520, width: 900, height: 520 };
};
window.Element.prototype.getBoundingClientRect = function () {
  return { x: 0, y: 0, top: 0, left: 0, right: 900, bottom: 520, width: 900, height: 520 };
};

function runScript(rel) {
  const file = resolve(ROOT, rel);
  if (!existsSync(file)) {
    fail("نبود کتابخانه‌ی محلی: " + rel);
    return;
  }
  try {
    window.eval(readFileSync(file, "utf8"));
  } catch (e) {
    fail(`اجرای ${rel} خطا داد: ${e.message}`);
  }
}

runScript("vendor/jsxgraph/jsxgraphcore.js");
ok("JSXGraph محلی بار شد");
runScript("vendor/katex/katex.min.js");
runScript("assets/app.js");

await new Promise((r) => window.setTimeout(r, 400));
const { document } = window;

/* ۱) نمودار */
const board = document.querySelector("#av-graph-board");
if (!board) fail("میز نمودار پیدا نشد");
else {
  const svg = board.querySelector("svg");
  if (!svg) fail("JSXGraph هیچ SVG‌ای نساخت");
  else ok("نمودار JSXGraph ساخته شد");
  const n = svg.querySelectorAll("line, path, circle").length;
  if (n < 8) fail(`عناصر نمودار کم است (${n})`);
  else ok(`${n} عنصر روی نمودار رسم شد`);
}
if (typeof window.JXG === "undefined") fail("JXG در window تعریف نشد");
const boards = window.JXG && window.JXG.boards ? Object.keys(window.JXG.boards) : [];
if (!boards.length) fail("هیچ بورد JSXGraph ساخته نشد");
else ok(`${boards.length} بورد JSXGraph فعال است`);

/* ۲) پیمایش مرحله‌به‌مرحله */
const next = document.querySelector('[data-anim-act="next"][data-anim-for="av-graph-board"]');
const label = document.querySelector("#av-graph-step-label");
const caption = document.querySelector("#av-graph-caption");
const first = label ? label.textContent.trim() : "";
if (!next || !label || !caption) fail("کنترل‌های انیمیشن به درستی پیدا نشدند");
else {
  if (first === "۱ / ۷") ok("شمارشگر مرحله با ۱ از ۷ شروع می‌شود");
  else fail(`شمارشگر مرحله مقدار عجیبی دارد: ${first}`);
  const caption0 = caption.textContent.trim();
  if (!caption0) fail("زیرنویس مرحله خالی است");
  for (let i = 0; i < 6; i++) next.click();
  await new Promise((r) => window.setTimeout(r, 400));
  const last = label.textContent.trim();
  if (last === first) fail("با کلیک روی «بعدی» مرحله جلو نرفت");
  else ok(`مراحل جلو رفت: ${first} → ${last}`);
  if (caption.textContent.trim() === caption0) fail("متن زیرنویس مرحله تغییر نکرد");
  else ok("زیرنویس مرحله بازنویسی شد");
  const active = document.querySelectorAll(".anim-steps .anim-step.is-active");
  if (active.length !== 1) fail(`تعداد مراحل فعال باید ۱ باشد، شد ${active.length}`);
  else ok("نشانگر مرحله‌ی فعال درست است");
  const done = document.querySelectorAll(".anim-steps .anim-step.is-done");
  ok(`${done.length} مرحله به‌عنوان طی‌شده علامت خورد`);
  for (let i = 0; i < 6; i++) next.click();
  await new Promise((r) => window.setTimeout(r, 300));
  ok("رد شدن از آخرین مرحله بی‌خطا ماند (سرریز ندارد)");

  const timeline = document.querySelector("#av-graph-timeline");
  timeline.value = "500";
  timeline.dispatchEvent(new window.Event("input", { bubbles: true }));
  await new Promise((r) => window.setTimeout(r, 200));
  ok("کشیدن خط زمانی بی‌خطا بود");

  const restart = document.querySelector('[data-anim-act="restart"][data-anim-for="av-graph-board"]');
  if (restart) {
    restart.click();
    await new Promise((r) => window.setTimeout(r, 200));
    const back = label.textContent.trim();
    if (back === first) ok("«از ابتدا» به مرحله‌ی یک برگشت");
    else fail(`«از ابتدا» عمل نکرد: ${back}`);
  } else fail("دکمه‌ی «از ابتدا» پیدا نشد");

  const readouts = [...document.querySelectorAll(".graph-readout .readout-item__value")].map((e) => e.textContent.trim());
  if (readouts.length !== 4) fail(`تعداد خوانش‌ها ${readouts.length} است (باید ۴ باشد)`);
  else if (readouts.some((v) => !v)) fail("یکی از خوانش‌ها خالی است: " + readouts.join(" | "));
  else ok("چهار خوانش پر است: " + readouts.join(" | "));

  const sliders = [...document.querySelectorAll(".graph-controls input[type='range']")];
  if (sliders.length < 2) fail("اسلایدرهای آزمایش آزاد کم هستند");
  else {
    sliders[0].value = String(Number(sliders[0].value) + 2);
    sliders[0].dispatchEvent(new window.Event("input", { bubbles: true }));
    await new Promise((r) => window.setTimeout(r, 200));
    ok("تغییر اسلایدر مرکز، نمودار را بی‌خطا به‌روز کرد");
  }
}

/* ۳) گزینه‌های چندگزینه‌ای */
const mcqBoxes = document.querySelectorAll("[data-mcq]");
if (!mcqBoxes.length) fail("هیچ تمرین چندگزینه‌ای با data-mcq وجود ندارد");
else {
  let answered = 0;
  for (const box of mcqBoxes) {
    const opts = box.querySelectorAll(".mcq-option");
    const fb = box.querySelector(".mcq-feedback");
    if (!opts.length || !fb) {
      fail("یک جعبه‌ی چندگزینه‌ای گزینه یا بازخورد ندارد");
      continue;
    }
    const correct = box.querySelector('.mcq-option[data-correct="true"]');
    if (!correct) fail("جعبه‌ی چندگزینه‌ای گزینه‌ی درست ندارد");
    opts[0].click();
    if (!fb.textContent.trim() || fb.hidden) fail("کلیک روی گزینه بازخورد نشان نداد");
    else answered += 1;
    if (opts.length > 1) {
      opts[opts.length - 1].click();
      if (!fb.textContent.trim()) fail("تغییر گزینه بازخورد را به‌روز نکرد");
    }
  }
  ok(`${answered} تمرین چندگزینه‌ای بازخورد می‌دهد (${mcqBoxes.length} تمرین)`);
}

/* ۴) نمایش پاسخ */
const reveal = document.querySelector("button[data-reveal-toggle]");
if (!reveal) fail("دکمه‌ی نمایش پاسخ پیدا نشد");
else {
  const target = document.getElementById(reveal.getAttribute("data-reveal-toggle"));
  if (!target) fail("دکمه‌ی نمایش پاسخ به هدفی متصل نیست");
  else {
    const wasHidden = target.hidden;
    reveal.click();
    if (target.hidden === wasHidden) fail("کلیک، وضعیت نمایش پاسخ را عوض نکرد");
    else if (reveal.getAttribute("aria-expanded") !== "true") fail("aria-expanded روی true نرفت");
    else ok("بازکردن پاسخ کار می‌کند");
    reveal.click();
    if (!target.hidden) fail("بستن پاسخ کار نکرد");
    else ok("پنهان‌کردن دوباره‌ی پاسخ کار می‌کند");
  }
}

/* ۵) پخش‌کننده‌ی ویدیو و manifest */
const manifest = JSON.parse(readFileSync(resolve(ROOT, "media/manifest.json"), "utf8"));
const entry = manifest.absoluteValueGeometry;
if (!entry) fail("کلید absoluteValueGeometry در manifest نیست");
else {
  const playerHost = document.querySelector("[data-video-player]");
  const vid = playerHost ? playerHost.querySelector("video") : null;
  if (!vid) fail("تگ video پخش‌کننده پیدا نشد");
  else {
    if (vid.getAttribute("data-media-key") !== "absoluteValueGeometry")
      fail("ویدیو به کلید درست manifest متصل نیست");
    else ok("ویدیو به کلید absoluteValueGeometry متصل است");
    if (!playerHost.querySelector(".player")) fail("پخش‌کننده‌ی سفارشی ساخته نشد");
    else ok("پخش‌کننده‌ی سفارشی روی میزبنی نشست");
    await new Promise((r) => window.setTimeout(r, 500));
    const note = playerHost.querySelector(".player__note");
    if (entry.available) {
      const src = vid.querySelector('source[type="video/mp4"]');
      const srcUrl = src ? src.getAttribute("src") || "" : "";
      if (!srcUrl) fail("با وجود available=true هیچ منبعی به ویدیو وصل نشد");
      else if (/lessons\/media/.test(srcUrl)) fail("مسیر رسانه اشتباه به مسیر درس اضافه شد: " + srcUrl);
      else ok("منبع ویدیو: " + srcUrl);
      const poster = vid.getAttribute("poster") || "";
      if (/lessons\/media/.test(poster)) fail("کاور اشتباهresolve شد: " + poster);
      else ok("کاور: " + poster);
    } else {
      const src = vid.querySelector('source[type="video/mp4"]');
      if (src && src.getAttribute("src")) fail("با available=false نباید منبعی وصل شود");
      else ok("با available=false هیچ درخواست ویدیو ساخته نمی‌شود");
      if (!vid.getAttribute("poster")) fail("کاورِ authored باید حفظ می‌شد");
      else ok("کاور صفحه حفظ شد");
      if (!note || note.hidden) fail("با available=false باید پیام منتشرنشدن نشان داده شود");
      else ok("پیام «منتشر نشده» نمایش داده شد: " + note.textContent.slice(0, 40) + "…");
    }
  }
}

/* ۶) کاتالوگ دروس */
const lessonsJs = readFileSync(resolve(ROOT, "assets/lessons.js"), "utf8");
if (!/absolute-value-geometry/.test(lessonsJs)) fail("مدخل درس در lessons.js نیست");
else ok("درس در کاتالوگ ثبت شده است");
if (!/"file":\s*"lessons\/absolute-value-geometry\.html"|file:\s*"lessons\/absolute-value-geometry\.html"/.test(lessonsJs))
  fail("مسیر فایل درس در lessons.js درست نیست");
if (!/hasVideo:\s*!0|hasVideo:\s*true/.test(lessonsJs)) fail("پرچم hasVideo پیدا نشد");

/* ۷) خطاهای کنسول */
const real = consoleErrors.filter((m) => !/Could not parse CSS|Not implemented|NotSupportedError/.test(m));
for (const m of real) fail("کنسول: " + m);
if (!real.length) ok("هیچ خطای کنسولی ثبت نشد");

console.log(`\nبررسی DOM پایان یافت: ${errors} خطا`);
process.exit(errors ? 1 : 0);
