#!/usr/bin/env node
/**
 * Headless check that /contact/?topic=…#contact-form (and #topic=…) preselects the topic.
 * Run after `python3 build.py`:
 *   node tests/test_contact_topic_preselect.mjs [dist-folder]
 * Requires Google Chrome or Chromium (CHROME can point at the binary). Exit != 0 if a check failed.
 *
 * Optional screenshots (used for previews, not required for the check):
 *   TR_SCREENSHOT_DIR=/path node tests/test_contact_topic_preselect.mjs [dist-folder]
 */
import http from "node:http";
import fs from "node:fs";
import fsp from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const DIST = path.resolve(process.argv[2] || process.env.TR_DIST || path.join(ROOT, "dist"));
const TOPICS = ["error", "outdated", "broken-link", "topic"];
const SHOT_DIR = process.env.TR_SCREENSHOT_DIR || "";
let ok = 0, fail = 0;

function check(name, cond, extra = "") {
  ok += cond ? 1 : 0;
  fail += cond ? 0 : 1;
  console.log((cond ? "PASS  " : "FAIL  ") + name + (!cond && extra ? `  - ${extra}` : ""));
}

function findChrome() {
  const env = process.env.CHROME || process.env.CHROMIUM;
  if (env && fs.existsSync(env)) return env;
  const names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"];
  for (const n of names) {
    try { return execFileSync("which", [n], { encoding: "utf8" }).trim(); } catch {}
  }
  for (const p of ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]) {
    if (fs.existsSync(p)) return p;
  }
  return null;
}

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let d = "";
      res.on("data", (c) => { d += c; });
      res.on("end", () => {
        try { resolve(JSON.parse(d)); } catch (e) { reject(e); }
      });
    }).on("error", reject);
  });
}

function waitPort(url, ms = 15000) {
  const t0 = Date.now();
  return new Promise((resolve, reject) => {
    const tick = () => {
      http.get(url, (res) => { res.resume(); resolve(); }).on("error", () => {
        if (Date.now() - t0 > ms) reject(new Error(`timeout waiting for ${url}`));
        else setTimeout(tick, 80);
      });
    };
    tick();
  });
}

function serve(root) {
  const mime = {
    ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
    ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png",
    ".jpg": "image/jpeg", ".ico": "image/x-icon", ".xml": "application/xml",
    ".txt": "text/plain; charset=utf-8", ".woff2": "font/woff2",
  };
  const server = http.createServer((req, res) => {
    const u = new URL(req.url, "http://127.0.0.1");
    let rel = decodeURIComponent(u.pathname);
    if (rel.endsWith("/")) rel += "index.html";
    const file = path.normalize(path.join(root, rel));
    if (!file.startsWith(root)) { res.writeHead(403); res.end(); return; }
    fs.readFile(file, (err, buf) => {
      if (err) { res.writeHead(err.code === "ENOENT" ? 404 : 500); res.end(); return; }
      res.writeHead(200, { "content-type": mime[path.extname(file)] || "application/octet-stream" });
      res.end(buf);
    });
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({ server, port, url: `http://127.0.0.1:${port}` });
    });
  });
}

class Cdp {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener("open", () => res());
      this.ws.addEventListener("error", (e) => rej(e));
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id != null && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(`${msg.error.message || JSON.stringify(msg.error)}`));
        else resolve(msg.result);
      }
    });
  }
  send(method, params = {}, sessionId) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      const payload = { id, method, params };
      if (sessionId) payload.sessionId = sessionId;
      this.ws.send(JSON.stringify(payload));
    });
  }
  once(method, sessionId, timeout = 20000) {
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => {
        this.ws.removeEventListener("message", handler);
        reject(new Error(`timeout waiting for ${method}`));
      }, timeout);
      const handler = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.method !== method) return;
        if (sessionId && msg.sessionId && msg.sessionId !== sessionId) return;
        clearTimeout(t);
        this.ws.removeEventListener("message", handler);
        resolve(msg.params);
      };
      this.ws.addEventListener("message", handler);
    });
  }
  close() { try { this.ws.close(); } catch {} }
}

