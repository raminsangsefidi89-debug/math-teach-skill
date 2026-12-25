#!/usr/bin/env node
/**
 * سرور ایستای محلی برای آزمون‌ها — با پشتیبانی Range (۲۰۶).
 *
 * چرا لازم است: Chromium برای رسانه دو درخواست هم‌زمان می‌زند (سر فایل و، اگر
 * ایندکس ته فایل باشد، دُم فایل). `python3 -m http.server` به Range پاسخ ۲۰۰ با
 * کل فایل می‌دهد، پس جریان رسانه گیر می‌کند و آزمون می‌گوید «ویدیو پخش نمی‌شود»
 * درحالی‌که تقصیر سرور آزمون است، نه سایت. GitHub Pages و Cloudflare هر دو
 * Accept-Ranges: bytes و پاسخ ۲۰۶ می‌دهند؛ این سرور همان رفتار را تقلید می‌کند.
 *
 * اجرا: node tests/serve-site.mjs <port> <root> [prefix]
 *   prefix پیشوند مسیر است تا شکل Pages (زیرمسیر ریپو) بازسازی شود؛
 *   اگر ندهید، ریشه‌ی فعلی مستقیم سرو می‌شود.
 */

import { createServer } from "node:http";
import { createReadStream, promises as fs } from "node:fs";
import { extname, join, normalize, resolve, sep } from "node:path";

const port = Number(process.argv[2] || 8123);
const root = resolve(process.argv[3] || ".");
const prefix = (process.argv[4] || "").replace(/\/+$/, "");

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".mp4": "video/mp4",
  ".m4a": "audio/mp4",
  ".webm": "video/webm",
  ".vtt": "text/vtt; charset=utf-8",
  ".srt": "application/x-subrip; charset=utf-8",
  ".webp": "image/webp",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".txt": "text/plain; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".otf": "font/otf",
  ".map": "application/json; charset=utf-8",
  ".xml": "application/xml; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
};

function relPath(pathname) {
  let p = decodeURIComponent(pathname.split("?")[0].split("#")[0]);
  if (prefix && (p === prefix || p.startsWith(prefix + "/"))) p = p.slice(prefix.length);
  if (p.startsWith("/")) p = p.slice(1);
  return p;
}

const server = createServer(async (req, res) => {
  const close = (code, text) => {
    res.writeHead(code, { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" });
    res.end(text);
  };

  let rel = relPath(new URL(req.url, "http://x").pathname);
  if (rel === "" || rel.endsWith("/")) rel += "index.html";
  const file = normalize(join(root, rel));
  if (file !== root && !file.startsWith(root + sep)) return close(403, "forbidden");

  let stat;
  try {
    stat = await fs.stat(file);
    if (stat.isDirectory()) return close(404, "not found");
  } catch {
    return close(404, "not found");
  }

  const type = TYPES[extname(file).toLowerCase()] || "application/octet-stream";
  const total = stat.size;
  const base = {
    "Content-Type": type,
    "Accept-Ranges": "bytes",
    "Cache-Control": "no-store",
    "Last-Modified": stat.mtime.toUTCString(),
  };

  const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || "");
  if (m && (m[1] !== "" || m[2] !== "")) {
    let start = m[1] === "" ? Math.max(0, total - Number(m[2])) : Number(m[1]);
    let end = m[1] === "" || m[2] === "" ? total - 1 : Math.min(Number(m[2]), total - 1);
    if (Number.isNaN(start) || Number.isNaN(end) || start > end || start >= total) {
      res.writeHead(416, { ...base, "Content-Range": `bytes */${total}` });
      return res.end();
    }
    res.writeHead(206, {
      ...base,
      "Content-Range": `bytes ${start}-${end}/${total}`,
      "Content-Length": end - start + 1,
    });
    createReadStream(file, { start, end }).pipe(res);
    return;
  }

  res.writeHead(200, { ...base, "Content-Length": total });
  createReadStream(file).pipe(res);
});

server.listen(port, "127.0.0.1", () => {
  console.log(`serve-site: http://127.0.0.1:${port}${prefix}/ ← ${root} (Range: 206 پشتیبانی می‌شود)`);
});
