# SAP Music

Artist site for **Erosyn** (formerly **SAP, Standard Acid Procedure**), a South Florida bass music producer and DJ. Live at [erosynmusic.com](https://erosynmusic.com).

- `/` — the Erosyn site (`index.html`; its assets live under `erosyn/`)
- `/music/`, `/music/scorcher/` and `/press/` — standalone catalog, release and press pages
- `/erosyn/brand.html` — Erosyn brand system and artist asset pack
- `/sap.html` redirects to the current Erosyn homepage
- `/erosyn/` redirects to `/`

## Stack
- Static HTML (no build step). Each live page is a single file with its own styles and script.
- Vanilla JS
- Self-hosted fonts under `fonts/`. The homepage and brand guide use Inter (latin, weight axis, `font-display: swap`). The rhythm machine uses IBM Plex Mono and Space Grotesk from `fonts/fonts.css`.
- One Vercel function under `api/` (the rhythm machine's owner-only classifier)
- The files under `css/` belonged to the retired SAP page. No live page loads them.

## Local dev
Serve the directory statically:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

Any other static server works (`npx serve`, `caddy file-server`, etc.).

## Deploy
Production is served by Vercel, the canonical host for the site and its `api/` functions: pushes to `main` deploy `erosynmusic.com`, and PR branches get preview URLs. `standardacidprocedure.com` redirects public pages to the canonical site. `sap-music.vercel.app` redirects there as well; preview hosts are left alone. Unknown URLs use `404.html`. Run `python3 tools/build-search-pages.py` after editing the homepage catalog or press copy. The repository no longer publishes to GitHub Pages.

Versioned files (a `-vNN` name under `erosyn/`, and every `.woff2` under `fonts/`) are cached for a year. HTML, the API, and unversioned files such as `erosyn/web/*.png` are not. Ship a new filename when one of those cached files changes. Rebuild the responsive image derivatives with `python3 tools/build-responsive-images.py` (Pillow, with AVIF support). Web Analytics and Speed Insights are included on the content pages and record visits only after both are enabled on the Vercel project.

## Artist editor

Connor edits the tagline, location, bio, booking note and Shows list in [Pages CMS](https://app.pagescms.org). Each save is checked, applied to the pages by `tools/apply-content.py`, run through the full test suite, and published by `.github/workflows/publish.yml`. The editor's read-only Publish status page tells him whether the save went live. Details are in `CLAUDE.md`.

## Press materials

The current [press sheet](erosyn/02-press-kit/one-sheet/erosyn-one-sheet-press-v01.pdf) has selectable text and clickable links. Its [text bio](erosyn/02-press-kit/press-bio.md) is available separately. Rebuild from `erosyn/02-press-kit/press-copy.json` with `python3 tools/build-press-sheet.py` (ReportLab required), then render its matching PNG preview with Poppler. Retired `/sap.html` and `/brand.html` routes redirect to Erosyn; Git preserves their original content.

## Launch

Scorcher, the new Erosyn single, was released on November 5, 2026. The homepage and Music view feature its verified cover and listening links. Research and scope: [launch record](docs/LAUNCH.md).

## Notable features
- **Click-to-play release cards** — poster art loads first, SoundCloud iframes lazy-load on interaction
- **Press toolkit** — bio, assets, and links for press / venues / promoters
- **Shows** — upcoming and past dates from Connor's editor (`content/shows.json`), sorted by date; booking inquiries prepare an email to `erosynmusic@gmail.com` with a copy fallback
- **Erosyn rhythm machine** — standalone interactive page at `/drum-machine.html`, with dubstep, grime, DnB, psytrance, electro, hardstyle, and rave kits

## Drum machine audio notes
- Built with the browser Web Audio API via `AudioContext`; today all audio is synthesized in the browser.
- Tempo is labeled in BPM and schedules sixteenth note steps with `(60 / BPM / 4) * 1000` milliseconds. Each preset sets its own tempo (for example DnB 174, Electro 128), and changing tempo while playing re-times the loop.
- Noise buffer lengths use `audioContext.sampleRate`, so the generated clap and snare noise durations track the active browser audio device sample rate.
- Synth voice pitches are set with oscillator frequency values in Hz, and envelopes use gain automation against `audioContext.currentTime`.

## Booking regression checks

Install test-only Playwright (`npm install --no-save --package-lock=false playwright@1.63.0`), run `npx playwright install chromium`, then `node tests/booking.mjs`, `node tests/launch.mjs` and `node tests/editorial.mjs`. Each script starts its own static server and checks phone, landscape, desktop and ultrawide layouts in both themes. It validates and inspects email drafts without opening an email client or sending an inquiry. The same checks run for homepage PRs.

`node tests/api-origin.mjs` needs no browser. It confirms that the API functions accept requests from `erosynmusic.com` and the legacy domain, and refuse other sites.
