/**
 * آزمون ناوبری بدون رفرش (SPA) با Playwright
 *
 * ده بار رفت‌وبرگشت بین مبحث‌ها، در دسکتاپ و موبایل، با شمارش خطاهای کنسول.
 * نتیجه در tests/spa-tests/ نوشته می‌شود تا در CI روی شاخه‌ی render-artifacts منتشر شود.
 */

import { chromium, devices } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";

const BASE = process.env.SPA_BASE_URL || "http://127.0.0.1:8123/math-teach-skill/";
const OUT = process.env.SPA_OUT_DIR || path.resolve("tests/spa-tests");
const ROUND_TRIPS = 10;

const results = {
  base: BASE,
  startedAt: new Date().toISOString(),
  runs: [],
  errors: [],
  ok: true,
};

function recordError(runName, kind, detail) {
  results.errors.push({ run: runName, kind, detail: String(detail) });
  results.ok = false;
}

async function collectErrors(page, bucket) {
  page.on("console", (message) => {
    if (message.type() === "error") {
      const location = message.location ? message.location() : {};
      bucket.push({
        kind: "console",
        text: location.url ? `${message.text()} @ ${location.url}` : message.text(),
      });
    }
  });
  page.on("pageerror", (error) => bucket.push({ kind: "pageerror", text: error.message }));
  page.on("requestfailed", (request) => {
    const failure = request.failure();
    bucket.push({
      kind: "requestfailed",
      text: `${request.url()} — ${failure ? failure.errorText : "unknown"}`,
    });
  });
}

async function waitForPage(page) {
  await page.waitForFunction(() => document.body && document.body.dataset.page, null, {
    timeout: 15000,
  });
  await page.waitForTimeout(120);
}

