// Static checks for the November 30 site audit: CSP hashes, cache rules,
// analytics snippets, structured data, copy, icons, and the 404 page.
// No browser. The Playwright suites cover behavior.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const config = JSON.parse(await readFile('vercel.json', 'utf8'));
const policy = Object.fromEntries(config.headers.find((entry) => entry.source === '/(.*)').headers
  .map(({ key, value }) => [key.toLowerCase(), value]));
const csp = policy['content-security-policy'];
const scriptSrc = csp.split(';').map((part) => part.trim()).find((part) => part.startsWith('script-src '));

const pages = [
  'index.html',
  'drum-machine.html',
  'erosyn/brand.html',
  'sap.html',
  'brand.html',
  'erosyn/index.html',
  'music/index.html',
  'music/scorcher/index.html',
  'press/index.html',
  '404.html',
];
const hashes = [];
for (const name of pages) {
  const html = await readFile(name, 'utf8');
  for (const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)) {
    const attrs = match[1];
    const type = /type\s*=\s*["']([^"']+)/.exec(attrs);
    const kind = type ? type[1] : 'classic';
    if (!['classic', 'text/javascript', 'application/javascript'].includes(kind)) continue;
    if (/\bsrc\s*=/.test(attrs) && !match[2].trim()) continue;
    hashes.push(createHash('sha256').update(match[2]).digest('base64'));
  }
}
assert.ok(hashes.length >= 6, 'expected the inline page scripts');
for (const hash of hashes) {
  assert.ok(scriptSrc.includes(`'sha256-${hash}'`), `CSP is missing the hash for an inline script (sha256-${hash})`);
}
assert.equal(scriptSrc.includes("'unsafe-inline'"), false);

const versioned = /^\/(?:erosyn\/.+-v\d+|fonts\/.+)\.(?:png|jpe?g|webp|avif|svg|pdf|woff2)$/;
const cache = config.headers.find((entry) => entry.headers.some((header) => header.key === 'Cache-Control'));
assert.equal(cache.source, '/:asset((?:erosyn/.+-v\\d+|fonts/.+)\\.(?:png|jpe?g|webp|avif|svg|pdf|woff2))');
assert.equal(cache.headers[0].value, 'public, max-age=31536000, immutable');
for (const path of [
  '/erosyn/05-live-visuals/flyers/erosyn-flyer-template-11x17-v01.png',
  '/erosyn/web/erosyn-wordmark-white-160-v01.avif',
  '/erosyn/web/apple-touch-icon-180-v01.png',
  '/fonts/inter-latin-wght-normal-v5.woff2',
]) assert.match(path, versioned, path);
for (const path of [
  '/erosyn/web/erosyn-wordmark-white-800.png',
  '/erosyn/web/releases/scorcher.jpg',
  '/fonts/fonts.css',
  '/index.html',
  '/favicon.ico',
  '/404.html',
]) assert.doesNotMatch(path, versioned, `${path} must not be cached forever`);

const hostRedirect = config.redirects.find((rule) => rule.has?.some((item) => item.type === 'host' && item.value === 'sap-music.vercel.app'));
assert.ok(hostRedirect, 'sap-music.vercel.app redirects to the canonical host');
assert.equal(hostRedirect.destination, 'https://erosynmusic.com/:path');
assert.equal(hostRedirect.permanent, true);
assert.equal(config.redirects.some((rule) => rule.has?.some((item) => item.value?.includes('*'))), false);

const live = [
  'index.html', 'drum-machine.html', 'erosyn/brand.html',
  'music/index.html', 'music/scorcher/index.html', 'press/index.html', '404.html',
];
for (const name of live) {
  const html = await readFile(name, 'utf8');
  assert.match(html, /src="\/js\/vercel-analytics\.js"/, name);
  assert.match(html, /src="\/_vercel\/insights\/script\.js"/, name);
  assert.match(html, /src="\/_vercel\/speed-insights\/script\.js"/, name);
}

const profiles = [
  'https://soundcloud.com/erosynmusic',
  'https://open.spotify.com/artist/4wR3loMCdXnWA2GJBjaBfP',
  'https://music.apple.com/us/artist/erosyn/6821129153',
  'https://www.instagram.com/erosynmusic/',
  'https://www.threads.com/@erosynmusic',
];
for (const name of ['index.html', 'music/index.html', 'press/index.html']) {
  const html = await readFile(name, 'utf8');
  assert.match(html, /"@type": "MusicGroup"/, name);
  for (const url of profiles) assert.ok(html.includes(url), `${name} sameAs ${url}`);
}
for (const name of ['index.html', 'music/scorcher/index.html']) {
  const html = await readFile(name, 'utf8');
  assert.match(html, /"@type": "MusicRecording"[\s\S]*?"genre": "Dubstep"/, name);
}

const home = await readFile('index.html', 'utf8');
assert.match(home, />11 releases</);
assert.equal(home.includes('11 tracks'), false);
assert.match(home, /Live set · 29 Dec 2025 · 44:43/);
assert.match(home, /Live set · 11 Jul 2025 · 1:00:43/);
assert.match(home, /data-date="29 Dec 2025"/);
assert.match(home, /data-date="11 Jul 2025"/);
assert.match(home, /@font-face[\s\S]*font-family: Inter[\s\S]*font-display: swap/);
assert.equal(home.includes('fonts.googleapis.com'), false);
assert.equal((home.match(/<h1\b/g) || []).length, 1);
assert.equal((home.match(/<h2 class="view__title"/g) || []).length, 6);

const brand = await readFile('erosyn/brand.html', 'utf8');
assert.match(brand, /property="og:title"/);
assert.match(brand, /name="twitter:card"/);
assert.match(brand, /font-family: Inter[\s\S]*font-display: swap/);
const drum = await readFile('drum-machine.html', 'utf8');
assert.match(drum, /property="og:image:width" content="1200"/);
assert.match(drum, /name="twitter:card" content="summary_large_image"/);
assert.equal(drum.includes('unsafe-inline'), false);

const press = await readFile('press/index.html', 'utf8');
assert.match(press, /property="og:image:width" content="1400"/);
assert.match(press, /property="og:image:height" content="788"/);

const missing = await readFile('404.html', 'utf8');
assert.match(missing, /name="robots" content="noindex"/);
assert.match(missing, /href="\/"/);
assert.match(missing, /That page isn't here/);

const touch = await readFile('erosyn/web/apple-touch-icon-180-v01.png');
assert.equal(touch.readUInt32BE(16), 180);
assert.equal(touch.readUInt32BE(20), 180);
assert.ok(touch.length < 30000, 'apple touch icon stays small');
const ico = await readFile('favicon.ico');
assert.ok(ico.length > 100 && ico.length < 20000);

console.log('PASS audit: hashes, cache, analytics, structured data, copy, icons, 404');