async function startChrome(chromeBin, profile, port) {
  const args = [
    "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
    "--no-first-run", "--no-default-browser-check", "--disable-extensions",
    "--disable-background-networking", "--disable-sync", "--disable-component-update",
    "--disable-crash-reporter", "--mute-audio", "--hide-scrollbars",
    "--disable-features=Translate,MediaRouter,DialMediaRouteProvider",
    `--user-data-dir=${profile}`, `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1", "about:blank",
  ];
  const child = spawn(chromeBin, args, { stdio: ["ignore", "ignore", "pipe"] });
  let err = "";
  child.stderr.on("data", (c) => { err += c; });
  try {
    await waitPort(`http://127.0.0.1:${port}/json/version`);
  } catch (e) {
    child.kill("SIGKILL");
    throw new Error(`${e.message}\n${err.slice(-800)}`);
  }
  return child;
}

async function attachPage(browser) {
  const { targetId } = await browser.send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await browser.send("Target.attachToTarget", { targetId, flatten: true });
  await browser.send("Page.enable", {}, sessionId);
  await browser.send("Runtime.enable", {}, sessionId);
  return sessionId;
}

async function navigate(browser, sessionId, url) {
  const loaded = browser.once("Page.loadEventFired", sessionId, 20000);
  await browser.send("Page.navigate", { url }, sessionId);
  await loaded;
}

async function evaluate(browser, sessionId, expression) {
  const r = await browser.send("Runtime.evaluate", {
    expression, returnByValue: true, awaitPromise: true,
  }, sessionId);
  if (r.exceptionDetails) {
    const msg = r.exceptionDetails.exception?.description || r.exceptionDetails.text;
    throw new Error(msg);
  }
  return r.result?.value;
}

async function setViewport(browser, sessionId, width, height, mobile) {
  await browser.send("Emulation.setDeviceMetricsOverride", {
    width, height, deviceScaleFactor: mobile ? 2 : 1, mobile, fitWindow: false,
  }, sessionId);
}

async function screenshotFull(browser, sessionId, width, mobile) {
  await setViewport(browser, sessionId, width, mobile ? 844 : 900, mobile);
  const metrics = await browser.send("Page.getLayoutMetrics", {}, sessionId);
  const size = metrics.cssContentSize || metrics.contentSize;
  const height = Math.min(Math.ceil(size.height) + 8, 16000);
  await setViewport(browser, sessionId, width, height, mobile);
  const { data } = await browser.send("Page.captureScreenshot", {
    format: "png", fromSurface: true, captureBeyondViewport: true,
  }, sessionId);
  return Buffer.from(data, "base64");
}

async function screenshotViewport(browser, sessionId, width, height, mobile) {
  await setViewport(browser, sessionId, width, height, mobile);
  const { data } = await browser.send("Page.captureScreenshot", {
    format: "png", fromSurface: true, captureBeyondViewport: false,
  }, sessionId);
  return Buffer.from(data, "base64");
}

async function screenshotUnion(browser, sessionId, selectors, pad = 16) {
  const box = await evaluate(browser, sessionId, `
    (() => {
      const sels = ${JSON.stringify(selectors)};
      let x = Infinity, y = Infinity, r = 0, b = 0, found = false;
      for (const s of sels) {
        const el = document.querySelector(s);
        if (!el || el.hidden) continue;
        const rec = el.getBoundingClientRect();
        if (!rec.width && !rec.height) continue;
        found = true;
        x = Math.min(x, rec.x + window.scrollX);
        y = Math.min(y, rec.y + window.scrollY);
        r = Math.max(r, rec.x + window.scrollX + rec.width);
        b = Math.max(b, rec.y + window.scrollY + rec.height);
      }
      return found ? { x, y, width: r - x, height: b - y } : null;
    })()
  `);
  if (!box) throw new Error(`no elements ${selectors.join(", ")}`);
  const clip = {
    x: Math.max(0, box.x - pad),
    y: Math.max(0, box.y - pad),
    width: box.width + pad * 2,
    height: box.height + pad * 2,
    scale: 1,
  };
  const { data } = await browser.send("Page.captureScreenshot", {
    format: "png", fromSurface: true, clip, captureBeyondViewport: true,
  }, sessionId);
  return Buffer.from(data, "base64");
}