async function runSuite(browser, name, contextOptions) {
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();
  const bucket = [];
  await collectErrors(page, bucket);
  const run = { name, viewport: contextOptions.viewport, checks: [], roundTrips: 0 };
  const check = (label, pass, detail = "") => {
    run.checks.push({ label, pass, detail });
    if (!pass) recordError(name, "check", `${label} ${detail}`);
  };

  try {
    await page.goto(BASE, { waitUntil: "domcontentloaded" });
    await waitForPage(page);
    check("صفحه‌ی فهرست بارگذاری شد", (await page.getAttribute("body", "data-page")) === "catalog");

    const catalogMarker = await page.evaluate(() => {
      window.__spaMarker = "catalog-first-load";
      return document.title;
    });

    // ده بار رفت‌وبرگشت بین فهرست و درس، بدون رفرش کامل
    for (let i = 0; i < ROUND_TRIPS; i += 1) {
      const target = page.locator('a[href$="quadratic-vertex.html"]').first();
      await target.click();
      await page.waitForFunction(
        () => document.body.dataset.page === "lesson",
        null,
        { timeout: 15000 },
      );
      await waitForPage(page);
      run.roundTrips += 1;

      if (i === 0) {
        const marker = await page.evaluate(() => window.__spaMarker);
        check("ناوبری بدون رفرش کامل انجام شد", marker === "catalog-first-load", String(marker));
        check(
          "ویژگی‌های صفحه‌ی درس روی body نشست",
          (await page.getAttribute("body", "data-lesson-slug")) === "quadratic-vertex",
        );
        check(
          "آدرس با pushState عوض شد",
          page.url().includes("/lessons/quadratic-vertex.html"),
          page.url(),
        );
        const focusOk = await page.evaluate(() => {
          const active = document.activeElement;
          if (!active) return false;
          return active.tagName === "H1" || active.closest("main") !== null;
        });
        check("فوکوس به محتوای صفحه‌ی تازه رفت", focusOk);
        const scrollInfo = await page.evaluate(() => ({
          y: window.scrollY,
          top: (document.scrollingElement || document.documentElement).scrollTop,
        }));
        check("اسکرول به بالا برگشت", scrollInfo.y < 40, JSON.stringify(scrollInfo));
        await page.screenshot({
          path: path.join(OUT, `${name}-lesson.png`),
          fullPage: false,
        });
      }

      await page.goBack();
      await page.waitForFunction(
        () => document.body.dataset.page === "catalog",
        null,
        { timeout: 15000 },
      );
      await waitForPage(page);

      if (i === 0) {
        const afterBack = await page.evaluate(() => window.__spaMarker);
        check("دکمه‌ی بازگشت مرورگر کار کرد", afterBack === "catalog-first-load", String(afterBack));
        const svgCount = await page.evaluate(
          () => document.querySelectorAll("[data-graph] svg").length,
        );
        check("تخته‌ی JSXGraph صفحه‌ی درس آزاد شد", svgCount === 0, String(svgCount));
        const heroState = await page.evaluate(() => {
          const videos = Array.from(document.querySelectorAll("main video"));
          const hero = document.querySelector("[data-hero-video]");
          const lessonVideos = videos.filter((v) => v !== hero);
          const lesson = lessonVideos[0] || null;
          return {
            count: videos.length,
            players: document.querySelectorAll("main .player").length,
            heroIsFirstVideo: !!hero && videos[0] === hero,
            lessonVideo: !!lesson,
            lessonSources: lesson ? lesson.querySelectorAll("source[src]").length : 0,
            lessonTrack: lesson ? !!lesson.querySelector('track[kind="subtitles"][src]') : false,
            lessonPaused: lesson ? lesson.paused : null,
            muted: hero ? hero.muted : null,
            paused: hero ? hero.paused : null,
          };
        });
        check(
          "هیرو تنها ویدیوی خودکار است و ویدیوی درس جدا با زیرنویس ساخته شد",
          heroState.heroIsFirstVideo &&
            heroState.lessonVideo &&
            heroState.lessonSources > 0 &&
            heroState.lessonTrack &&
            heroState.lessonPaused === true &&
            heroState.players === 1,
          JSON.stringify(heroState),
        );
        const topicState = await page.evaluate(() => {
          const section = document.querySelector(".topic-videos");
          if (!section) return null;
          /* اسکرول نرم صفحه باعث می‌شود عکس وسط حرکت گرفته شود */
          document.documentElement.style.scrollBehavior = "auto";
          section.scrollIntoView({ block: "center", behavior: "instant" });
          const stage = section.querySelector(".player__stage");
          const rect = stage ? stage.getBoundingClientRect() : null;
          const root = document.documentElement;
          return {
            stageWidth: rect ? Math.round(rect.width) : 0,
            stageRatio: rect ? Number((rect.width / rect.height).toFixed(2)) : 0,
            inViewport: rect ? rect.right <= root.clientWidth + 1 && rect.left >= -1 : false,
            overflow: root.scrollWidth > root.clientWidth + 1,
          };
        });
        check(
          "بخش ویدیوی درس چیده شد و سرریز افقی ندارد",
          !!topicState && topicState.stageWidth > 180 && topicState.stageRatio > 1.6 &&
            topicState.inViewport && topicState.overflow === false,
          JSON.stringify(topicState),
        );
        /* تصویر بخش ویدیو: خود عنصر video در هدلس گاهی فریم نمی‌دهد، پس فقط
           برای عکس موقتاً پنهان می‌شود تا چیدمان ثبت شود. */
        await page.evaluate(() => {
          document.querySelectorAll("video").forEach((v) => {
            v.style.visibility = "hidden";
          });
        });
        await page.screenshot({
          path: path.join(OUT, `${name}-topic-video.png`),
          timeout: 10000,
        });
        await page.evaluate(() => {
          document.querySelectorAll("video").forEach((v) => {
            v.style.visibility = "";
          });
        });

        if (name === "reduced-motion") {
          check(
            "در حالت کاهش حرکت هیرو خودکار پخش نمی‌شود",
            heroState.paused === true,
            JSON.stringify(heroState),
          );
        } else {
          check(
            "هیرو بی‌صدا و خودکار در حال پخش است",
            heroState.muted === true && heroState.paused === false,
            JSON.stringify(heroState),
          );
        }
      }
    }

    // بازکردن مستقیم یک آدرس با رفرش کامل
    await page.goto(`${BASE}lessons/quadratic-vertex.html`, { waitUntil: "domcontentloaded" });
    await waitForPage(page);
    check(
      "بازکردن مستقیم آدرس درس کار کرد",
      (await page.getAttribute("body", "data-lesson-slug")) === "quadratic-vertex",
    );

    // فهرست تازه بارگذاری شد؛ مارکر قبلی نباید وجود داشته باشد
    const markerAfterReload = await page.evaluate(() => window.__spaMarker);
    check("رفرش کامل واقعاً رفرش بود", markerAfterReload === undefined, String(markerAfterReload));
    void catalogMarker;

    await page.goto(BASE, { waitUntil: "domcontentloaded" });
    await waitForPage(page);
    await page.screenshot({ path: path.join(OUT, `${name}-catalog.png`), fullPage: false });

    // نمای تم تاریک برای بازبینی چشمی هیرو
    if (name === "desktop") {
      await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(OUT, `${name}-catalog-dark.png`), fullPage: false });
      await page.evaluate(() => document.documentElement.setAttribute("data-theme", "light"));
      await page.waitForTimeout(150);
    }

    // جست‌وجو در فهرست بعد از جابه‌جایی‌ها باید کار کند
    if (name === "desktop") {
      await page.fill("#lesson-search-input", "سهمی");
      await page.waitForTimeout(200);
      const cards = await page.locator("#lesson-catalog-grid article").count();
      check("جست‌وجوی زنده بعد از جابه‌جایی کار می‌کند", cards >= 1, String(cards));
      await page.fill("#lesson-search-input", "چیزی که نیست");
      await page.waitForTimeout(200);
      const empty = await page.locator("#catalog-empty").isVisible();
      check("حالت «پیدا نشد» کار می‌کند", empty);
    }

    // کاور به‌جای پخش خودکار در حالت کاهش حرکت
    if (name === "reduced-motion") {
      const state = await page.evaluate(() => {
        const video = document.querySelector("main video");
        if (!video) return "no-video";
        return video.paused ? "paused" : "playing";
      });
      check("در حالت کاهش حرکت ویدیو خودکار پخش نمی‌شود", state !== "playing", state);
    }
  } catch (error) {
    recordError(name, "exception", error && error.stack ? error.stack : error);
  } finally {
    for (const item of bucket) {
      // درخواست‌های لغوشده هنگام ناوبری سریع، خطای واقعی نیستند
      if (item.kind === "requestfailed" && /ERR_ABORTED|net::ERR_ABORTED/.test(item.text)) continue;
      recordError(name, item.kind, item.text);
    }
    run.consoleErrors = bucket.length;
    results.runs.push(run);
    await context.close();
  }
}

