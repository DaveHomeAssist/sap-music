# Erosyn SEO audit | November 30, 2026

Production baseline for [erosynmusic.com](https://erosynmusic.com/), taken before the Scorcher hero update. Scope covers the three sitemap URLs, primary navigation, site-controlled assets and redirects, branded search visibility, metadata, structured data, and mobile delivery. Release and artist facts are sourced in [LAUNCH.md](LAUNCH.md).

## Findings

| Priority | Finding | Evidence and next action |
| --- | --- | --- |
| High | Release, music and press lack independently crawlable pages | Seven views share one HTML response and one canonical. Music and Press link to `#music` and `#press`, and `/music`, `/press` and `/scorcher` return 404. Keep the DAW interface and existing hash links. Publish real HTML at `/music/`, `/music/scorcher/` and `/press/` using the same content sources. Link them with standard anchors, give each page its own canonical, title and description, and add only the live URLs to the sitemap. [Google on URL fragments](https://developers.google.com/search/docs/crawling-indexing/url-structure) |
| High | Search indexing and rankings are unverified | The primary URL returns 200 with `index, follow`. Robots blocks `/api/` and advertises a valid three-URL sitemap. A domain-restricted public search returned no results. Search Console property access was unavailable. Inspect the homepage URL in the domain property, check Google's selected canonical, and review Sitemaps, Page Indexing and the last 28 days of branded impressions. Search visibility and index coverage are separate checks. [Google URL Inspection](https://support.google.com/webmasters/answer/9012289) |
| Medium | Duplicate entry URLs rely on canonical hints or browser redirects | `/index.html` returns 200 with the homepage body. The legacy domain returns 200 and declares the new homepage as canonical. Old GitHub Pages redirects through the legacy domain. HTTPS and www normalize to the apex, and `/sap.html` and `/brand.html` already redirect. Add a permanent `/index.html` redirect. Confirm the intended legacy-domain behavior before switching it to a host redirect. Preserve `/erosyn/#music` and other legacy deep links when changing the current client redirect. [Google on canonicalization](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| Medium | Homepage metadata has the right entities but social art promotes the older warehouse visual | Title and description include Erosyn, Scorcher, Miami bass music, and the SAP alias in the description. The share image loads and is 1920×1080, about 1.33 MB, with matching image alt text. Use a release-specific landscape social card if Scorcher should headline shared links. Add unique Open Graph and X metadata to the drum machine and public brand guide where sharing matters. Use a readable HTML artist or release heading alongside the wordmark when adding dedicated pages. |
| Medium | Structured data identifies Scorcher but uses the generic Music fragment | Homepage JSON-LD has `MusicRecording`, release date, runtime, official art, artist profiles and listening links. The artist object uses `MusicGroup` for a solo artist; that Schema.org type permits a solo musician. Use stable IDs to connect the artist and recording, retain the SAP alias, and point the recording URL at its dedicated page when that page exists. Validate JSON-LD independently and avoid promising a Google rich result for it. [Schema.org MusicGroup](https://schema.org/MusicGroup) |
| Medium | Performance budget needs a measured baseline | Homepage HTML was 236 KB decoded and 47 KB transferred with compression. The old eager warehouse image is about 103 KB. The official 500×500 Scorcher JPG is about 51 KB. The SoundCloud iframe waits for Play. The mobile PageSpeed API returned HTTP 429, so field Core Web Vitals and PageSpeed scores were unavailable. Measure LCP, CLS and INP in Search Console or CrUX when sufficient data exists. If using lab testing, report its configuration separately. [Core Web Vitals](https://web.dev/articles/vitals) |
| Medium | Search relevance can build on verified copy already on the site | Map the homepage to Erosyn and Miami bass music, the release page to Erosyn Scorcher and dubstep, and Press to Erosyn press kit and booking. Include Connor's approved bio, prior SAP name, release credits if confirmed, the verified platform links, and a direct link to the press sheet. Leave Shows out of the sitemap until there is a standalone route with substantive event information. |
| Low | Sitemap and static links are healthy | All three sitemap entries returned 200. All 32 checked site-owned URLs referenced directly in the HTML returned 200 after redirects. The homepage's fragment links resolve to IDs. Each of the 32 homepage image elements includes an alt attribute. The brand guide's placeholder hash links warrant a keyboard and no-JavaScript check if it remains a public search landing page. |
| Follow-up | External profile consistency and acquisition require first-party data | Launch documentation verifies the SoundCloud, Spotify and Apple Music artist and release destinations. Check that those profiles, Instagram, Threads and any promoter listings link back to the canonical domain where supported. Referring domains, search queries, impressions, clicks and listener or booking conversions were outside available data. |

## Scorcher hero lab comparison

Three cold Chromium runs per version at 390×844, with 150 ms simulated network latency, 1.6 Mbps download and 4× CPU throttling. The local server used gzip on both versions. Local lab measurements exclude real visitor data and CDN behavior.

| Metric | Before | Scorcher hero |
| --- | --- | --- |
| Median LCP | 1.88 s | 1.56 s |
| CLS | 0 | 0 |
| Encoded response body bytes during measurement | 305 KB | 253 KB |
| LCP element | Warehouse image | Artist wordmark |

## Verify after implementation

- Confirm each new search landing page returns 200 and contains its main content, title, description and canonical in the initial HTML. Update sitemap entries and accurate `lastmod` values.
- Recheck permanent redirects, existing hash bookmarks, playback and the booking entry point. Confirm the Arrangement remains beside the hero on desktop and below it on phones.
- In Search Console, inspect the homepage and new routes, confirm the selected canonical, and compare discovery and branded queries after recrawl. Use the official artist and release profile links as reference points.


## Implementation follow-up

- Added standalone paths for the catalog, Scorcher, and the press kit. They use self-canonicals, distinct metadata, plain HTML links, and sitemap entries. The DAW views and their original hash links remain available.
- Added a 1200×630 Scorcher share card to the homepage and release page. The original artwork remains square on the page.
- Configured permanent redirects for duplicate HTML paths and public pages on the old SAP host. Its API path remains available for existing clients.
- Added Google's ownership tag for the canonical HTTPS URL-prefix property. Search Console submission and Google-selected canonicals are tracked separately from deployment and crawl checks.

## Production verification | November 30, 2026

- The homepage, catalog, Scorcher and Press URLs returned 200 at their declared canonical URL. The new pages also passed the no-JavaScript browser test. All seven test suites passed in CI.
- The legacy SAP host and duplicate index paths redirect to the canonical site. The old Music and Press bookmarks still open their corresponding DAW views, and the legacy API still responds on its original host.
- Search Console verified the canonical HTTPS URL-prefix property by HTML tag. The sitemap submission reported **Success** and **6 discovered pages**. Homepage URL Inspection reported **URL is on Google**, with the inspected homepage as Google's selected canonical. The indexed snapshot showed a November 25 crawl, and indexing of the new pages has not yet been verified.

## Lighthouse follow-up | November 30, 2026

A mobile lab run of the homepage (96 performance, 100 accessibility, 96 best practices, 100 SEO) led to the fixes in the same-day pull request. Scorcher's structured genre is Dubstep; the artist stays bass music. The AfterJinx and American Grime cards show the performance date. The homepage counts 11 releases. The page has one h1. Meta text that was 10–11px is 12px. Versioned assets are cached immutably, and the wordmark, icon, Scorcher cover, and press portrait have AVIF and WebP srcsets. `sap-music.vercel.app` redirects to the canonical host. Web Analytics and Speed Insights still need to be switched on in the Vercel project.