async function screenshotClip(browser, sessionId, selector, pad = 16) {
  const box = await evaluate(browser, sessionId, `
    (() => {
      const el = document.querySelector(${JSON.stringify(selector)});
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { x: r.x + window.scrollX, y: r.y + window.scrollY, width: r.width, height: r.height };
    })()
  `);
  if (!box) throw new Error(`no element ${selector}`);
  const clip = {
    x: Math.max(0, box.x - pad),
    y: Math.max(0, box.y - pad),
    width: box.width + pad * 2,
    height: box.height + pad * 2,
    scale: 1,
  };
  const { data } = await browser.send("Page.captureScreenshot", {
    format: "png", fromSurface: true, clip, captureBeyondViewport: true,
  }, sessionId);
  return Buffer.from(data, "base64");
}

async function main() {
  if (!fs.existsSync(path.join(DIST, "contact", "index.html"))) {
    console.error(`No built contact page at ${path.join(DIST, "contact", "index.html")}; run the site build first.`);
    process.exit(1);
  }
  const chromeBin = findChrome();
  if (!chromeBin) {
    console.error("Google Chrome or Chromium not found (set CHROME to the binary).");
    process.exit(1);
  }

  const { server, port: sitePort, url: origin } = await serve(DIST);
  const base = `${origin}/contact/`;
  const profile = await fsp.mkdtemp(path.join(os.tmpdir(), "tr-cf-preselect-"));
  const dbg = http.createServer();
  const dbgPort = await new Promise((resolve) => dbg.listen(0, "127.0.0.1", () => {
    const { port } = dbg.address();
    dbg.close(() => resolve(port));
  }));

  let child;
  try {
    child = await startChrome(chromeBin, profile, dbgPort);
    const version = await getJson(`http://127.0.0.1:${dbgPort}/json/version`);
    const browser = new Cdp(version.webSocketDebuggerUrl);
    await browser.ready;
    const sessionId = await attachPage(browser);

    const topicOf = () => evaluate(browser, sessionId, `document.getElementById("cf-category")?.value ?? null`);

    for (const slug of TOPICS) {
      await navigate(browser, sessionId, `${base}?topic=${slug}#contact-form`);
      const got = await topicOf();
      check(`?topic=${slug}#contact-form selects ${slug}`, got === slug, `got ${JSON.stringify(got)}`);
    }
    await navigate(browser, sessionId, `${base}#topic=outdated`);
    let got = await topicOf();
    check("#topic=outdated (no query) selects outdated", got === "outdated", `got ${JSON.stringify(got)}`);

    await navigate(browser, sessionId, `${base}?topic=not-a-topic#contact-form`);
    got = await topicOf();
    check("unknown ?topic= is ignored", got === "", `got ${JSON.stringify(got)}`);

    await navigate(browser, sessionId, base);
    got = await topicOf();
    check("plain /contact/ leaves the topic unset", got === "", `got ${JSON.stringify(got)}`);

    const page = "https://tenantrecipes.com/recipes/copilot-readiness-checklist.html";
    const title = "Copilot readiness checklist";
    const prefill = `${base}?topic=error&page=${encodeURIComponent(page)}&title=${encodeURIComponent(title)}#contact-form`;
    await navigate(browser, sessionId, prefill);
    const pref = await evaluate(browser, sessionId, `({
      topic: document.getElementById("cf-category")?.value ?? null,
      subject: document.getElementById("cf-subject")?.value ?? null,
      aboutHidden: document.getElementById("cf-about")?.hidden ?? true,
      about: document.getElementById("cf-about")?.textContent ?? "",
    })`);
    check("?topic=error&page=&title= selects error", pref.topic === "error", `got ${JSON.stringify(pref)}`);
    check("prefill shows the page title in the about box", !pref.aboutHidden && pref.about.includes(title), JSON.stringify(pref.about));
    check("prefill shows the page URL in the about box", pref.about.includes(page), JSON.stringify(pref.about));
    check("subject is prefilled from the page title", pref.subject === title, `got ${JSON.stringify(pref.subject)}`);

    await navigate(browser, sessionId, `${base}?topic=error&page=${encodeURIComponent("https://evil.example/phish")}&title=${encodeURIComponent(title)}#contact-form`);
    const evil = await evaluate(browser, sessionId, `({
      aboutHidden: document.getElementById("cf-about")?.hidden ?? true,
      about: document.getElementById("cf-about")?.textContent ?? "",
    })`);
    check("off-site ?page= is ignored", evil.aboutHidden || !evil.about.includes("evil.example"), JSON.stringify(evil));

    await navigate(browser, sessionId, base);
    for (const slug of ["sponsorship", "security"]) {
      const got = await evaluate(browser, sessionId, `
        (() => {
          const btn = document.querySelector(${JSON.stringify('.cf-chip[data-topic="' + slug + '"]')});
          if (!btn) return { missing: true };
          btn.click();
          return {
            topic: document.getElementById("cf-category")?.value ?? null,
            pressed: btn.getAttribute("aria-pressed"),
          };
        })()
      `);
      check(`clicking the ${slug} chip selects that topic`, got.topic === slug && got.pressed === "true", JSON.stringify(got));
    }

    if (SHOT_DIR) {
      await fsp.mkdir(SHOT_DIR, { recursive: true });
      await navigate(browser, sessionId, base);
      await fsp.writeFile(path.join(SHOT_DIR, "contact-v2-desktop-above-fold.png"), await screenshotViewport(browser, sessionId, 1440, 900, false));
      await fsp.writeFile(path.join(SHOT_DIR, "contact-v2-desktop-full.png"), await screenshotFull(browser, sessionId, 1440, false));
      await setViewport(browser, sessionId, 1440, 900, false);
      await fsp.writeFile(path.join(SHOT_DIR, "header-nav-desktop.png"), await screenshotClip(browser, sessionId, "header.sh nav", 8));
      await fsp.writeFile(path.join(SHOT_DIR, "contact-v2-mobile-full.png"), await screenshotFull(browser, sessionId, 390, true));
      await setViewport(browser, sessionId, 390, 844, true);
      await evaluate(browser, sessionId, `document.querySelector(".nv-mb")?.click()`);
      await new Promise((r) => setTimeout(r, 250));
      await fsp.writeFile(path.join(SHOT_DIR, "header-nav-mobile-menu.png"), await screenshotUnion(browser, sessionId, ["header.sh nav", "#nv-menu"], 12));
      await evaluate(browser, sessionId, `document.querySelector(".nv-mb")?.click()`);
      const recipe = `${origin}/recipes/copilot-readiness-checklist.html`;
      await navigate(browser, sessionId, recipe);
      await setViewport(browser, sessionId, 1440, 2000, false);
      await fsp.writeFile(path.join(SHOT_DIR, "recipe-report-links-desktop.png"), await screenshotClip(browser, sessionId, ".sf-pg", 24));
      await fsp.writeFile(path.join(SHOT_DIR, "footer-trust-desktop.png"), await screenshotClip(browser, sessionId, "footer.sf", 16));
      await navigate(browser, sessionId, prefill);
      await setViewport(browser, sessionId, 1440, 1600, false);
      await fsp.writeFile(path.join(SHOT_DIR, "contact-prefilled-page-desktop.png"), await screenshotClip(browser, sessionId, "#contact-form", 20));
      await setViewport(browser, sessionId, 390, 2000, true);
      await fsp.writeFile(path.join(SHOT_DIR, "contact-prefilled-page-mobile.png"), await screenshotClip(browser, sessionId, "#contact-form", 16));
      console.log(`screenshots written to ${SHOT_DIR}`);
    }

    browser.close();
  } finally {
    if (child) {
      child.kill("SIGTERM");
      await new Promise((resolve) => {
        const t = setTimeout(() => {
          try { child.kill("SIGKILL"); } catch {}
          resolve();
        }, 2000);
        child.once("exit", () => { clearTimeout(t); resolve(); });
      });
    }
    server.close();
    // Chrome can leave lock files; never fail the run over leftover tmp.
    for (let i = 0; i < 5; i++) {
      try {
        await fsp.rm(profile, { recursive: true, force: true });
        break;
      } catch (err) {
        if (i === 4) break;
        await new Promise((r) => setTimeout(r, 200));
      }
    }
  }

  console.log(`\n${ok} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
