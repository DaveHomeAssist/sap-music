"""Regenerate the checked-in, static search landing pages after catalog or bio edits."""
import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://erosynmusic.com"
WEB = "/erosyn/web/"
PRESS = "/erosyn/02-press-kit/"
HOME = (ROOT / "index.html").read_text(encoding="utf-8")
KIT = json.loads((ROOT / (PRESS + "press-copy.json").lstrip("/")).read_text(encoding="utf-8"))
RELEASE = KIT["release"]
RECORDING = re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', HOME, re.S)[1]


class Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tracks = []

    def handle_starttag(self, tag, attrs):
        track = dict(attrs)
        if tag == "button" and "data-track" in track:
            self.tracks.append(track)


catalog = Catalog()
catalog.feed(HOME)

CSS = """
  :root { color-scheme: dark; background: #10090e; color: #f4efe7; font: 100%/1.6 system-ui, sans-serif; }
  * { box-sizing: border-box; }
  body { margin: 0; background: radial-gradient(ellipse at 78% 0%, #461321, transparent 65%); }
  a { color: #ffabb5; text-underline-offset: .2em; }
  a:focus-visible { outline: 2px solid #ffabb5; outline-offset: .3rem; }
  img { display: block; max-width: 100%; height: auto; }
  .wrap { width: min(100% - 2rem, 66rem); margin: auto; }
  .site-header, footer { border-block: 1px solid #65404b; }
  .site-header nav { display: flex; align-items: center; flex-wrap: wrap; gap: 0 1.5rem; }
  .site-header a { display: inline-flex; align-items: center; min-height: 48px; }
  [aria-current="page"] { color: #fff; }
  .brand { margin-right: auto; }
  main { padding-block: clamp(1.75rem, 5vw, 4.5rem); }
  h1 { font-size: clamp(2.15rem, 6vw, 4.25rem); line-height: 1.05; letter-spacing: -.045em; margin: 0 0 .75rem; }
  h2 { line-height: 1.2; }
  .eyebrow { color: #ffabb5; letter-spacing: .1em; font: 700 .8rem/1.4 ui-monospace, monospace; }
  .lead { max-width: 64ch; color: #e0cbd1; }
  .split { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); align-items: center; gap: clamp(1.5rem, 4vw, 4rem); }
  .art { width: min(100%, 28rem); border: 1px solid #784653; border-radius: .5rem; }
  .actions { display: flex; flex-wrap: wrap; gap: .65rem; list-style: none; padding: 0; }
  .actions a { display: inline-flex; align-items: center; min-height: 44px; padding: .45rem .85rem; border: 1px solid #945363; border-radius: .35rem; font-weight: 650; }
  .actions a:hover { background: #3e1e29; }
  .catalog { padding-left: 1.5rem; }
  .catalog li { margin-block: .65rem; padding: .65rem .75rem; border-left: 2px solid #a92b42; background: #23121a; overflow-wrap: anywhere; }
  .track-meta { display: block; color: #e0cbd1; font-size: .9rem; }
  footer { padding-block: 1rem; }
  picture { display: contents; }
  @media (max-width: 44rem) { .split { grid-template-columns: 1fr; } .brand { margin-right: .5rem; } }
"""

ANALYTICS = """  <script defer src="/js/vercel-analytics.js"></script>
  <script defer src="/_vercel/insights/script.js"></script>
  <script defer src="/_vercel/speed-insights/script.js"></script>
"""

ARTIST = """  <script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "MusicGroup",
  "@id": "https://erosynmusic.com/#artist",
  "name": "Erosyn",
  "alternateName": ["SAP", "Standard Acid Procedure"],
  "url": "https://erosynmusic.com/",
  "genre": "Bass music",
  "description": "Miami bass music producer and DJ, formerly known as SAP.",
  "sameAs": [
    "https://soundcloud.com/erosynmusic",
    "https://open.spotify.com/artist/4wR3loMCdXnWA2GJBjaBfP",
    "https://music.apple.com/us/artist/erosyn/6821129153",
    "https://www.instagram.com/erosynmusic/",
    "https://www.threads.com/@erosynmusic"
  ]
}
  </script>
"""


