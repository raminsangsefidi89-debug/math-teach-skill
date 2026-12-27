import { JSDOM } from "jsdom";
import fs from "node:fs";
const pages = process.argv.slice(2);
const katexSrc = fs.readFileSync("vendor/katex/katex.min.js", "utf8");
const appSrc = fs.readFileSync("assets/app.js", "utf8");
for (const page of pages) {
  const html = fs.readFileSync(page, "utf8");
  const dom = new JSDOM(html, { url: "https://example.com/lessons/x.html", runScripts: "outside-only" });
  dom.window.fetch = () => Promise.reject(new Error("no"));
  try { dom.window.eval(katexSrc); } catch (e) { console.log("katex eval:", e.message); }
  try { dom.window.eval(appSrc); } catch (e) { /* app.js fetch */ }
  const d = dom.window.document;
  const nodes = [...d.querySelectorAll("[data-math]")];
  let ok = 0, errs = [];
  for (const n of nodes) {
    const tex = n.getAttribute("data-math");
    try {
      dom.window.katex.render(tex, n, { throwOnError: true, displayMode: n.classList.contains("math-block") });
      ok++;
    } catch (e) { errs.push([tex, e.message]); }
  }
  console.log(`${page}: rendered=${ok}/${nodes.length} errors=${errs.length}`);
  for (const [t, m] of errs.slice(0, 6)) console.log("   ✗", JSON.stringify(t).slice(0, 90), "→", m.slice(0, 70));
}
