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

        /* دکمهٔ صدا فایل گویندگی‌دار را جای لوپ می‌گذارد. اگر مرورگر کدک آن فایل را
           نداشته باشد (Chromium بستهٔ Playwright H.264 ندارد) باید خودکار به لوپ
           بی‌صدای خودش برگردد و هیرو روی کاور نماند. آزمون هر دو حالت را قبول می‌کند:
           یا فایل صدا پخش می‌شود، یا بازگشت به لوپ تمیز انجام شده باشد. */
        if (name !== "reduced-motion") {
          const soundProbe = await page.evaluate(async () => {
            const host = document.querySelector("[data-hero]");
            const video = document.querySelector("[data-hero-video]");
            const btn = document.querySelector("[data-hero-sound]");
            if (!host || !video || !btn) return { missing: true };
            const beforeSrc = video.currentSrc;
            btn.click();
            await new Promise((r) => setTimeout(r, 2200));
            const fallback = host.getAttribute("data-hero-audio-fallback") === "true";
            return {
              missing: false,
              beforeSrc: beforeSrc.split("/").pop(),
              afterSrc: (video.currentSrc || "").split("/").pop(),
              fallback: fallback,
              srcAttrCleared: video.getAttribute("src") === null,
              staticClass: host.classList.contains("hero--static"),
              muted: video.muted,
              paused: video.paused,
              time: Number(video.currentTime || 0).toFixed(2),
            };
          });
          /* سه حالت پذیرفتنی، دو حالت ردشدنی:
             پذیرفتنی: (الف) فایل صدا پخش شد (b) مرورگر کدک نداشت و بازگشت به لوپ
             انجام شد (پخش، بی‌صدا، src پاک) — یا (ج) زمانه‌ای که خطا هنوز نیامده
             ولی هیرو سالم و در حال پخش است.
             رد: هیرو روی کاور (hero--static)، pause شدن، یا هیچ‌کدام از اینها
             (یعنی کلیک چیزی را سواپ نکرده و آزمون بی‌مصرف است). */
          const audioPlaying =
            soundProbe.fallback === false &&
            /intro\.(mp4|webm)/.test(soundProbe.afterSrc) &&
            soundProbe.muted === false;
          const cleanFallback =
            soundProbe.fallback === true &&
            soundProbe.muted === true &&
            soundProbe.srcAttrCleared === true &&
            /hero-loop/.test(soundProbe.afterSrc);
          const okPlaying =
            !soundProbe.missing &&
            soundProbe.staticClass === false &&
            soundProbe.paused === false &&
            (audioPlaying || cleanFallback);
          check(
            `${name}: هیرو با کلیک روی دکمهٔ صدا نمی‌شکند (پخش صدا یا بازگشت به لوپ)`,
            okPlaying,
            JSON.stringify(soundProbe),
          );
        }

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
    await runMediaProbe(browser);
  } finally {
    await browser.close();
  }

  results.finishedAt = new Date().toISOString();
  const fs = await import("node:fs/promises");
  await fs.writeFile(path.join(OUT, "report.json"), JSON.stringify(results, null, 2), "utf-8");
  console.log(JSON.stringify({ ok: results.ok, errors: results.errors.length }, null, 2));
  if (!results.ok) process.exitCode = 1;
}

/* شرط پایانی رسانه: روی هر صفحه‌ی درسی که تخته‌ی JSXGraph یا ویدیو دارد،
   تخته باید رسم شده باشد و فایل ویدیو باید واقعاً بار و پخش شود.
   فهرست صفحه‌ها از روی فایل‌ها ساخته می‌شود، پس درس تازه خودکار پوشش می‌گیرد. */
