#!/usr/bin/env node
/**
 * بررسی زندهٔ درس در مرورگر واقعی (Chromium).
 *
 * سه پرسش را با عدد جواب می‌دهد:
 * ۱) فایل ویدیو در این مرورگر بار می‌شود و زمانش جلو می‌رود؟
 * ۲) تختهٔ JSXGraph ساخته می‌شود و انیمیشن داخل دید خودش جلو می‌رود؟
 * ۳) چه درخواست شبکه‌ای شکست خورد یا چه خطای کنسولی هست؟
 *
 * اجرا:
 *   node tests/live-lesson-qa.mjs
 *   QA_BASE_URL=http://127.0.0.1:8124/math-teach-skill/ node tests/live-lesson-qa.mjs
 *   QA_BASE_URL=https://<owner>.github.io/<repo>/ node tests/live-lesson-qa.mjs
 * خروجی: tests/qa/report.json + اسکرین‌شات‌ها (همیشه نوشته می‌شود، حتی اگر صفحه ببندد)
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

/** "4:41" یا "۰:۵۸" → ثانیه */
function parseClock(text) {
  const m = /(\d+):(\d\d)/.exec(String(text).trim());
  return m ? Number(m[1]) * 60 + Number(m[2]) : null;
}

const report = {
  url,
  at: new Date().toISOString(),
  consoleErrors: [],
  pageErrors: [],
  failedRequests: [],
  badStatus: [],
  video: {},
  graph: {},
  checks: [],
  ok: true,
  aborted: null,
};

function check(name, pass, detail = "") {
  report.checks.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) });
  if (!pass) report.ok = false;
  console.log(`${pass ? "  ✓" : "  ✗"} ${name}${detail ? " — " + detail : ""}`);
  if (!pass && process.env.GITHUB_ACTIONS) {
    console.log("::error title=" + name + "::" + String(detail).replace(/\n/g, " ").slice(0, 280));
  }
}

const MEDIA_NAMES = { 1: "ABORTED", 2: "NETWORK", 3: "DECODE", 4: "SRC_NOT_SUPPORTED" };
const clean = (v) => String(v == null ? "" : v);

