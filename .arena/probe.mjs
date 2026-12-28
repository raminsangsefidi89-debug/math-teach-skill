import { JSDOM, VirtualConsole } from "jsdom";

const url = process.argv[2];
const vc = new VirtualConsole();
vc.on("jsdomError", (e) => console.log("JSDOM-ERROR:", e && (e.stack || e.message || String(e))));
vc.on("error", (...a) => console.log("CONSOLE-ERROR:", ...a));
vc.on("warn", (...a) => console.log("CONSOLE-WARN:", ...a));
vc.on("log", (...a) => console.log("CONSOLE-LOG:", ...a));

const dom = await JSDOM.fromURL(url, {
  runScripts: "dangerously",
  resources: "usable",
  pretendToBeVisual: true,
  virtualConsole: vc,
});

await new Promise((r) => setTimeout(r, 6000));
const doc = dom.window.document;
const loaders = [...doc.querySelectorAll(".graph-loading")].map((el) => ({
  hidden: el.hidden,
  text: el.textContent.trim().slice(0, 120),
}));
const boards = [...doc.querySelectorAll("[data-graph]")].map((h) => ({
  type: h.getAttribute("data-graph-type"),
  svg: !!h.querySelector("svg"),
  nodes: h.querySelectorAll("svg *").length,
}));
console.log(JSON.stringify({ loaders, boards }, null, 1));
dom.window.close();
process.exit(0);