def responsive(prefix, widths, fallback, alt, width, height, sizes, extra=""):
    avif = ", ".join(f"{prefix}-{w}-v01.avif {w}w" for w in widths)
    webp = ", ".join(f"{prefix}-{w}-v01.webp {w}w" for w in widths)
    attrs = f' src="{fallback}" alt="{escape(alt)}" width="{width}" height="{height}"'
    if extra:
        attrs += " " + extra
    return (
        "<picture>"
        f'<source type="image/avif" srcset="{avif}" sizes="{sizes}">'
        f'<source type="image/webp" srcset="{webp}" sizes="{sizes}">'
        f"<img{attrs}>"
        "</picture>"
    )


LOGO = responsive(
    WEB + "erosyn-wordmark-white", [160, 320, 480], WEB + "erosyn-wordmark-white-800.png",
    "Erosyn home", 78, 48, "78px",
)


def nav_link(path, label, current):
    active = ' aria-current="page"' if path == current else ""
    return f'<a href="{path}"{active}>{label}</a>'


def page(path, title, description, body, image, image_alt, schema="", share_size=None):
    size_tags = ""
    if share_size:
        width, height = share_size
        size_tags = (f'  <meta property="og:image:width" content="{width}">\n'
                     f'  <meta property="og:image:height" content="{height}">\n')
    return f"""<!doctype html>
<!-- Generated by tools/build-search-pages.py -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#10090e">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{ORIGIN}{path}">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="{WEB}erosyn-icon-red-192.png" type="image/png" sizes="192x192">
  <link rel="apple-touch-icon" href="{WEB}apple-touch-icon-180-v01.png" sizes="180x180">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Erosyn">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{ORIGIN}{path}">
  <meta property="og:image" content="{ORIGIN}{image}">
{size_tags}  <meta property="og:image:alt" content="{escape(image_alt)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(description)}">
  <meta name="twitter:image" content="{ORIGIN}{image}">
  <meta name="twitter:image:alt" content="{escape(image_alt)}">
{schema}{ANALYTICS}  <style>{CSS}  </style>
</head>
<body>
  <header class="site-header">
    <nav class="wrap" aria-label="Primary">
      <a class="brand" href="/">{LOGO}</a>
      {nav_link("/music/", "Music", path)}
      {nav_link("/music/scorcher/", "Scorcher", path)}
      {nav_link("/press/", "Press kit", path)}
      <a href="/#contact">Booking</a>
    </nav>
  </header>
  <main class="wrap">
{body}
  </main>
  <footer><div class="wrap"><a href="/">Erosyn home</a> · {escape(KIT["location"])}</div></footer>
</body>
</html>
"""


def actions(links):
    items = "\n".join(f'          <li><a href="{escape(href)}">{escape(label)}</a></li>' for label, href in links)
    return f'        <ul class="actions">\n{items}\n        </ul>'


share = WEB + "scorcher-social-1200x630.jpg"
share_alt = "Scorcher by Erosyn, with the single artwork"
press_photo = WEB + "erosyn-press-photo-square-1000.jpg"
press_photo_wide = WEB + "erosyn-press-photo-wide-1400.jpg"
listen = actions((label, RELEASE[key]) for label, key in (
    ("Spotify", "spotify"), ("Apple Music", "appleMusic"), ("SoundCloud", "soundcloud")
))
release_body = f"""    <div class="split">
      <div>
        <p class="eyebrow">Dubstep single</p>
        <h1>{escape(RELEASE["title"])}</h1>
        <p class="lead">Erosyn · <time datetime="2026-11-05">{escape(RELEASE["date"])}</time> · {escape(RELEASE["duration"])}</p>
        <p>{escape(RELEASE["title"])} is the debut streaming single from Erosyn, the Miami producer and DJ formerly known as SAP.</p>
{listen}
        <p><a href="/#music">Open the Erosyn player</a> · <a href="/music/">Browse the music catalog</a></p>
      </div>
      {responsive(WEB + "scorcher", [240, 400, 500], WEB + "releases/scorcher.jpg", "Scorcher single cover", 500, 500, "(min-width: 44rem) 28rem, 90vw", 'class="art" fetchpriority="high"')}
    </div>"""

