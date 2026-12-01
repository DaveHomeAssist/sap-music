# CLAUDE.md — SAP Music

Orientation doc for Claude / Claude Code working in this repo.

## Project
**SAP Music**: Standard Acid Procedure. Artist site for a South Florida bass music producer (dubstep, halftime, glitch hop, glitch pop, psy bass). The artist rebranded from SAP to **Erosyn**: the Erosyn site is the homepage (`index.html`), and the retired SAP page redirects to Erosyn.

## Domain
erosynmusic.com (primary). standardacidprocedure.com redirects public pages to the canonical domain. The legacy API hostname remains supported.

## Stack
- Static HTML, no build step for Vercel. Connor's editor content is written into the pages by `tools/apply-content.py` (see **Connor's editor** below). Each live page (`index.html`, `drum-machine.html`, `erosyn/brand.html`) is a standalone single file with its own `<style>` and `<script>`.
- The four files under `css/` (`tokens.css`, `base.css`, `components.css`, `layout.css`) belonged to the retired SAP page. No live page loads them.
- Vanilla JS inline in HTML where needed
- One Vercel function under `api/`: `generate-beat.js` serves the owner-only classifier on the rhythm machine. It accepts requests only from the hosts in its allowlist: `erosynmusic.com`, the legacy domain, the old GitHub Pages host and local development. `tests/api-origin.mjs` checks this and fails if any other file appears under `api/`. The legacy Notion intake (`notion-intake.js`) was retired on 2026-11-27 because nothing called it and a forged `Origin` header was its only gate; a new function needs its own abuse controls and tests.
- Fonts: Orbitron, IBM Plex Mono, Space Grotesk, and Inter, self-hosted as `.woff2` in `fonts/`. The rhythm machine loads Orbitron, IBM Plex Mono, and Space Grotesk from `fonts/fonts.css` (that stylesheet sits beside the files, so its `url()`s resolve no matter which page links it; link it as `fonts/fonts.css`). The homepage and the brand guide declare Inter themselves (`fonts/inter-latin-wght-normal-v5.woff2`, latin, weights 100–900, `font-display: swap`) and do not preload it, because the largest paint is the wordmark. Orbitron, Space Grotesk, and Inter are variable fonts; IBM Plex Mono has one file per weight. No page's CSP allows Google Fonts. The legacy SAP HTML routes now redirect to Erosyn and do not load their old font stylesheets. A font file is cached immutably, so a changed font needs a new filename.

## Deploy
Production at `erosynmusic.com` is served by **Vercel** (Vercel GitHub integration), the canonical host for the site and its `api/` functions (decided 2026-10-01). Pushes to `main` deploy production and PR branches get preview URLs. The repository no longer publishes to GitHub Pages. The Pages setting stays on only so that `davehomeassist.github.io/erosyn-music/` keeps redirecting to the domain; its last build is not served there. The repository was renamed from `sap-music` to `erosyn-music` on 2026-12-01; GitHub redirects the old repository URLs, but the old `davehomeassist.github.io/sap-music/` address no longer resolves. `.vercelignore` keeps repository-only files (agent notes, docs, tests, tools, the old plan) off the site; add any new internal path there, anchored to the root with a leading `/`. `robots.txt` blocks `/api/` and points to `sitemap.xml`, which lists the live indexable pages; add any new public page there and update its `lastmod` when the page changes.

