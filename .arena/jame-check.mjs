import { readFileSync, existsSync } from "node:fs";
import { resolve, relative } from "node:path";
import { JSDOM, VirtualConsole } from "jsdom";

const ROOT = resolve(".");
const PAGE = process.argv[2] || "lessons/chem11-ch2-jame.html";
const html = readFileSync(resolve(ROOT, PAGE), "utf8");
const errors = [];
const vc = new VirtualConsole();
vc.on("jsdomError", (e) => {
  const m = e.message || String(e);
  if (/Not implemented|Could not parse CSS/.test(m)) return;
  errors.push("jsdomError: " + m);
});
vc.on("error", (...a) => errors.push("console.error: " + a.join(" ")));
vc.on("warn", (...a) => {
  const m = a.join(" ");
  if (/IntersectionObserver|Canvas|not implemented|css/i.test(m)) return;
  errors.push("console.warn: " + m);
});

const dom = new JSDOM(html, {
  url: "http://localhost:8000/" + PAGE,
  runScripts: "dangerously",
  resources: {
    Fetch(url) {
      throw new Error("unexpected fetch: " + url);
    },
  },
  pretendToBeVisual: true,
  virtualConsole: vc,
});

const { window } = dom;
const { document } = window;

// اینترنت را کامل قطع می‌کنیم؛ اسکریپت‌ها از دیسک می‌آیند.
function loadScript(src) {
  const clean = src.split("?")[0];
  const file = resolve(ROOT, relative(ROOT, resolve(ROOT, PAGE, "..", clean)));
  if (!existsSync(file)) {
    errors.push("script missing: " + clean + " -> " + file);
    return;
  }
  const code = readFileSync(file, "utf8");
  try {
    window.eval(code + "\n//# sourceURL=" + clean);
  } catch (e) {
    errors.push("script error in " + clean + ": " + e.message);
  }
}

// شبیه‌سازی IntersectionObserver ساده؛ jsdom ندارد.
window.IntersectionObserver = class {
  constructor(cb) { this.cb = cb; }
  observe(el) { this.cb([{ isIntersecting: true, target: el }], this); }
  unobserve() {}
  disconnect() {}
};
window.requestAnimationFrame = (fn) => setTimeout(() => fn(window.performance.now()), 16);
window.cancelAnimationFrame = (id) => clearTimeout(id);

// canvas ساختگی تا شبیه‌سازی سرعت واکنش هم اجرا شود
window.HTMLCanvasElement.prototype.getContext = function () {
  const noop = () => {};
  return {
    setTransform: noop, clearRect: noop, fillRect: noop, beginPath: noop,
    arc: noop, fill: noop, createRadialGradient: () => ({ addColorStop: noop }),
    createLinearGradient: () => ({ addColorStop: noop }), stroke: noop,
    moveTo: noop, lineTo: noop, closePath: noop, fillText: noop,
    save: noop, restore: noop, translate: noop, rotate: noop,
  };
};
window.HTMLCanvasElement.prototype.getBoundingClientRect = function () {
  return { width: 640, height: 380, top: 0, left: 0, right: 640, bottom: 380 };
};

window.fetch = () => Promise.reject(new Error("offline"));
for (const script of document.querySelectorAll("script[src]")) {
  loadScript(script.getAttribute("src"));
}

await new Promise((r) => setTimeout(r, 900));
// app.js موتور جست‌وجو را تنبل بار می‌کند؛ دستی اجرا می‌کنیم.
loadScript("../assets/jame.js");
try {
  window.JameUI.init(window.document);
} catch (e) {
  errors.push("JameUI.init: " + e.message);
}
await new Promise((r) => setTimeout(r, 300));

const labs = [...document.querySelectorAll("[data-lab]")].map((el) => el.getAttribute("data-lab"));
const diagrams = [...document.querySelectorAll("[data-out='diagram'], [data-out='bondDiagram'], [data-out='hessDiagram']")].map(
  (el) => el.querySelectorAll("svg").length
);
const bars = [...document.querySelectorAll("[data-out='compare'], [data-out='fuelBars'], [data-out='carbonBars'], [data-out='foodBars']")].map(
  (el) => el.querySelectorAll(".jame-bar").length
);
const q = document.querySelector(".jame-opt");
if (q) q.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
const quizScore = document.querySelector("[data-quiz-score]")?.textContent?.trim();
const calQ = document.querySelector("[data-out='q']")?.textContent?.trim();
const progress = document.querySelector("[data-progress-label]")?.textContent?.trim();

// چرخهٔ دوم: خروج از صفحه و برگشتن (SPA) — باید بی‌خطا و بدون تکرار المان باشد.
try {
  window.JameUI.destroy(document);
} catch (e) {
  errors.push("JameUI.destroy: " + e.message);
}
await new Promise((r) => setTimeout(r, 100));
try {
  window.JameUI.init(window.document);
} catch (e) {
  errors.push("JameUI.init (دوباره): " + e.message);
}
await new Promise((r) => setTimeout(r, 250));
const labsAgain = [...document.querySelectorAll("[data-lab]")].map((el) => el.getAttribute("data-lab"));
const labsAfter = document.querySelectorAll("[data-lab]").length;
const quizAgain = document.querySelector("[data-quiz-score]")?.textContent?.trim();
if (labsAgain.length !== labs.length) errors.push(`چرخهٔ دوم: ${labs.length} آزمایشگاه ← ${labsAgain.length}`);
if (quizAgain !== "امتیاز: ۰ از ۸") errors.push("چرخهٔ دوم: امتیاز کوییز بازنشانی نشد: " + quizAgain);

console.log(
  JSON.stringify(
    { labs, diagrams, bars, quizScore, calQ, progress, labsAfter, quizAgain, errors: errors.slice(0, 12) },
    null,
    1
  )
);
process.exit(errors.length ? 1 : 0);
