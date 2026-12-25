#!/usr/bin/env node
/**
 * سرور ایستای محلی با پشتیبانی Range — برای آزمون‌ها.
 *
 * چرا لازم است: `python3 -m http.server` به درخواست Range پاسخ ۲۰۰ با کل فایل
 * می‌دهد، نه ۲۰۶. تگ <video> در Chromium روی چنین سروری منتظر می‌ماند و
 * readyState صفر می‌ماند؛ نتیجه‌اش «ویدیو پخش نمی‌شود»ی است که تقصیر سرور است نه
 * سایت. GitHub Pages (و Cloudflare)Range را پشتیبانی می‌کنند، پس آزمون باید با
 * همان رفتار اجرا شود.
 *
 * اجرا:
 *   node tests/serve-site.mjs <port> <root>
 * آدرس‌ها همان شکل Pages هستند: اگر ریپو را در پوشه‌ای به نام ریپو بگذارید،
 * مسیر /math-teach-skill/… کار می‌کند.
 */

import { createServer } from "node:http";
import { createReadStream, promises as fs } from "node:fs";
import { extname, join, normalize, sep } from "node:path";

const port = Number(process.argv[2] || 8123);
const root = process.argv[3] || process.cwd();

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".mp4": "video/mp4",
  ".webm": "video/webm",
  ".vtt": "text/vtt; charset=utf-8",
  ".srt": "text/plain; charset=utf-8",
  ".webp": "image/webp",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".txt": "text/plain; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".map": "application/json",
  ".xml": "application/xml",
  ".webmanifest": "application/manifest+json",
};

const server = createServer(async (req, res) => {
  const send = (code, body, headers = {}) => {
    res.writeHead(code, { "Cache-Control": "no-store", ...headers });
    res.end(body);
  };

  let pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
  if (pathname.endsWith("/")) pathname += "index.html";
  const file = normalize(join(root, pathname));
  if (!file.startsWith(normalize(root) + sep) && file !== normalize(root)) {
    return send(403, "forbidden");
  }

  let stat;
  try {
    stat = await fs.stat(file);
    if (stat.isDirectory()) return send(404, "not found");
  } catch {
    return send(404, "not found");
  }

  const type = TYPES[extname(file).toLowerCase()] || "application/octet-stream";
  const range = req.headers.range;

  // ۲۰۶ مثل Pages: فقط بایت‌های خواسته‌شده، با Accept-Ranges
  if (range) {
    const m = /^bytes=(\d*)-(\d*)$/.exec(range);
    if (m) {
      const total = stat.size;
      let start = m[1] === "" ? total - Number(m[2] || 0) : Number(m[1]);
      let end = m[1] === "" || m[2] === "" ? total - 1 : Number(m[2]);
      start = Math.max(0, Math.min(start, total - 1));
      end = Math.max(start, Math.min(end, total - 1));
      res.writeHead(206, {
        "Content-Type": type,
        "Accept-Ranges": "bytes",
        "Content-Range": `bytes ${start}-${end}/${total}`,
        "Content-Length": end - start + 1,
        "Cache-Control": "no-store",
      });
      createReadStream(file, { start, end }).pipe(res);
      return;
    }
  }

  res.writeHead(200, {
    "Content-Type": type,
    "Content-Length": stat.size,
    "Accept-Ranges": "bytes",
    "Cache-Control": "no-store",
  });
  createReadStream(file).pipe(res);
});

server.listen(port, "127.0.0.1", () => {
  console.log(`serve-site: http://127.0.0.1:${port}/ ← ${root} (Range پشتیبانی می‌شود)`);
});
