// Exercise compiled files. This server only listens on loopback and serves the selected build.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const types = {
  ".html": "text/html; charset=utf-8", ".mjs": "text/javascript", ".js": "text/javascript",
  ".css": "text/css", ".pdf": "application/pdf", ".svg": "image/svg+xml",
  ".jpg": "image/jpeg", ".png": "image/png", ".woff2": "font/woff2",
};
function serve(root, cf) {
  return http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    let pathname = decodeURIComponent(url.pathname);
    if (cf && pathname.endsWith(".html")) {
      res.writeHead(308, { Location: pathname.replace(/(index)?\.html$/, "") + url.search });
      return res.end();
    }
    if (pathname.endsWith("/")) pathname += "index.html";
    if (cf && ["/en", "/assets/pdf-viewer"].includes(pathname)) pathname += ".html";
    let file = path.join(root, pathname);
    if (!file.startsWith(root + path.sep) || !fs.statSync(file, { throwIfNoEntry: false })?.isFile()) {
      file = path.join(root, "404.html");
      res.statusCode = 404;
    }
    res.setHeader("Content-Type", types[path.extname(file)] || "application/octet-stream");
    res.end(fs.readFileSync(file));
  });
}

async function exerciseViewer(page, language) {
  const original = page.locator(".original-pdf:visible");
  if (!(await original.count())) return;
  const url = await original.evaluate(a => a.href);
  const pdf = await page.request.get(url);
  assert(pdf.ok() && (await pdf.body()).subarray(0, 5).toString() === "%PDF-");
  const viewer = page.frameLocator("#pdf-frame");
  const canvas = viewer.locator("canvas");
  await canvas.waitFor();
  assert.equal(await viewer.locator("html").getAttribute("lang"), language);
  const width = await canvas.evaluate(el => {
    const toolbar = document.getElementById("toolbar");
    if (toolbar.scrollWidth > toolbar.clientWidth || el.width > el.parentElement.clientWidth) {
      throw Error("PDF controls or first page overflow");
    }
    return el.width;
  });
  const next = viewer.locator("#btn-next");
  if (await next.isEnabled()) {
    await next.click();
    await viewer.locator("#page-num").filter({ hasText: /^2 \// }).waitFor();
    await canvas.waitFor();
    await viewer.locator("#btn-prev").click();
    await canvas.waitFor();
  }
  await viewer.locator("#btn-zoomin").click();
  assert(await canvas.evaluate(el => el.width) > width);
  await viewer.locator("#btn-zoomout").click();
  assert(Math.abs(await canvas.evaluate(el => el.width) - width) <= 1);
  const [download] = await Promise.all([page.waitForEvent("download"), viewer.locator("#btn-download").click()]);
  assert.equal(await download.failure(), null);
  assert.equal(download.url(), url);
  const [tab] = await Promise.all([page.waitForEvent("popup"), viewer.locator("#btn-fullscreen").click()]);
  await tab.locator("canvas").waitFor();
  assert.equal(await tab.locator("html").getAttribute("lang"), language);
  await tab.close();
}

async function checkHomepage(page) {
  assert.equal(await page.locator("#about .name:visible").count(), 1);
  assert.equal(await page.locator("#about a, #about button, .profile-actions").count(), 0);
  assert.equal(await page.locator("#education details").count(), 0);
  const ids = await page.locator("main > header, main > section").evaluateAll(nodes => nodes.map(n => n.id));
  const order = ["about", "education", "experience", "skills", "projects", "publications", "contact"];
  assert.deepEqual(ids, order.filter(id => ids.includes(id)));
  assert.deepEqual(await page.locator("#nav-links a").evaluateAll(nodes => nodes.map(a => a.hash.slice(1))), ids);
  assert(await page.locator('#contact a[href^="https://github.com/"]').count() > 0);
}

async function exercise(browser, base, width, cf) {
  const page = await browser.newPage({ viewport: { width, height: 844 }, reducedMotion: "reduce", locale: "zh-CN" });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.setDefaultTimeout(10000);
  try {
    await page.goto(base);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const projects = await page.locator("#projects").count();
    await checkHomepage(page);
    if (process.env.PREVIEW_DIR && cf) await page.screenshot({path: path.join(process.env.PREVIEW_DIR, width + ".png")});
    await page.click("#theme-toggle");
    const theme = await page.locator("html").getAttribute("data-theme");
    if (projects) {
      await page.click('#nav-links a[href="#projects"]');
      await page.locator('#lang-switch[href$="#projects"]').waitFor();
    }
    await page.click("#lang-switch");
    assert.equal(new URL(page.url()).pathname, cf ? "/en" : "/en.html");
    await checkHomepage(page);
    assert.equal(await page.locator("html").getAttribute("data-theme"), theme);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (projects) {
      assert.equal(new URL(page.url()).hash, "#projects");
      await page.locator("#projects .project-title a").first().click();
      assert.equal(await page.locator("html").getAttribute("lang"), "en");
      await page.click("#detail-lang-btn");
      assert.equal(await page.locator("html").getAttribute("lang"), "zh-CN");
      await page.click(".nav-links .detail-zh");
    }
    await page.click('#nav-links a[href="#contact"]');
    assert.equal(new URL(page.url()).hash, "#contact");
    const papers = await page.locator(".pub-title a").evaluateAll(links => links.map(a => a.href));
    for (const href of papers) {
      const target = new URL(href);
      for (const lang of ["zh", "en"]) {
        target.searchParams.set("lang", lang);
        await page.goto(target.href);
        await exerciseViewer(page, lang === "zh" ? "zh-CN" : "en");
        if (process.env.PREVIEW_DIR && width === 320 && cf && await page.locator("#pdf-frame").count()) {
          await page.locator("#pdf-frame").evaluate(f => scrollBy(0, f.getBoundingClientRect().top - 126));
          await page.screenshot({path: path.join(process.env.PREVIEW_DIR, "viewer-" + lang + ".png")});
        }
      }
      if (width === 320 && await page.locator("#pdf-frame").count()) {
        const noJS = await browser.newPage({ javaScriptEnabled: false });
        await noJS.goto(href);
        assert(await noJS.locator(".original-pdf").first().isVisible());
        await noJS.close();
      }
    }
    const missing = await page.goto(base + "/uptime-probe-404-check?lang=en");
    assert.equal(missing.status(), 404);
    await page.click(".nf-btn:visible");
    assert.equal(await page.locator("html").getAttribute("lang"), "en");
    assert.deepEqual(errors, []);
    console.log(cf ? "Cloudflare" : "GitHub", width, "OK");
  } finally {
    await page.close();
  }
}

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true });
  try {
    for (const cf of [false, true]) {
      const server = serve(path.resolve(cf ? "_site_cf" : "_site"), cf);
      await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
      try {
        const base = "http://127.0.0.1:" + server.address().port;
        for (const width of [320, 390, 768, 1440]) await exercise(browser, base, width, cf);
      } finally {
        server.close();
      }
    }
    const offline = await browser.newPage({ offline: true, locale: "zh-CN" });
    await offline.goto(pathToFileURL(path.resolve("portfolio-single-file.html")).href);
    await checkHomepage(offline);
    await offline.click("#lang-toggle");
    await checkHomepage(offline);
    assert.equal(await offline.locator("html").getAttribute("lang"), "en");
    assert(await offline.locator(".avatar img").evaluate(img => img.naturalWidth > 0));
    await offline.click("#theme-toggle");
    assert.equal(await offline.locator("html").getAttribute("data-theme"), "dark");
    console.log("Offline HTML OK");
  } finally {
    await browser.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