/* بازبینی ریسپانسیو: هیچ سرریز افقی و هیچ هم‌پوشانی بین متن هیرو و ویدیو نباشد */
async function runResponsiveProbe(browser) {
  const run = { name: "responsive", viewport: null, checks: [], roundTrips: 0 };
  const context = await browser.newContext({ locale: "fa-IR" });
  const page = await context.newPage();
  const bucket = [];
  await collectErrors(page, bucket);
  const widths = [
    [1440, 900, "1440"],
    [1180, 860, "1180"],
    [1024, 820, "1024"],
    [820, 900, "820"],
    [768, 900, "768"],
    [430, 870, "430"],
    [360, 780, "360"],
  ];

  try {
    for (const [w, h, tag] of widths) {
      await page.setViewportSize({ width: w, height: h });
      await page.goto(BASE, { waitUntil: "domcontentloaded" });
      await waitForPage(page);
      await page.waitForTimeout(200);
      const info = await page.evaluate(() => {
        const media = document.querySelector(".hero__media");
        const copy = document.querySelector(".hero__copy");
        let overlap = null;
        if (media && copy) {
          const a = media.getBoundingClientRect();
          const b = copy.getBoundingClientRect();
          overlap = !(
            a.bottom <= b.top + 1 ||
            b.bottom <= a.top + 1 ||
            a.left >= b.right - 1 ||
            b.left >= a.right - 1
          );
        }
        return {
          overflow: document.documentElement.scrollWidth - window.innerWidth,
          overlap,
        };
      });
      const ok = info.overflow <= 1 && info.overlap === false;
      run.checks.push({ label: `ریسپانسیو در ${w}px`, pass: ok, detail: JSON.stringify(info) });
      if (!ok) recordError("responsive", "check", `${w}px ${JSON.stringify(info)}`);
      await page.screenshot({ path: path.join(OUT, `responsive-${tag}.png`), fullPage: false });
    }
  } catch (error) {
    recordError("responsive", "exception", error && error.stack ? error.stack : error);
  } finally {
    for (const item of bucket) {
      if (item.kind === "requestfailed" && /ERR_ABORTED|net::ERR_ABORTED/.test(item.text)) continue;
      recordError("responsive", item.kind, item.text);
    }
    run.consoleErrors = bucket.length;
    results.runs.push(run);
    await context.close();
  }
}

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch();
  try {
    await runSuite(browser, "desktop", { viewport: { width: 1366, height: 900 }, locale: "fa-IR" });
    await runSuite(browser, "mobile", {
      ...devices["iPhone 13"],
      locale: "fa-IR",
    });
    await runSuite(browser, "reduced-motion", {
      viewport: { width: 1280, height: 860 },
      locale: "fa-IR",
      reducedMotion: "reduce",
    });
    await runResponsiveProbe(browser);
  } finally {
    await browser.close();
  }

  results.finishedAt = new Date().toISOString();
  const fs = await import("node:fs/promises");
  await fs.writeFile(path.join(OUT, "report.json"), JSON.stringify(results, null, 2), "utf-8");
  console.log(JSON.stringify({ ok: results.ok, errors: results.errors.length }, null, 2));
  if (!results.ok) process.exitCode = 1;
}

main();
