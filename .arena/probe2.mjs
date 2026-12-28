import { JSDOM, VirtualConsole } from "jsdom";

const base = "http://127.0.0.1:8130/lessons/";
const pages = process.argv.slice(2);
let bad = 0;

for (const page of pages) {
  const vc = new VirtualConsole();
  const warns = [];
  vc.on("error", (...a) => warns.push("E:" + a.join(" ")));
  vc.on("warn", (...a) => warns.push("W:" + a.map(String).join(" ").slice(0, 300)));
  vc.on("jsdomError", (e) => warns.push("J:" + String(e && e.message).slice(0, 200)));

  const dom = await JSDOM.fromURL(base + page, {
    runScripts: "dangerously",
    resources: "usable",
    pretendToBeVisual: true,
    virtualConsole: vc,
  });
  await new Promise((r) => setTimeout(r, 3500));
  const doc = dom.window.document;

  // اسلایدرها را حرکت بده و مرحله‌ها را جلو ببر
  const ranges = [...doc.querySelectorAll("input[type=range]")];
  for (const r of ranges) {
    for (const v of [r.max, r.min, String(Math.round((Number(r.max) + Number(r.min)) / 2))]) {
      r.value = v;
      r.dispatchEvent(new dom.window.Event("input", { bubbles: true }));
    }
  }
  const nexts = [...doc.querySelectorAll("[data-chem11trends=next], [data-chem11radius=next], [data-chem11dblock=next], [data-chem11minerals=next], [data-chem11react=next], [data-chem11stoich=next], [data-chem11purity=next], [data-chem11alkanes=next], [data-chem11alkenes=next], [data-chem11petro=next]")];
  for (const b of nexts) for (let i = 0; i < 7; i++) b.click();
  await new Promise((r) => setTimeout(r, 600));

  const loaders = [...doc.querySelectorAll(".graph-loading")].map((el) => ({
    hidden: el.hidden,
    text: el.textContent.trim().slice(0, 80),
  }));
  const nodes = [...doc.querySelectorAll("[data-graph] svg")].map((s) => s.querySelectorAll("*").length);
  const fine = loaders.every((l) => l.hidden === true) && warns.length === 0;
  if (!fine) bad++;
  console.log((fine ? "ok   " : "FAIL ") + page, JSON.stringify({ loaders, nodes, warns: warns.slice(0, 3) }));
  dom.window.close();
}
process.exit(bad ? 1 : 0);