## Key pages
- `index.html`: homepage: the Erosyn rebrand site (formerly SAP). Standalone single file (one `<style>`, one `<script>`, no shared CSS) built as a no-scroll, DAW-style app with hash-routed views. It lives at the root but its assets stay under `erosyn/`, so every asset path carries the `erosyn/` prefix (`erosyn/01-logos/`, `erosyn/02-press-kit/`, `erosyn/web/`, …); keep that prefix on new assets. Missing assets fall back to CSS art. The page loads resized copies from `erosyn/web/` (regenerate them from the pack masters when art changes); modal "Open full file" links point at the masters. The Home and Music views feature Scorcher with verified Spotify, Apple Music and SoundCloud links (see `docs/LAUNCH.md`). The Music view lists the real catalog from soundcloud.com/erosynmusic (cover art saved in `erosyn/web/releases/`) and loads the SoundCloud widget only when a visitor presses Play. The Shows view, the tagline, the location and the press bio come from Connor's editor content (`content/`); do not hand-edit inside `<!-- content:KEY -->` markers. Press contains artist materials, not invented reviews.
- `music/index.html`, `music/scorcher/index.html` and `press/index.html` are crawlable landing pages alongside the DAW views. Regenerate with `python3 tools/build-search-pages.py` after changing the homepage catalog, recording metadata or press copy. Run with `--check` to verify the committed HTML is current. The existing `/#music`, `/#press` and `/#contact` links remain app entry points.
- `sap.html` redirects to `/`; root `brand.html` redirects to `/erosyn/brand.html`. Both have static fallback stubs and permanent Vercel redirects. Preserve old content in Git history only.
- `drum-machine.html` — Erosyn rhythm machine, linked from the Erosyn Music view. It uses the Erosyn palette and wordmark; fonts come from `fonts/fonts.css` (IBM Plex Mono for the UI, Space Grotesk for the BPM readout). It has seven kits (dubstep, grime, dnb, psytrance, electro, hardstyle, rave), and each preset sets its own BPM. The preset keys must match `VALID_PRESETS` in `api/generate-beat.js`. Visitors get the local keyword classifier, with no prompt. The token-protected AI classifier is owner-only: open the page with `?ai` to be asked for the token. Step cells are buttons with `aria-pressed`. On phones (≤560px) each track wraps into two rows of eight with 44px-tall steps and the style and preset rows scroll sideways; in phone landscape (≤500px tall) the controls pack into two rows above one row of sixteen 44px steps. Both fit 390x844 and 844x390 without page scroll; nothing is clipped, so shorter screens still scroll. The Web Audio voices are unchanged from the SAP version.
- `erosyn/index.html` — redirect stub only: sends `/erosyn/` to `/` and keeps the `#view`, so old deep links such as `/erosyn/#music` still work. Do not build here.
- `erosyn/brand.html` — Erosyn brand system v01 guide. Standalone single file; asset paths resolve relative to the page (pack folders sit beside it). Pack Map folder cards link to the GitHub tree view because Vercel serves no directory listings. The Download ZIP button points to a GitHub Release asset (tag `erosyn-pack-v01`), not a file in the repo. When the pack changes, rebuild the zip from the committed tree (the site-only `index.html` and `web/` are excluded) with `git archive --format=zip -9 --prefix=artist-asset-pack/ -o erosyn-artist-asset-pack-v01.zip HEAD:erosyn -- ':!index.html' ':!web'`, then run `gh release upload erosyn-pack-v01 erosyn-artist-asset-pack-v01.zip --clobber`.

