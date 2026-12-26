#!/usr/bin/env node
/**
 * خواندن طول و اندازهٔ واقعی فایل ویدیو بدون هیچ وابستگی.
 *
 * چرا: `media/manifest.json` برای هر درس `duration` و `size` اعلام می‌کند و همین
 * اعداد در متن درس و README هم تکرار می‌شوند. وقتی کسی ویدیو را دوباره می‌سازد
 * (مثلاً گویندگی عوض می‌شود و ۴:۴۱ به ۳:۳۲ می‌رسد) این اعلام‌ها جا می‌مانند.
 * این ماژول طول را مستقیم از سرصفحهٔ کانتینر می‌خواند تا آزمون بتواند اعلام و
 * فایل را با هم مقایسه کند:
 *   - MP4: جعبهٔ `mvhd` (timescale + duration)
 *   - WebM/Matroska: `SegmentInfo` → `TimecodeScale` + `Duration`
 * هیچ دو‌کدک/رمزگشایی‌ای لازم نیست؛ فقط بایت می‌خواند.
 */

import { open, stat } from "node:fs/promises";

/** طول فایل‌های بزرگ را از کل فایل نمی‌خوانیم: سرصفحه کافی است */
const HEAD_BYTES = 1024 * 1024;

function readVint(buf, i) {
  const first = buf[i];
  if (first === undefined) return null;
  let len = 1;
  let mask = 0x80;
  while (len <= 8 && !(first & mask)) {
    mask >>= 1;
    len++;
  }
  if (len > 8 || i + len > buf.length) return null;
  let size = first & (0xff >> len);
  for (let k = 0; k < len - 1; k++) size = size * 256 + buf[i + 1 + k];
  return { size, next: i + len, unknown: size === (2 ** (7 * len) - 1) };
}

function elementId(buf, i) {
  const first = buf[i];
  if (first === undefined) return null;
  let len = 1;
  for (const m of [0x80, 0x40, 0x20, 0x10]) {
    if (first & m) break;
    len++;
  }
  if (len > 4 || i + len > buf.length) return null;
  return { id: buf.subarray(i, i + len).toString("hex"), next: i + len };
}

/** WebM/Matroska: Duration در SegmentInfo (واحدش TimecodeScale است، پیش‌فرض ۱ms) */
function webmDuration(buf) {
  const SEGMENT = "18538067";
  const INFO = "1549a966";
  const SCALE = "2ad7b1";
  const DUR = "4489";

  let scale = 1000000;
  let raw = null;
  const num = (b) => {
    let v = 0;
    for (const x of b) v = v * 256 + x;
    return v;
  };

  // Segment معمولاً اندازهٔ «نامشخص» دارد، پس پایان را از بافر می‌گیریم
  const each = (start, end, fn) => {
    let i = start;
    while (i < end) {
      const id = elementId(buf, i);
      if (!id) return;
      const sz = readVint(buf, id.next);
      if (!sz) return;
      const bs = sz.next;
      const be = sz.unknown ? end : Math.min(bs + sz.size, end);
      fn(id.id, bs, be);
      if (be <= bs) return;
      i = be;
    }
  };

  each(0, buf.length, (id, bs, be) => {
    if (id !== SEGMENT) return;
    each(bs, be, (cid, cbs, cbe) => {
      if (cid !== INFO) return;
      each(cbs, cbe, (did, dbs, dbe) => {
        if (did === SCALE) scale = num(buf.subarray(dbs, dbe));
        else if (did === DUR) {
          const bytes = buf.subarray(dbs, dbe);
          raw = bytes.length === 8 ? bytes.readDoubleBE(0) : bytes.length === 4 ? bytes.readFloatBE(0) : num(bytes);
        }
      });
    });
  });

  if (raw === null) return null;
  return (raw * scale) / 1e9;
}

/** MP4/QuickTime: جعبهٔ mvhd (نسخه ۰ و ۱ هر دو) */
function mp4Duration(buf) {
  const at = buf.indexOf("mvhd");
  if (at < 0) return null;
  const version = buf[at + 4];
  if (version === 1) {
    const timescale = buf.readUInt32BE(at + 4 + 4 + 16);
    const hi = buf.readUInt32BE(at + 4 + 4 + 16 + 4);
    const lo = buf.readUInt32BE(at + 4 + 4 + 16 + 8);
    const duration = hi * 4294967296 + lo;
    return timescale > 0 ? duration / timescale : null;
  }
  const timescale = buf.readUInt32BE(at + 4 + 4 + 8);
  const duration = buf.readUInt32BE(at + 4 + 4 + 12);
  return timescale > 0 ? duration / timescale : null;
}

/**
 * @param {string} file مسیر مطلق فایل
 * @returns {Promise<{seconds: number|null, bytes: number, kind: string}>}
 */
export async function probeMedia(file) {
  let size = 0;
  try {
    size = (await stat(file)).size;
  } catch {
    return { seconds: null, bytes: 0, kind: "missing" };
  }
  const head = await open(file, "r").then(async (h) => {
    const len = Math.min(size, HEAD_BYTES);
    const b = Buffer.alloc(len);
    await h.read(b, 0, len, 0);
    await h.close();
    return b;
  });

  const magic = head.subarray(0, 4).toString("latin1");
  const isWebm = head[0] === 0x1a && head[1] === 0x45 && head[2] === 0xdf && head[3] === 0xa3;
  const isMp4 = magic.slice(4) === "ftyp" || head.subarray(4, 8).toString("latin1") === "ftyp" || head.subarray(4, 8).toString("latin1") === "moov";

  let seconds = null;
  let kind = "نامشخص";
  if (isWebm) {
    kind = "webm";
    seconds = webmDuration(head);
    if (seconds === null) {
      // بعضی فایل‌ها Duration را ندارند؛ از سرریزِ ۱MB اول بیرون نمی‌آید
      const all = await open(file, "r").then(async (h) => {
        const b = Buffer.alloc(size);
        await h.read(b, 0, size, 0);
        await h.close();
        return b;
      });
      seconds = webmDuration(all);
    }
  } else if (isMp4) {
    kind = "mp4";
    seconds = mp4Duration(head);
    if (seconds === null && size > HEAD_BYTES) {
      const all = await open(file, "r").then(async (h) => {
        const b = Buffer.alloc(size);
        await h.read(b, 0, size, 0);
        await h.close();
        return b;
      });
      seconds = mp4Duration(all);
    }
  }
  if (!Number.isFinite(seconds) || seconds <= 0) seconds = null;
  return { seconds, bytes: size, kind };
}

/** "3:32" یا "۰:۵۸" یا "212" → ثانیه؛ ارقام فارسی هم می‌پذیرد */
export function parseClock(text) {
  const t = String(text).replace(/[۰-۹]/g, (d) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(d))).trim();
  const hms = /(\d+):([0-5]\d):([0-5]\d)/.exec(t);
  if (hms) return Number(hms[1]) * 3600 + Number(hms[2]) * 60 + Number(hms[3]);
  const ms = /(\d+):([0-5]\d)/.exec(t);
  if (ms) return Number(ms[1]) * 60 + Number(ms[2]);
  const sec = /^(\d+(?:\.\d+)?)\s*(?:s|sec|second|ثانیه)?$/i.exec(t);
  return sec ? Number(sec[1]) : null;
}

export const MB = 1024 * 1024;
