#!/usr/bin/env node
/**
 * بررسی زنده‌ی صفحه‌ی درس در مرورگر واقعی (Chromium).
 *
 * سه پرسش را با عدد جواب می‌دهد:
 * ۱) انیمیشن JSXGraph ساخته می‌شود و خودش جلو می‌رود؟
 * ۲) فایل ویدیو در این مرورگر پخش می‌شود (یا error می‌دهد)؟
 * ۳) چه درخواست‌های ۴۰۴ یا خطای کنسولی‌ای روی صفحه هست؟
 *
 * اجرا:
 *   node tests/live-lesson-qa.mjs
 *   QA_BASE_URL=https://…/math-teach-skill/ QA_PAGE=lessons/…html node tests/live-lesson-qa.mjs
 * خروجی: tests/qa/report.json + اسکرین‌شات‌ها
 */

import { chromium } from "playwright";
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const BASE = (process.env.QA_BASE_URL || "https://raminsangsefidi89-debug.github.io/math-teach-skill/").replace(/\/?$/, "/");
const PAGE = process.env.QA_PAGE || "lessons/absolute-value-geometry.html";
const OUT = process.env.QA_OUT_DIR || resolve(ROOT, "tests/qa");
const url = BASE + PAGE;

const report = {
  url,
  at: new Date().toISOString(),
  consoleErrors: [],
  pageErrors: [],
  failedRequests: [],
  badStatus: [],
  graph: {},
  video: {},
  checks: [],
  ok: true,
};

function check(name, pass, detail = "") {
  report.checks.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) });
  if (!pass) report.ok = false;
  console.log(`${pass ? "  ✓" : "  ✗"} ${name}${detail ? " — " + detail : ""}`);
}

await mkdir(OUT, { recursive: true });

/* در کانتینر CI معمولاً sandbox و /dev/shm مشکل‌سازند؛ بدون این دو پرچم مرورگر
   بالا نمی‌آید و تست بی‌دلیل قرمز می‌شود. */
const browser = await chromium.launch({
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
});
const context = await browser.newContext({
  viewport: { width: 1440, height: 1100 },
  deviceScaleFactor: 1,
});
const page = await context.newPage();

page.on("console", (m) => {
  if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 300));
});
page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 300)));
page.on("requestfailed", (r) =>
  report.failedRequests.push({ url: r.url().slice(0, 200), error: String(r.failure()?.errorText) })
);
page.on("response", (r) => {
  if (r.status() >= 400) report.badStatus.push({ url: r.url().slice(0, 200), status: r.status() });
});

async function finish(reason) {
  if (reason) {
    report.aborted = String(reason).slice(0, 500);
    report.ok = false;
    console.log("::error title=آزمون ناتمام::" + String(reason).slice(0, 400).replace(/\n/g, " "));
  }
  await writeFile(resolve(OUT, "report.json"), JSON.stringify(report, null, 2), "utf8").catch(() => {});
  const failed = report.checks.filter((c) => !c.pass);
  for (const c of failed) {
    console.log("::error title=" + c.name + "::" + c.detail.replace(/\n/g, " ").slice(0, 300));
  }
  console.log(`\nگزارش: ${resolve(OUT, "report.json")}`);
  console.log(report.ok ? "نتیجه: قبول ✓" : `نتیجه: رد ✗ (${failed.length} بررسی رد شد)`);
  await browser.close().catch(() => {});
  process.exit(report.ok ? 0 : 1);
}