## Connor's editor (Pages CMS)
Connor (the artist) edits the site in Pages CMS at app.pagescms.org, signed in by email invite, with no GitHub access needed. `.pages.yml` defines three entries: **Artist** (`content/artist.json`: tagline, role, location, bio, booking; email and website are read-only), **Shows** (`content/shows.json`: date, venue and city, note, link, link button) and a read-only **Publish status** (`content/publish-status.json`).
- Each save commits to `main`. `.github/workflows/publish.yml` then validates the content, runs `tools/apply-content.py`, runs the full test suite, and commits the regenerated pages, which Vercel deploys. Invalid content or a failed check leaves the live site unchanged and writes the reason to Publish status; a failed check also opens a "Connor's edit did not publish" issue. A change to the press copy opens a "Press sheet PDF needs a rebuild" issue, because the PDF keeps its cached `-v01` name and is rebuilt by hand.
- `tools/apply-content.py` rewrites only the regions between `<!-- content:KEY -->` and `<!-- /content:KEY -->` in `index.html` (tagline ×2, location ×2, bio, shows-desc, shows), syncs those fields into `press-copy.json` and `press-bio.md`, rebuilds the search pages, and bumps `sitemap.xml` dates. `--check` fails if the pages are stale (CI runs it through `tests/content.mjs`); `--validate` only checks the content. Shows split into Upcoming and Past by today's date in America/New_York; the workflow's daily run (05:07 UTC) moves passed shows. GitHub pauses scheduled runs after 60 days without repository activity.
- Validation limits live at the top of `apply-content.py`. Links must be https. With ReportLab installed, the bio, booking note, tagline and role line must fit the press-sheet boxes defined in `tools/press_copy.py`; the current bio is close to that limit.
- To test the workflow without touching production, push a content change to another branch and run `gh workflow run publish.yml --ref <branch>`; it commits back to that branch, which Vercel deploys as a preview.

## Press sheet
The source is `erosyn/02-press-kit/press-copy.json`. Build the selectable PDF and Markdown bio with `tools/build-press-sheet.py`; render the PDF to its matching PNG. Update the existing release ZIP when changing pack assets.

## Recent work
- 2026-11-05: Scorcher launch. The homepage and Music view feature the single with verified Spotify, Apple Music and SoundCloud links, and metadata moved to erosynmusic.com (`docs/LAUNCH.md`).
- 2026-11-06: copy pass, completed press sheet, and the SAP pages retired to redirects (`docs/EDITORIAL.md`).
- 2026-11-21: information recheck against SoundCloud, Apple Music and Spotify. The public pages needed no changes. The API allowlists gained erosynmusic.com in pull request 17, and `tests/api-origin.mjs` now guards them (recorded at the end of `docs/LAUNCH.md`).
- 2026-11-30: mobile Lighthouse follow-up. Analytics scripts, immutable caching for versioned files, responsive images, 12px meta text, a standalone MusicGroup, performance dates on the two live sets, social tags, favicon and 180px touch icon, a branded 404, the `sap-music.vercel.app` redirect, self-hosted Inter, hashed scripts, HSTS `includeSubDomains`, and one homepage h1.
- Earlier SAP-era audit work (CSP meta tags, lazy-loaded embeds, the four-file CSS split) is in Git history.

- 2026-12-01: repository renamed from `sap-music` to `erosyn-music`; Connor's Pages CMS editor publishes Artist and Shows edits live through `publish.yml`.

## Follow-ups
- The old SAP HTML pages are retired redirects. Their unused CSS is retained as history-adjacent assets; do not reintroduce the old copy.

## Build / dev
No build for Vercel. After changing `content/`, run `python3 tools/apply-content.py`. Serve the directory statically:
```
python3 -m http.server 8000
```
Then open http://localhost:8000.

## Conventions
- Keep HTML semantic — prefer native elements over ARIA roles.
- Do not reintroduce third-party font CDNs. Vercel Web Analytics and Speed Insights are the analytics exception: each content page loads `/js/vercel-analytics.js`, `/_vercel/insights/script.js`, and `/_vercel/speed-insights/script.js`. They record nothing until Web Analytics and Speed Insights are enabled on the Vercel project.
- `vercel.json` sends the site-wide Content-Security-Policy and security headers (nosniff, `frame-ancestors 'none'`/`X-Frame-Options: DENY`, Referrer-Policy, Permissions-Policy, COOP, HSTS with `includeSubDomains` and no preload). `script-src` is `'self'` plus a sha256 for each inline script; `style-src` still allows `'unsafe-inline'` because the CSS lives in the pages. `connect-src` also allows `https://vitals.vercel-insights.com` and `https://vitals.vercel-analytics.com`. The SoundCloud player is the only framed origin. A new inline script needs its hash added (see `tests/audit.mjs`), and `tests/security.mjs` must still report zero violations; run it with `EROSYN_URL=https://erosynmusic.com` after a deploy to compare the live headers. Versioned `erosyn/` files (names containing `-vNN` before the extension) and `fonts/*.woff2` are cached for a year. Do not put that cache on HTML or on an unversioned file.
- The homepage has one `h1`, the home wordmark (`#home-title`). Every other view title is an `h2` with `data-view-heading`, and headings inside a view stay at `h2` or lower. Controls are at least 44x44 CSS px; inline text links are exempt. `tests/layout.mjs` checks both, the iPhone safe-area insets (CDP emulation) and heading focus after Back, Forward or a typed hash.
- New release cards should follow the existing click-to-play poster pattern; lazy-load any embedded iframes.
- Style each page in its own `<style>` block. Do not add rules to the retired files under `css/`.

