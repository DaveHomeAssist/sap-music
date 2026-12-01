#!/usr/bin/env python3
"""Publish the editor content in content/*.json to the public pages.

Connor edits content/artist.json and content/shows.json in Pages CMS. This
script validates them, rewrites the marked regions of index.html
(<!-- content:KEY --> ... <!-- /content:KEY -->), syncs the shared press copy
and text bio, rebuilds the search landing pages, and bumps sitemap dates.

  python3 tools/apply-content.py            apply the content
  python3 tools/apply-content.py --check    exit 1 if the pages are out of date
  python3 tools/apply-content.py --validate only check the content files

Shows are split into Upcoming and Past by today's date in Miami, so a daily
run moves a show to Past once its date has gone by.
"""
import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from press_copy import pdf_fit_problems, press_bio  # noqa: E402

CONTENT = ROOT / 'content'
HOME = ROOT / 'index.html'
PRESS_COPY = ROOT / 'erosyn/02-press-kit/press-copy.json'
PRESS_BIO = ROOT / 'erosyn/02-press-kit/press-bio.md'
SITEMAP = ROOT / 'sitemap.xml'
SEARCH_PAGES = [ROOT / 'music/index.html', ROOT / 'music/scorcher/index.html', ROOT / 'press/index.html']
TIMEZONE = ZoneInfo('America/New_York')

# Fields Connor edits, with their length limits. Email and website are locked:
# bookings depend on the address, and the site URL is the canonical domain.
ARTIST_FIELDS = {'tagline': 80, 'role': 60, 'location': 60, 'bio': 900, 'booking': 400}
LOCKED_FIELDS = ('email', 'website')
SHOW_TITLE_MAX, SHOW_NOTE_MAX, LINK_MAX, MAX_SHOWS = 80, 140, 300, 60
LINK_LABELS = ('Listen', 'Tickets', 'Details', 'RSVP')

# Marker key -> how many times it appears in index.html.
MARKERS = {'tagline': 2, 'location': 2, 'bio': 1, 'shows-desc': 1, 'shows': 1}

WEEKDAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
EXTERNAL_ICON = '<svg class="icon" aria-hidden="true" focusable="false"><use href="#i-external"/></svg>'


class ContentError(Exception):
    """A problem Connor can fix in the editor. The message is shown to him."""


def clean_text(value, label, limit, required=True):
    if value is None:
        value = ''
    if not isinstance(value, str):
        raise ContentError(f'{label} must be text.')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', value):
        raise ContentError(f'{label} contains a hidden control character. Retype it.')
    value = ' '.join(value.split())
    if required and not value:
        raise ContentError(f'{label} is empty. Fill it in.')
    if len(value) > limit:
        raise ContentError(f'{label} is {len(value)} characters; keep it to {limit}.')
    return value


def clean_link(value, label):
    value = clean_text(value, label, LINK_MAX, required=False)
    if not value:
        return ''
    parts = urlsplit(value)
    if parts.scheme != 'https' or not parts.hostname or '.' not in parts.hostname:
        raise ContentError(f'{label} must be a full web address starting with https://')
    if parts.username or parts.password or ' ' in value:
        raise ContentError(f'{label} is not a valid web address.')
    return value


def load_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as error:
        raise ContentError(f'{path.name} is not valid JSON ({error.msg}, line {error.lineno}).') from error


def load_artist():
    data = load_json(CONTENT / 'artist.json')
    if not isinstance(data, dict):
        raise ContentError('artist.json must hold the artist fields.')
    artist = {key: clean_text(data.get(key), key.capitalize(), limit) for key, limit in ARTIST_FIELDS.items()}
    kit = json.loads(PRESS_COPY.read_text(encoding='utf-8'))
    for key in LOCKED_FIELDS:
        if data.get(key, kit[key]) != kit[key]:
            raise ContentError(f'{key.capitalize()} is locked. Ask Dave to change it.')
    return artist