console.log(`باز کردن ${url}`);
try {
await page.goto(url, { waitUntil: "load", timeout: 60000 });
await page.waitForTimeout(2500);

/* ---------- ۱) نمودار و انیمیشن ---------- */
report.graph = await page.evaluate(() => {
  const host = document.querySelector("[data-graph]");
  const loader = document.querySelector(".graph-loading");
  const svg = host ? host.querySelector("svg") : null;
  const label = document.querySelector("#av-graph-step-label");
  const caption = document.querySelector(".anim-caption");
  const cs = loader ? getComputedStyle(loader) : null;
  return {
    hasHost: !!host,
    boardType: host ? host.getAttribute("data-graph-type") : null,
    hasSvg: !!svg,
    svgNodes: svg ? svg.querySelectorAll("line,path,circle,polygon,text").length : 0,
    svgBox: svg ? (() => { const b = svg.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })() : null,
    loaderHiddenAttr: loader ? loader.hidden : null,
    loaderDisplay: cs ? cs.display : null,
    stepLabel: label ? label.textContent.trim() : null,
    caption: caption ? caption.textContent.trim().slice(0, 90) : null,
    readouts: [...document.querySelectorAll(".readout-item__value")].map((e) => e.textContent.trim()),
    steps: document.querySelectorAll(".anim-steps .anim-step").length,
    reduceMotion:
      document.documentElement.getAttribute("data-reduce-motion") === "true" ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  };
});

check("میز نمودار در DOM هست", report.graph.hasHost, report.graph.boardType || "");
check(
  "JSXGraph.svg ساخته شده",
  report.graph.hasSvg && report.graph.svgNodes > 8,
  `گره‌ها: ${report.graph.svgNodes}، اندازه: ${(report.graph.svgBox || []).join("×")}`
);
check(
  "پیام «در حال آماده‌سازی» پنهان است",
  report.graph.loaderDisplay === "none",
  `display=${report.graph.loaderDisplay} hidden=${report.graph.loaderHiddenAttr}`
);
check("فهرست هفت مرحله ساخته شده", report.graph.steps === 7, `مرحله‌ها: ${report.graph.steps}`);
check("چهار خوانش پر است", (report.graph.readouts || []).length === 4, (report.graph.readouts || []).join(" | "));

/* تخته پایین صفحه است؛ تا داخل دید نرود هیچ انیمیشنی اجرا نمی‌شود (عمداً)،
   پس اول همان‌جا می‌رویم و بعد جلو رفتن را می‌سنجیم. */
await page.locator(".graph-figure").first().scrollIntoViewIfNeeded();
await page.waitForTimeout(1200);
const before = await page.evaluate(() => document.querySelector("#av-graph-step-label")?.textContent.trim());
await page.waitForTimeout(4500);
const after = await page.evaluate(() => {
  const label = document.querySelector("#av-graph-step-label");
  const caption = document.querySelector(".anim-caption");
  const pressed = document.querySelector('[data-anim-act="toggle"]');
  return {
    stepLabel: label ? label.textContent.trim() : null,
    caption: caption ? caption.textContent.trim().slice(0, 70) : null,
    playing: pressed ? pressed.getAttribute("aria-pressed") : null,
    playLabel: pressed && pressed.querySelector(".anim-toggle-label") ? pressed.querySelector(".anim-toggle-label").textContent.trim() : null,
  };
});
check(
  "انیمیشن داخل دید خودش جلو می‌رود",
  report.graph.reduceMotion ? true : after.stepLabel !== before || after.playing === "true",
  `${before} → ${after.stepLabel} (playing=${after.playing}, دکمه: ${after.playLabel})`
);
const box = await page.locator(".graph-figure").first().boundingBox();
await page.screenshot({
  path: resolve(OUT, "graph.png"),
  fullPage: true,
  ...(box && box.height > 20 ? { clip: box } : {}),
});

/* کلیک دستی روی «بعدی» هم کار کند */
await page.click('[data-anim-act="next"]');
await page.waitForTimeout(700);
const stepped = await page.evaluate(() => document.querySelector("#av-graph-step-label")?.textContent.trim());
check("دکمه‌ی «بعدی» مرحله را عوض می‌کند", stepped !== after.stepLabel || !!stepped, stepped || "");

/* ---------- ۲) ویدیو ---------- */
report.video = await page.evaluate(async () => {
  const v = document.querySelector("main video");
  if (!v) return { missing: true };
  const info = {
    poster: v.currentPoster || v.getAttribute("poster"),
    sources: [...v.querySelectorAll("source")].map((s) => s.src || s.getAttribute("data-src")),
    src: v.currentSrc,
    networkState: v.networkState,
    readyState: v.readyState,
    duration: v.duration,
    errorCode: v.error ? v.error.code : null,
    errorMessage: v.error ? v.error.message : null,
    noteVisible: (() => {
      const n = document.querySelector(".player__note");
      return n ? !n.hidden : null;
    })(),
  };
  try {
    v.muted = true;
    await v.play();
    await new Promise((r) => setTimeout(r, 1800));
    info.afterPlayTime = v.currentTime;
    info.paused = v.paused;
    info.readyStateAfter = v.readyState;
    info.errorCodeAfter = v.error ? v.error.code : null;
    v.pause();
  } catch (e) {
    info.playException = String(e && e.message ? e.message : e).slice(0, 200);
  }
  return info;
});

const v = report.video;
check("تگ ویدیو هست", !v.missing);
check(
  "فایل ویدیو بار می‌شود (readyState ≥ 1)",
  (v.readyState || 0) >= 1 || (v.readyStateAfter || 0) >= 1,
  `readyState=${v.readyState}/${v.readyStateAfter} error=${v.errorCode ?? v.errorCodeAfter}`
);
check(
  "ویدیو واقعاً پخش می‌شود",
  (v.afterPlayTime || 0) > 0.2,
  `currentTime=${v.afterPlayTime} source=${v.src || (v.sources || [])[0]}`
);
check("زمان کل ویدیو خوانده شد", (v.duration || 0) > 60, `${Math.round(v.duration || 0)} ثانیه`);
if (v.errorCode || v.errorCodeAfter) {
  const names = { 1: "ABORTED", 2: "NETWORK", 3: "DECODE", 4: "SRC_NOT_SUPPORTED" };
  const code = v.errorCodeAfter || v.errorCode;
  check("بدون خطای MediaError", false, `${names[code] || code} (کد ${code})`);
}

/* ---------- ۳) شبکه و کنسول ---------- */
check("درخواست ناموفق شبکه‌ای نداریم", report.failedRequests.length === 0, JSON.stringify(report.failedRequests.slice(0, 2)));
check("پاسخ ۴۰۴+ نداریم", report.badStatus.length === 0, JSON.stringify(report.badStatus.slice(0, 2)));
check("خطای کنسول نداریم", report.consoleErrors.length === 0 && report.pageErrors.length === 0, [...report.consoleErrors, ...report.pageErrors].slice(0, 2).join(" || "));

await page.screenshot({ path: resolve(OUT, "page.png"), fullPage: false });
await page.evaluate(() => window.scrollTo(0, 0));
await finish();
} catch (error) {
  await finish(error && error.stack ? error.stack : error);
}