## Erosyn homepage (`index.html`): device memory and feedback
- **Device memory is a hint, never a requirement.** Keys: `erosyn:v1` (localStorage: `lastVisit` as a day only, `lastView`, `lastTrack` as a SoundCloud slug, `knownTracks`, and `contact` only when the visitor ticks "Remember me"), `erosyn:draft` (sessionStorage: the unsent message, cleared when the tab closes), and the existing `erosyn-theme`. Go through `readJSON` / `writeJSON` / `remember()`, which swallow storage errors. Data older than 180 days is ignored. "Clear saved data" in Contact removes all three keys and stops saving for the rest of the visit. Preferences stay local. The contact form prepares a mailto draft to Dave-confirmed `erosynmusic@gmail.com` and offers a copy fallback. It never claims delivery or sends in the background. The existing legacy Notion intake is not used by this homepage.
- **Predictions never cause a network request.** The saved track is preselected, never autoplayed; SoundCloud still loads only on Play. The Home resume chip links; it never redirects. "New" means a track slug that wasn't in `knownTracks` on the previous visit, so a first visit marks nothing.
- **Next step** lives next to the view transport in the top bar (`#status-next`, from 768px up), driven by `NEXT_STEPS`; its `data-reason` reuses the form's Book-shortcut handler.
- **iPhone safe areas:** the page uses `viewport-fit=cover`, so the edges are handled by the `--safe-top`, `--safe-right`, `--safe-bottom`, and `--safe-left` tokens (`env(safe-area-inset-*)`, falling back to 0).
  - The shell pads the sides and top.
  - The status row grows by `--safe-bottom`, and the bar pads its content above the home indicator.
  - The phone drawer and its scrim offset by the same tokens.
  - Any new fixed or edge-pinned chrome must use these tokens too.
- **Form keyboard:** Name and Email carry `enterkeyhint="next"`, and a keydown handler makes Enter move to the next field instead of submitting.
- **Motion tokens:** `--t-press` 80ms (press in), `--t-fast` 120ms (release, hover, focus), `--t` 150ms (state change), `--t-feedback` 180ms (shake, confirm, prefill flash); `--ease` for entering, `--ease-exit` for leaving. Keep feedback motion ≤ 180ms and animate only transform, opacity, and colors. Restart one-shot feedback with `pulse(element, className)`. The reduced-motion block cancels every press transform and the shake; add new pressable selectors there too.

## Session naming

Follow [Status Naming](https://github.com/DaveHomeAssist/skills/blob/master/status-naming.md), the canonical authority for the format, emoji registry, phases, time semantics and exceptions.

`<group emoji> | PHASE | Durable Purpose | MM-DD h:mm AM/PM`

The time is the session's creation time in America/New_York and never changes. Status, traffic lights and "→ state" clauses never go in the title, and a status change never triggers a rename. Preserve Dave's manual titles and protected or uncertain sessions. Local instructions extend this rule only through a named, purposeful exception; they do not maintain a competing format.
