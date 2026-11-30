import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve } from 'node:path';
import { chromium } from 'playwright';

const root = process.cwd();
const mime = { '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.avif': 'image/avif', '.xml': 'application/xml' };
const server = createServer(async (req, res) => {
  const path = resolve(root, '.' + new URL(req.url, 'http://localhost').pathname.replace(/\/$/, '/index.html'));
  if (!path.startsWith(root + '/')) return res.writeHead(403).end();
  try {
    const data = await readFile(path);
    res.setHeader('Content-Type', mime[extname(path)] || 'application/octet-stream');
    res.end(data);
  } catch {
    res.writeHead(404).end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = process.env.EROSYN_URL || `http://127.0.0.1:${server.address().port}`;
const site = 'https://erosynmusic.com';
const pages = [
  ['/music/', 'Erosyn music'],
  ['/music/scorcher/', 'Scorcher'],
  ['/press/', 'Erosyn press kit'],
];
const browser = await chromium.launch();
try {
  const context = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const home = await page.goto(origin);
  assert.equal(home.status(), 200);
  for (const [path] of pages) assert.equal(await page.locator(`a[href="${path}"]`).count(), 1);
  const sitemap = await (await context.request.get(origin + '/sitemap.xml')).text();
  const titles = new Set();
  for (const [path, heading] of pages) {
    const response = await page.goto(origin + path);
    assert.equal(response.status(), 200);
    assert.equal(await page.getByRole('heading', { level: 1 }).innerText(), heading);
    assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'), site + path);
    assert.equal(await page.locator('meta[property="og:url"]').getAttribute('content'), site + path);
    assert.ok(await page.locator('meta[name="description"]').getAttribute('content'));
    titles.add(await page.title());
    assert.ok(sitemap.includes(`<loc>${site + path}</loc>`));
    const image = await page.locator('meta[property="og:image"]').getAttribute('content');
    assert.ok((await context.request.get(origin + new URL(image).pathname)).ok());
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (path === '/music/') assert.equal(await page.locator('.catalog li').count(), 11);
    if (path === '/music/scorcher/') {
      const recording = JSON.parse(await page.locator('script[type="application/ld+json"]').textContent());
      assert.equal(recording.url, site + path);
      for (const platform of ['Spotify', 'Apple Music', 'SoundCloud']) {
        assert.ok(await page.getByRole('link', { name: platform, exact: true }).getAttribute('href'));
      }
    }
    if (path === '/press/') {
      const pdf = await page.getByRole('link', { name: 'Press sheet (PDF)' }).getAttribute('href');
      assert.ok((await context.request.get(origin + pdf)).ok());
    }
    console.log(`PASS ${path} loads without JavaScript with self-canonical and sitemap entry`);
  }
  assert.equal(titles.size, pages.length);
} finally {
  await browser.close();
  await new Promise(resolve => server.close(resolve));
}