def load_shows(today):
    data = load_json(CONTENT / 'shows.json')
    rows = data.get('shows') if isinstance(data, dict) else None
    if rows is None:
        rows = []
    if not isinstance(rows, list):
        raise ContentError('shows.json must hold a list of shows.')
    if len(rows) > MAX_SHOWS:
        raise ContentError(f'There are {len(rows)} shows; keep it to {MAX_SHOWS}. Remove the oldest ones.')
    shows = []
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ContentError(f'Show {number} is not filled in correctly.')
        title = clean_text(row.get('title'), f'Show {number} venue', SHOW_TITLE_MAX)
        name = f'Show {number} ({title})'
        raw_date = row.get('date')
        if isinstance(raw_date, str):
            raw_date = raw_date.strip()[:10]
        try:
            date = dt.date.fromisoformat(raw_date)
        except (TypeError, ValueError):
            raise ContentError(f'{name} needs a date.') from None
        if not 2000 <= date.year <= 2100:
            raise ContentError(f'{name} has the year {date.year}. Check the date.')
        label = row.get('linkLabel') or ''
        if label and label not in LINK_LABELS:
            raise ContentError(f'{name} link label must be one of: {", ".join(LINK_LABELS)}.')
        shows.append({
            'date': date,
            'title': title,
            'note': clean_text(row.get('note'), f'{name} note', SHOW_NOTE_MAX, required=False),
            'link': clean_link(row.get('link'), f'{name} link'),
            'label': label,
            'upcoming': date >= today,
        })
    upcoming = sorted((s for s in shows if s['upcoming']), key=lambda s: s['date'])
    past = sorted((s for s in shows if not s['upcoming']), key=lambda s: s['date'], reverse=True)
    return upcoming, past


def link_label(show):
    """Upcoming shows keep their label; once a show has passed, ticket links read Details."""
    if show['upcoming']:
        return show['label'] or 'Details'
    return 'Listen' if show['label'] == 'Listen' else 'Details'


def render_show(show):
    date = show['date']
    lines = [
        '                <li class="show">',
        '                  <div class="show__date">',
        f'                    <time datetime="{date.isoformat()}"><span class="show__weekday">{WEEKDAYS[date.weekday()]}</span>'
        f' <span class="show__day">{date.day}</span> <span class="show__month">{MONTHS[date.month - 1]}</span>'
        f' <span class="show__year">{date.year}</span></time>',
        '                  </div>',
        '                  <div class="show__where">',
        f'                    <p class="show__city">{html.escape(show["title"])}</p>',
    ]
    if show['note']:
        lines.append(f'                    <p class="show__venue">{html.escape(show["note"])}</p>')
    lines.append('                  </div>')
    if show['link']:
        lines.append(
            f'                  <a class="ext-link" href="{html.escape(show["link"])}" target="_blank" rel="noopener">'
            f'{link_label(show)}{EXTERNAL_ICON}<span class="visually-hidden"> — {html.escape(show["title"])}'
            ' (opens in a new tab)</span></a>'
        )
    lines.append('                </li>')
    return lines


def render_shows(upcoming, past):
    lines = ['']
    if upcoming:
        lines.append('              <div class="panel__bar"><b>Upcoming</b><span>Live</span></div>')
        lines.append('              <ol class="show-list" id="upcoming-sets">')
        for show in upcoming:
            lines += render_show(show)
        lines.append('              </ol>')
    if past:
        recorded = all(link_label(show) == 'Listen' for show in past)
        lines.append(f'              <div class="panel__bar"><b>Past sets</b><span>{"Recorded" if recorded else "Played"}</span></div>')
        lines.append('              <ol class="show-list" id="past-sets">')
        for show in past:
            lines += render_show(show)
        lines.append('              </ol>')
    if not upcoming:
        lines.append('              <div class="shows-empty" id="shows-empty">')
        lines.append('                <p id="shows-empty-text">No upcoming dates yet.</p>')
        lines.append('              </div>')
    lines.append('              ')
    return '\n'.join(lines)


def shows_desc(upcoming):
    if upcoming:
        return "Here's where to catch me next, then where I've been."
    return "New dates go up here as soon as they're locked in. Until then, here's where I've been."


def replace_marker(page, key, value):
    pattern = re.compile(rf'(<!-- content:{re.escape(key)} -->)(.*?)(<!-- /content:{re.escape(key)} -->)', re.S)
    found = len(pattern.findall(page))
    if found != MARKERS[key]:
        raise RuntimeError(f'index.html has {found} content:{key} markers; expected {MARKERS[key]}.')
    return pattern.sub(lambda match: match[1] + value + match[3], page)