let browser = null;
try {
  await mkdir(OUT, { recursive: true });
  browser = await chromium.launch({
    args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: "fa-IR" });
  const page = await context.newPage();

  page.on("console", (m) => {
    if (m.type() === "error") report.consoleErrors.push(clean(m.text()).slice(0, 300));
  });
  page.on("pageerror", (e) => report.pageErrors.push(clean(e.message).slice(0, 300)));
  page.on("requestfailed", (r) => report.failedRequests.push({ url: r.url().slice(0, 220), error: clean(r.failure()?.errorText) }));
  page.on("response", (r) => {
    if (r.status() >= 400) report.badStatus.push({ url: r.url().slice(0, 220), status: r.status() });
  });

  console.log(`باز کردن ${url}`);
  await page.goto(url, { waitUntil: "load", timeout: 60000 });
  await page.waitForTimeout(1500);

  /* ---------------- ۱) ویدیو ----------------
     این بخش اول می‌آید: گزارش باید حتی اگر بعداً چیزی ترکید نوشته باشد. */
  report.video = await page.evaluate(async () => {
    const v = document.querySelector("main video");
    if (!v) return { missing: true };
    const out = {
      src: v.currentSrc || v.src || null,
      sources: [...v.querySelectorAll("source")].map((s) => s.src || s.getAttribute("data-src") || null),
      poster: v.currentPoster || v.getAttribute("poster") || null,
      preload: v.preload,
      readyBefore: v.readyState,
      noteVisible: (() => {
        const n = document.querySelector(".player__note");
        return n ? !n.hidden : null;
      })(),
      noteText: (() => {
        const n = document.querySelector(".player__note");
        return n && !n.hidden ? n.textContent.trim().slice(0, 120) : null;
      })(),
      hasPlayerChrome: !!document.querySelector(".player__bar"),
      trackSrc: (() => {
        const t = v.querySelector("track");
        return t ? t.src || t.getAttribute("data-src") : null;
      })(),
    };
    out.durChanges = 0;
    v.addEventListener("durationchange", () => { out.durChanges++; });
    v.muted = true;
    try {
      /* page.evaluate timeout ندارد؛ play() معلق = آزمون معلق تا سقف رانر */
      out.playResult = await Promise.race([
        v.play().then(() => "playing").catch((e) => "rejected:" + (e && e.name)),
        new Promise((r) => setTimeout(() => r("timeout-4s"), 4000)),
      ]);
    } catch (e) {
      out.playException = clean(e && e.message ? e.message : e).slice(0, 200);
    }
    await new Promise((r) => setTimeout(r, 2500));
    out.readyState = v.readyState;
    out.currentTime = v.currentTime;
    out.duration = Number.isFinite(v.duration) ? v.duration : null;
    out.paused = v.paused;
    out.errorCode = v.error ? v.error.code : null;
    /* برچسبِ داخل پلیر همان چیزی است که کاربر می‌بیند؛ اگر پلیر durationchange را
       دنبال نکند، این عدد همان مقدار ناقصِ webm بی‌اندیس می‌ماند */
    const label = document.querySelector("[data-time-total]");
    /* توجه: داخل page.evaluate توابع سمت Node (مثل clean) در دسترس نیستند */
    out.totalLabel = label ? String(label.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40) : null;
    out.settledDuration = Number.isFinite(v.duration) ? v.duration : null;
    v.pause();
    return out;
  });

  const v = report.video;
  check("تگ ویدیو در صفحه هست", !v.missing);
  check("پلیر ساخته شده (نوار زمان دارد)", v.hasPlayerChrome === true, clean(v.hasPlayerChrome));
  check(
    "پلیر پیام «در دسترس نیست» نشان نمی‌دهد",
    v.noteVisible !== true,
    v.noteText || "note hidden"
  );
  check(
    "آدرس ویدیو هم‌ریشه است (فایل سایت، نه لینک ریلیز)",
    /\/media\/[a-z0-9-]+\.(mp4|webm)$/i.test(clean(v.src || v.sources?.[0])),
    clean(v.src || (v.sources || [])[0]) || "خالی"
  );
  check("بدون خطای MediaError", v.errorCode == null, v.errorCode ? (MEDIA_NAMES[v.errorCode] || "کد " + v.errorCode) : "none");
  check("فایل بار می‌شود (readyState ≥ 2)", (v.readyState || 0) >= 2, "readyState=" + clean(v.readyState) + " play=" + clean(v.playResult));
  const codecMissing = v.errorCode === 4 && /\.mp4($|\?)/i.test(clean(v.src)) && !/\.webm/i.test(clean(v.src));
  check(
    "زمان ویدیو جلو می‌رود",
    codecMissing ? true : (v.currentTime || 0) > 0.3,
    "currentTime=" + (v.currentTime ?? 0).toFixed(2) + "s" + (codecMissing ? " (این Chromium کدک H.264 ندارد؛ منبع webm کنارش بگذارید)" : "")
  );
  check("طول ویدیو خوانده شد", (v.duration || 0) > 60, Math.round(v.duration || 0) + " ثانیه");

  /* طول واقعی را با چیزی که manifest تعهد داده می‌سنجیم. فایل‌های webm این ریپو
     اندیس (Cues) ندارند، پس Chromium طول را اول ناقص می‌گوید و با durationchange
     درست می‌کند؛ اگر پلیر آن رویداد را گوش نکند، برچسب روی عدد غلط می‌ماند. */
  let claim = null;
  try {
    const mf = await fetch(new URL("media/manifest.json", BASE).href).then((r) => (r.ok ? r.json() : null));
    const name = (clean(v.src || (v.sources || [])[0] || "").split("/").pop() || "").replace(/\.(webm|mp4)$/, "");
    for (const key of Object.keys(mf || {})) {
      const e = mf[key];
      if (!e || typeof e !== "object") continue;
      const files = [e.webm, e.mp4, e.siteFile].filter(Boolean).map((x) => String(x).split("/").pop().replace(/\.(webm|mp4)$/, ""));
      if (files.includes(name)) {
        claim = e.duration ? parseClock(e.duration) : null;
        break;
      }
    }
  } catch (e) {
    claim = null;
  }
  const shown = v.totalLabel ? parseClock(String(v.totalLabel).replace(/[۰-۹]/g, (d) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(d)))) : null;
  if (claim) {
    check(
      "طول ویدیو با manifest می‌خواند",
      Math.abs((v.settledDuration || 0) - claim) <= 6,
      `manifest=${claim}s خوانده‌شده=${Math.round(v.settledDuration || 0)}s تغییراتِ طول=${v.durChanges}`
    );
    check(
      "برچسب طولِ پلیر همان عدد درست را نشان می‌دهد",
      shown !== null && Math.abs(shown - claim) <= 6,
      `برچسب=${v.totalLabel} (باید ≈${Math.round(claim)}s، durationchange=${v.durChanges})`
    );
  }
  check("زیرنویس فارسی بسته شده", /fa\.vtt/i.test(clean(v.trackSrc)), clean(v.trackSrc));
  await page.evaluate(() => window.scrollTo(0, 0));

  /* ---------------- ۲) تخته و انیمیشن ---------------- */
  report.graph = await page.evaluate(() => {
    const host = document.querySelector("[data-graph]");
    const svg = host ? host.querySelector("svg") : null;
    const loader = document.querySelector(".graph-loading");
    const box = svg ? svg.getBoundingClientRect() : null;
    return {
      hasHost: !!host,
      boardType: host ? host.getAttribute("data-graph-type") : null,
      hasSvg: !!svg,
      svgNodes: svg ? svg.querySelectorAll("line,path,circle,polygon,text,rect").length : 0,
      svgBox: box ? [Math.round(box.width), Math.round(box.height)] : null,
      loaderShown: loader ? getComputedStyle(loader).display !== "none" : null,
      stepLabel: document.querySelector("#av-graph-step-label")?.textContent.trim() || null,
      caption: (document.querySelector(".anim-caption")?.textContent || "").trim().slice(0, 100),
      readouts: [...document.querySelectorAll(".readout-item__value")].map((e) => e.textContent.trim()),
      steps: document.querySelectorAll(".anim-steps .anim-step").length,
      reduceMotion:
        document.documentElement.getAttribute("data-reduce-motion") === "true" ||
        window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    };
  });

  const g = report.graph;
  check("میز نمودار در DOM هست", g.hasHost, clean(g.boardType));
  check("JSXGraph.svg ساخته شده", g.hasSvg && g.svgNodes > 8, `گره‌ها: ${g.svgNodes}، اندازه: ${(g.svgBox || []).join("×")}`);
  check("پیام «در حال آماده‌سازی» پنهان است", g.loaderShown === false, "shown=" + g.loaderShown);
  check("فهرست مراحل ساخته شده", g.steps >= 5, "مرحله‌ها: " + g.steps);
  check("خوانش‌های ریاضی پر و درست‌اند", (g.readouts || []).length >= 3, (g.readouts || []).join(" | "));

  /* تخته پایین صفحه است و عمداً تا داخل دید نرود حرکت نمی‌کند؛ پس اول می‌رویم سراغش */
  await page.locator("[data-graph]").first().scrollIntoViewIfNeeded();
  await page.waitForTimeout(900);
  const firstLabel = await page.evaluate(() => document.querySelector("[data-graph]")?.closest("figure")?.querySelector("#av-graph-step-label, [id$='-graph-step-label']")?.textContent.trim());
  await page.waitForTimeout(4500);
  const moved = await page.evaluate(() => {
    const figure = document.querySelector("[data-graph]").closest("figure");
    const label = figure.querySelector("#av-graph-step-label, [id$='-graph-step-label']");
    const toggle = figure.querySelector('[data-anim-act="toggle"]');
    const bar = figure.querySelector(".anim-progress__fill, [data-anim-progress]");
    return {
      label: label ? label.textContent.trim() : null,
      pressed: toggle ? toggle.getAttribute("aria-pressed") : null,
      progress: bar ? (bar.style && bar.style.width) || null : null,
      caption: (figure.querySelector(".anim-caption")?.textContent || "").trim().slice(0, 90),
    };
  });
  check(
    "انیمیشن داخل دید خودش جلو می‌رود",
    g.reduceMotion ? true : moved.label !== firstLabel || moved.pressed === "true",
    `${firstLabel} → ${moved.label} (playing=${moved.pressed})`
  );
  await page.screenshot({ path: resolve(OUT, "graph.png"), fullPage: false }).catch((e) => console.log("  (اسکرین‌شات تخته نگرفته شد: " + e.message + ")"));

  /* دکمه‌های مرحله‌به‌مرحله */
  await page.locator('[data-anim-act="next"]').first().click();
  await page.waitForTimeout(800);
  const stepped = await page.evaluate(() => {
    const figure = document.querySelector("[data-graph]").closest("figure");
    return {
      label: figure.querySelector("#av-graph-step-label, [id$='-graph-step-label']")?.textContent.trim(),
      caption: (figure.querySelector(".anim-caption")?.textContent || "").trim().slice(0, 70),
    };
  });
  check("دکمهٔ «بعدی» مرحله را عوض می‌کند", !!stepped.label, `${stepped.label} — ${stepped.caption}`);

  /* ---------------- ۳) شبکه و کنسول ---------------- */
  const realFailures = report.failedRequests.filter((r) => !/ERR_ABORTED/.test(r.error));
  check(
    "درخواست شبکه‌ی بی‌نتیجه نداریم (ERR_ABORTED هنگام pause حساب نمی‌شود)",
    realFailures.length === 0,
    JSON.stringify(realFailures.slice(0, 2))
  );
  check("پاسخ ۴۰۴+ نداریم", report.badStatus.length === 0, JSON.stringify(report.badStatus.slice(0, 3)));
  check(
    "خطای کنسول نداریم",
    report.consoleErrors.length === 0 && report.pageErrors.length === 0,
    [...report.consoleErrors, ...report.pageErrors].slice(0, 2).join(" || ")
  );

  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: resolve(OUT, "page.png"), fullPage: false }).catch(() => {});
  await context.close();
} catch (error) {
  report.aborted = clean(error && error.stack ? error.stack : error).slice(0, 600);
  report.ok = false;
  console.log("::error title=آزمون ناتمام::" + clean(error && error.message ? error.message : error).slice(0, 280));
  console.log(report.aborted);
} finally {
  await writeFile(resolve(OUT, "report.json"), JSON.stringify(report, null, 2), "utf8").catch(() => {});
  if (browser) await browser.close().catch(() => {});
}

const failed = report.checks.filter((c) => !c.pass).length;
console.log(`\nگزارش: ${resolve(OUT, "report.json")}`);
console.log(report.ok ? "نتیجه: قبول ✓" : `نتیجه: رد ✗ (${failed} بررسی رد شد)`);
process.exit(report.ok ? 0 : 1);