rows = []
for track in catalog.tracks:
    title = escape(track["data-title"])
    url = "/music/scorcher/" if track["data-title"] == RELEASE["title"] else escape(track["data-href"])
    meta = " · ".join(escape(track[f"data-{field}"]) for field in ("type", "date", "runtime"))
    rows.append(f'      <li><a href="{url}">{title}</a><span class="track-meta">{meta}</span></li>')
catalog_body = """    <h1>Erosyn music</h1>
    <p class="lead">Tracks, flips, mixes and live sets from Erosyn, the Miami bass music producer and DJ formerly known as SAP. The catalog streams on SoundCloud.</p>
    <p><a href="/#music">Open the Erosyn player</a> · <a href="/drum-machine.html">Try the rhythm machine</a></p>
    <h2>Tracks, flips and sets</h2>
    <ol class="catalog">
""" + "\n".join(rows) + "\n    </ol>"

downloads = actions([
    ("Press sheet (PDF)", PRESS + "one-sheet/erosyn-one-sheet-press-v01.pdf"),
    ("Text bio", PRESS + "press-bio.md"),
    ("Press photo", PRESS + "photos/erosyn-press-photo-headshot-bw-redrim-square-v01.jpg"),
    ("Promoter artwork and logos", "/erosyn/brand.html"),
])
press_body = f"""    <div class="split">
      <div>
        <h1>Erosyn press kit</h1>
        <p class="lead">{escape(KIT["bio"])}</p>
        <h2>Downloads</h2>
{downloads}
        <h2>Booking and press</h2>
        <p>{escape(KIT["booking"])}</p>
        <p><a href="/#contact">Open the inquiry form</a> · <a href="mailto:{escape(KIT["email"])}">{escape(KIT["email"])}</a></p>
      </div>
      {responsive(WEB + "erosyn-press-photo-square", [480, 800, 1000], press_photo, "Erosyn press portrait", 1000, 1000, "(min-width: 44rem) 28rem, 90vw", 'class="art"')}
    </div>"""

pages = {
    "/music/": page("/music/", "Erosyn Music | Tracks, Flips & DJ Sets",
                    "Explore Scorcher, bass music flips, mixes and live DJ sets from Miami producer Erosyn.", catalog_body, share, share_alt, ARTIST, (1200, 630)),
    "/music/scorcher/": page("/music/scorcher/", "Scorcher by Erosyn | Dubstep Single",
                             "Listen to Scorcher, the dubstep single from Miami producer Erosyn, on Spotify, Apple Music and SoundCloud.",
                             release_body, share, share_alt, f'  <script type="application/ld+json">\n{RECORDING}\n  </script>\n', (1200, 630)),
    "/press/": page("/press/", "Erosyn Press Kit | Miami Bass Producer & DJ",
                    "Download Erosyn’s official artist bio, press sheet, photos and promoter files. Booking and press contact for the Miami bass producer and DJ.",
                    press_body, press_photo_wide, "Erosyn press portrait", ARTIST, (1400, 788)),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that generated files match their sources")
    args = parser.parse_args()
    for route, content in pages.items():
        target = ROOT / route.strip("/") / "index.html"
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                parser.exit(1, f"{target.relative_to(ROOT)} is out of date. Run {Path(__file__).name}.\n")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