async function runMediaProbe(browser) {
  const fs = await import("node:fs/promises");
  const dir = path.resolve("lessons");
  let files = [];
  try {
    files = (await fs.readdir(dir)).filter((f) => f.endsWith(".html"));
  } catch (error) {
    recordError("media", "exception", String(error));
    return;
  }

  let manifest = {};
  try {
    manifest = JSON.parse(await fs.readFile(path.resolve("media/manifest.json"), "utf-8"));
  } catch (error) {
    recordError("media", "check", `manifest.json خوانده نشد: ${error}`);
  }

  const targets = [];
  for (const file of files) {
    if (file.startsWith("_")) continue; // قالب، صفحهٔ منتشرشده نیست
    const text = await fs.readFile(path.join(dir, file), "utf-8");
    if (text.includes("data-graph") || text.includes("data-video-player")) {
      targets.push({
        file,
        key: (text.match(/data-media-key="([^"]+)"/) || [])[1] || null,
      });
    }
  }

  const run = { name: "media", viewport: { width: 1360, height: 900 }, checks: [], roundTrips: 0 };
  const context = await browser.newContext({ viewport: run.viewport, locale: "fa-IR" });
  const page = await context.newPage();
  const bucket = [];
  await collectErrors(page, bucket);
  const check = (label, pass, detail = "") => {
    run.checks.push({ label, pass, detail });
    if (!pass) recordError("media", "check", `${label} ${detail}`);
  };

  try {
    check("صفحه‌های دارای رسانه پیدا شد", targets.length >= 2, targets.join(", "));

    for (const target of targets) {
      const file = target.file;
      const label = file.replace(".html", "");
      const entry = target.key ? manifest[target.key] : null;
      const shouldPlay = !!(entry && entry.available);
      await page.goto(`${BASE}lessons/${file}`, { waitUntil: "load" });
      await page.waitForFunction(
        () => document.body && document.body.dataset.page === "lesson",
        null,
        { timeout: 20000 },
      );
      // کمی فرصت برای ساخت تخته و بارگذاری metadata ویدیو
      await page.waitForTimeout(2200);

      const graph = await page.evaluate(() => {
        const host = document.querySelector("[data-graph]");
        if (!host) return { none: true };
        const svg = host.querySelector("svg");
        const loader = document.querySelector(".graph-loading");
        return {
          type: host.getAttribute("data-graph-type"),
          svg: !!svg,
          nodes: svg ? svg.querySelectorAll("line,path,circle,polygon,text").length : 0,
          box: svg ? (() => { const b = svg.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })() : null,
          loaderShown: loader ? getComputedStyle(loader).display !== "none" : null,
        };
      });
      if (graph.none) {
        check(`${label}: تخته‌ی تعاملی رسم شد`, false, "میز نمودار پیدا نشد");
      } else {
        check(
          `${label}: تخته‌ی ${graph.type} رسم شد`,
          graph.svg && graph.nodes > 8 && graph.box[0] > 120 && graph.box[1] > 80,
          `گره‌ها ${graph.nodes}، اندازه ${graph.box.join("×")}`,
        );
        check(
          `${label}: پیام «در حال آماده‌سازی» پنهان است`,
          graph.loaderShown === false,
          `shown=${graph.loaderShown}`,
        );
      }

      const video = await page.evaluate(async () => {
        const v = document.querySelector("main video:not([data-hero-video])") || document.querySelector("main video");
        if (!v || !v.querySelector("source")) return { none: true };
        const before = { src: v.currentSrc, ready: v.readyState, error: v.error ? v.error.code : null };
        /* توالی رویدادها می‌گوید گیر کجاست: loadstart بدون progress یعنی درخواست
           رسانه بالا نیامده، progress بدون loadedmetadata یعنی فایل خوانده نمی‌شود. */
        const events = [];
        for (const t of ["loadstart", "progress", "loadedmetadata", "loadeddata", "canplay", "stalled", "waiting", "suspend", "error"]) {
          v.addEventListener(t, () => events.push(t + "@" + Math.round(performance.now())));
        }
        try {
          v.muted = true;
          /* page.evaluate هیچ timeoutی ندارد؛ اگر play() معلق بماند کل آزمون
             تا سقف دقیقه‌های رانر گیر می‌کند. پس خودمان سقف می‌گذاریم. */
          before.playResult = await Promise.race([
            v.play().then(() => "playing").catch((err) => "rejected:" + (err && err.name)),
            new Promise((r) => setTimeout(() => r("timeout-3s"), 3000)),
          ]);
          await new Promise((r) => setTimeout(r, 1600));
          v.pause();
        } catch (err) {
          before.playException = String(err && err.message ? err.message : err).slice(0, 160);
        }
        /* [دیباگ موقت] آیا همین فایل webm به‌تنهایی در همین مرورگر پخش می‌شود؟ */
        let probeWebm = "-";
        try {
          const wbSrc = document.querySelector('main video source[type="video/webm"]');
          const wbUrl = wbSrc && (wbSrc.getAttribute("src") || wbSrc.getAttribute("data-src"));
          if (wbUrl) {
            const http = await fetch(wbUrl, { headers: { Range: "bytes=0-2047" } })
              .then((r) => r.status + "/" + (r.headers.get("content-type") || "?"))
              .catch((e) => "fetchfail:" + (e && e.name));
            const el = document.createElement("video");
            el.muted = true;
            el.preload = "auto";
            el.src = wbUrl;
            document.body.appendChild(el);
            const r = await new Promise((res) => {
              const t = setTimeout(() => res("timeout"), 5000);
              el.addEventListener("loadedmetadata", () => { clearTimeout(t); res("meta:" + Math.round(el.duration) + "s"); });
              el.addEventListener("error", () => { clearTimeout(t); res("error:" + (el.error ? el.error.code : "?")); });
            });
            el.remove();
            probeWebm = r + " http=" + http;
          }
        } catch (e) {
          probeWebm = "throw:" + (e && e.message);
        }
        const noteEl = v.closest(".player")?.querySelector(".player__note");
        return {
          probeWebm,
          none: false,
          noteVisible: noteEl ? !noteEl.hidden : null,
          src: v.currentSrc,
          events: events.slice(0, 14),
          networkState: v.networkState,
          bufferedRanges: v.buffered.length,
          preload: v.preload,
          readyBefore: before.ready,
          readyAfter: v.readyState,
          time: v.currentTime,
          duration: v.duration,
          errorCode: v.error ? v.error.code : null,
          playException: before.playException || null,
          playResult: before.playResult || null,
        };
      });
      if (video.none && target.key) {
        check(`${label}: پلیر ویدیو ساخته شد`, false, "میز ویدیو هست اما source ندارد");
      } else if (!video.none) {
        const names = { 1: "ABORTED", 2: "NETWORK", 3: "DECODE", 4: "SRC_NOT_SUPPORTED" };
        const detail =
          `error=${video.errorCode ? names[video.errorCode] || video.errorCode : "none"} ` +
          `ready=${video.readyBefore}→${video.readyAfter} t=${(video.time || 0).toFixed(2)} ` +
          `dur=${video.duration ? Math.round(video.duration) + "s" : "?"} play=${video.playResult || video.playException || "-"} probe=${video.probeWebm || "-"}`;
        if (shouldPlay) {
          check(
            `${label}: فایل ویدیو بار می‌شود و پخش می‌شود`,
            video.errorCode === null && (video.readyAfter || 0) >= 2 && (video.time || 0) > 0.2,
            `${detail} | net=${video.networkState} buf=${video.bufferedRanges} preload=${video.preload} src=${video.src || "خالی"} | events=${(video.events || []).join(",")}`,
          );
          check(
            `${label}: آدرس ویدیو هم‌ریشه است (لینک ریلیز در <video> پخش نمی‌شود)`,
            /\/media\//.test(video.src || ""),
            video.src || "خالی",
          );
        } else {
          // manifest می‌گوید فایل نیست: باید پیام صادقانه بیاید و درخواستی زده نشود
          check(
            `${label}: بدون ویدیوی موجود، پیام «در دسترس نیست» نشان می‌دهد`,
            video.noteVisible === true || !target.key,
            `note=${video.noteVisible} key=${target.key || "-"}`,
          );
        }
      }

      /* فایل کنترل: یک webm از همان media/ بار می‌کنیم. اگر آن کار کرد و فایل این
         درس نه، مشکل از خودِ فایل یا مسیر است؛ اگر کنترل هم خطای کدک داد، آن
         مرورگر اصلاً آن کدک را ندارد و شکست، تقصیر سایت نیست.
         (Chromium بسته‌ی Playwright پشتیبانی اختصاصی H.264/AAC ندارد: فایل‌های
         .mp4 این ریپو با error:4 رد می‌شوند، پس کنترل باید VP8/VP9 باشد.) */
      if (shouldPlay) {
        const control = await page.evaluate(async () => {
          const rootAttr = document.documentElement.getAttribute("data-root") || "../";
          const t = document.createElement("video");
          t.muted = true;
          t.preload = "auto";
          t.src = rootAttr + "media/hero-loop.webm";
          document.body.appendChild(t);
          const got = await new Promise((r) => {
            const timer = setTimeout(() => r("timeout"), 4000);
            t.addEventListener("loadedmetadata", () => {
              clearTimeout(timer);
              r("ok:" + Math.round(t.duration) + "s ready=" + t.readyState);
            });
            t.addEventListener("error", () => {
              clearTimeout(timer);
              r("error:" + (t.error ? t.error.code : "?"));
            });
            t.play().catch(() => {});
          });
          t.pause();
          t.remove();
          return got;
        });
        check(`${label}: فایل کنترل media/hero-loop.webm بار می‌شود`, /^ok:/.test(String(control)), String(control));
      }

      await page.screenshot({ path: path.join(OUT, `media-${label}.png`), fullPage: false });
    }
  } catch (error) {
    recordError("media", "exception", error && error.stack ? error.stack : String(error));
  } finally {
    for (const item of bucket) {
      if (item.kind === "requestfailed" && /ERR_ABORTED/.test(item.text)) continue;
      recordError("media", item.kind, item.text);
    }
    run.consoleErrors = bucket.length;
    results.runs.push(run);
    await context.close();
  }
}

main();