def render_home(page, artist, upcoming, past):
    page = replace_marker(page, 'tagline', html.escape(artist['tagline'], quote=False))
    page = replace_marker(page, 'location', html.escape(artist['location'], quote=False))
    page = replace_marker(page, 'bio', html.escape(artist['bio'], quote=False))
    page = replace_marker(page, 'shows-desc', html.escape(shows_desc(upcoming), quote=False))
    return replace_marker(page, 'shows', render_shows(upcoming, past))


def render_press_copy(artist):
    kit = json.loads(PRESS_COPY.read_text(encoding='utf-8'))
    kit.update(artist)
    return kit, json.dumps(kit, indent=2, ensure_ascii=False) + '\n'


def build_outputs(today):
    """Return {path: new text} for every file the content drives, and the press copy."""
    artist = load_artist()
    upcoming, past = load_shows(today)
    kit, kit_text = render_press_copy(artist)
    problems = pdf_fit_problems(kit)
    if problems:
        raise ContentError(' '.join(problems))
    home = render_home(HOME.read_text(encoding='utf-8'), artist, upcoming, past)
    return {HOME: home, PRESS_COPY: kit_text, PRESS_BIO: press_bio(kit)}, problems is None


def rebuild_search_pages():
    subprocess.run([sys.executable, str(ROOT / 'tools/build-search-pages.py')], check=True)


def bump_sitemap(changed_urls, today):
    if not changed_urls:
        return
    text = SITEMAP.read_text(encoding='utf-8')
    for url in changed_urls:
        pattern = re.compile(rf'(<loc>{re.escape(url)}</loc>\s*<lastmod>)[^<]*(</lastmod>)')
        if not pattern.search(text):
            raise RuntimeError(f'sitemap.xml has no entry for {url}')
        text = pattern.sub(lambda match: match[1] + today.isoformat() + match[2], text)
    SITEMAP.write_text(text, encoding='utf-8')


def apply(today):
    outputs, unmeasured = build_outputs(today)
    before = {path: path.read_text(encoding='utf-8') for path in [HOME, *SEARCH_PAGES]}
    for path, text in outputs.items():
        if path.read_text(encoding='utf-8') != text:
            path.write_text(text, encoding='utf-8')
    rebuild_search_pages()
    changed = [path for path, text in before.items() if path.read_text(encoding='utf-8') != text]
    urls = {HOME: 'https://erosynmusic.com/'}
    urls.update({path: 'https://erosynmusic.com/' + str(path.parent.relative_to(ROOT)) + '/' for path in SEARCH_PAGES})
    bump_sitemap([urls[path] for path in changed], today)
    if unmeasured:
        print('note: ReportLab is not installed, so press-sheet fit was not checked', file=sys.stderr)
    return changed


def check(today):
    """Pass when the committed pages match the content for today or yesterday.

    Yesterday is allowed so the check does not fail in the hours between
    midnight and the daily run that moves passed shows.
    """
    for day in (today, today - dt.timedelta(days=1)):
        outputs, _ = build_outputs(day)
        if all(path.read_text(encoding='utf-8') == text for path, text in outputs.items()):
            break
    else:
        stale = [str(path.relative_to(ROOT)) for path, text in outputs.items() if path.read_text(encoding='utf-8') != text]
        print('Out of date with content/: ' + ', '.join(stale) + '. Run python3 tools/apply-content.py', file=sys.stderr)
        return 1
    return subprocess.run([sys.executable, str(ROOT / 'tools/build-search-pages.py'), '--check']).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='fail if the pages do not match content/')
    mode.add_argument('--validate', action='store_true', help='only validate the content files')
    parser.add_argument('--today', type=dt.date.fromisoformat, help='override today (YYYY-MM-DD) for testing')
    parser.add_argument('--content', type=Path, help='read content files from this folder (with --validate)')
    args = parser.parse_args()
    if args.content:
        if not args.validate:
            parser.error('--content only works with --validate')
        global CONTENT
        CONTENT = args.content
    today = args.today or dt.datetime.now(TIMEZONE).date()
    try:
        if args.validate:
            build_outputs(today)
            print('Content is valid.')
            return 0
        if args.check:
            return check(today)
        changed = apply(today)
    except ContentError as error:
        print(f'CONTENT ERROR: {error}', file=sys.stderr)
        return 2
    print('Updated: ' + (', '.join(str(path.relative_to(ROOT)) for path in changed) or 'nothing (already current)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
