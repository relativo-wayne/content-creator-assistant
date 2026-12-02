// Opens one clip (index.html) in Chrome, seeks its timeline step by step and reports what is on screen:
// every visible element tagged data-word (when it first shows), every visible text (its box and how long it stays),
// and the box around everything visible. With --shots it also saves stills at the given seconds.
//
//   node probe.mjs <clip dir> <out.json> [--step 0.05] [--shots 0.5,3,7.2 --shot-dir <dir>]
//
// Run with the engine folder's node_modules on NODE_PATH (motion.py does this).
import { createRequire } from "module";
import { pathToFileURL } from "url";
import fs from "fs";
import path from "path";

const require = createRequire(path.join(process.env.CCA_ENGINE || process.cwd(), "package.json"));
const puppeteer = require("puppeteer-core");

const args = process.argv.slice(2);
const clip = path.resolve(args[0]);
const out = path.resolve(args[1]);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const step = parseFloat(opt("--step", "0.05"));
const shots = (opt("--shots", "") || "").split(",").filter(Boolean).map(Number);
const shotDir = opt("--shot-dir", path.join(clip, "stills"));

const chrome = process.env.CCA_CHROME || [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/usr/bin/google-chrome",
].find(p => fs.existsSync(p));
if (!chrome) { console.error("no Chrome found (set CCA_CHROME)"); process.exit(2); }

const html = fs.readFileSync(path.join(clip, "index.html"), "utf8");
const num = (re, d) => { const m = html.match(re); return m ? parseFloat(m[1]) : d; };
const W = num(/data-width="(\d+)"/, 1280), H = num(/data-height="(\d+)"/, 720);
const DUR = num(/data-duration="([\d.]+)"/, 0);

const browser = await puppeteer.launch({ executablePath: chrome, headless: true,
  args: ["--allow-file-access-from-files", "--hide-scrollbars", "--force-device-scale-factor=1"] });
const errors = [];
try {
  const page = await browser.newPage();
  page.on("pageerror", e => errors.push(String(e.message || e)));
  page.on("requestfailed", r => errors.push("missing file: " + r.url()));
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.goto(pathToFileURL(path.join(clip, "index.html")).href, { waitUntil: "load", timeout: 60000 });
  await page.evaluate(() => document.fonts ? document.fonts.ready : null);
  await page.waitForFunction(() => Object.keys(window.__timelines || {}).length > 0, { timeout: 15000 }).catch(() => {});
  const hasTl = await page.evaluate(() => {
    const tls = window.__timelines || {};
    return Object.keys(tls).length > 0;
  });
  if (!hasTl) errors.push("no timeline: window.__timelines[<id>] is not set");

  const sample = (t) => page.evaluate((t) => {
    const tls = window.__timelines || {};
    for (const k in tls) { try { tls[k].seek(t, false); } catch (e) {} }
    const W = window.innerWidth, H = window.innerHeight;
    const seen = (el) => {
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return null;
      let o = 1;
      for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.display === "none" || cs.visibility === "hidden") return null;
        o *= parseFloat(cs.opacity || "1");
      }
      if (o < 0.5) return null;
      return { x0: r.left, y0: r.top, x1: r.right, y1: r.bottom };
    };
    const words = [];
    document.querySelectorAll("[data-word]").forEach(el => { if (seen(el)) words.push(el.getAttribute("data-word")); });
    const texts = [];
    document.querySelectorAll("body *").forEach(el => {
      if (el.closest("[data-pass]")) return;
      const own = Array.from(el.childNodes).filter(n => n.nodeType === 3).map(n => n.textContent).join("").trim();
      if (!own) return;
      const b = seen(el);
      const idEl = el.closest("[data-id]");
      const shown = (el.innerText || own).trim().replace(/\s+/g, " ");
      if (b) texts.push({ text: idEl ? "#" + idEl.getAttribute("data-id") : shown, shown, ...b });
    });
    let box = null;
    // what is drawn: tagged ink, images and canvases, and inside SVGs the shapes themselves (an SVG layer is
    // often the whole canvas, so its own box says nothing)
    const shapes = "path, circle, rect, ellipse, line, polyline, polygon, text, image, use";
    const ink = Array.from(document.querySelectorAll("[data-ink], img, canvas"))
      .concat(Array.from(document.querySelectorAll("svg")).flatMap(s => Array.from(s.querySelectorAll(shapes))))
      .filter(el => !el.closest("defs, pattern, mask, clipPath, filter, marker, symbol"));
    ink.forEach(el => {
      if (el.closest("[data-ground]")) return;
      const b = seen(el);
      if (!b) return;
      box = box ? { x0: Math.min(box.x0, b.x0), y0: Math.min(box.y0, b.y0), x1: Math.max(box.x1, b.x1), y1: Math.max(box.y1, b.y1) } : b;
    });
    texts.forEach(b => { box = box ? { x0: Math.min(box.x0, b.x0), y0: Math.min(box.y0, b.y0), x1: Math.max(box.x1, b.x1), y1: Math.max(box.y1, b.y1) } : { ...b }; });
    return { t, words, texts, box };
  }, t);

  const frames = [];
  for (let t = 0; t <= DUR + 1e-6; t += step) frames.push(await sample(Math.min(+t.toFixed(3), DUR)));
  fs.mkdirSync(shotDir, { recursive: true });
  const saved = [];
  for (const t of shots) {
    await sample(t);
    const f = path.join(shotDir, `t_${t.toFixed(2)}.png`);
    await page.screenshot({ path: f });
    saved.push(f);
  }
  fs.writeFileSync(out, JSON.stringify({ w: W, h: H, dur: DUR, step, errors, frames, shots: saved }));
} finally {
  await browser.close();
}
process.exit(errors.length ? 1 : 0);
