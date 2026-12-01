// Checks the editor pipeline: content/*.json -> tools/apply-content.py -> pages.
// Needs Python 3 only (ReportLab is optional; the press-sheet fit check runs when it is installed).
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const python = process.env.PYTHON || 'python3';
const tool = 'tools/apply-content.py';
const artist = JSON.parse(readFileSync('content/artist.json', 'utf8'));
const shows = JSON.parse(readFileSync('content/shows.json', 'utf8'));

function validate(nextArtist, nextShows) {
  const dir = mkdtempSync(join(tmpdir(), 'erosyn-content-'));
  writeFileSync(join(dir, 'artist.json'), typeof nextArtist === 'string' ? nextArtist : JSON.stringify(nextArtist));
  writeFileSync(join(dir, 'shows.json'), JSON.stringify(nextShows));
  return spawnSync(python, [tool, '--validate', '--content', dir, '--today', '2026-12-01'], { encoding: 'utf8' });
}

function rejects(name, nextArtist, nextShows, message) {
  const result = validate(nextArtist, nextShows);
  assert.equal(result.status, 2, `${name}: expected a content error, got ${result.status}: ${result.stderr}`);
  assert.match(result.stderr, message, `${name}: ${result.stderr}`);
}

const show = (fields) => ({ shows: [{ date: '2027-01-15', title: 'Club Space, Miami', note: '', link: '', linkLabel: 'Tickets', ...fields }] });

assert.equal(validate(artist, shows).status, 0, 'the committed content is valid');
assert.equal(validate(artist, { shows: [] }).status, 0, 'an empty show list is valid');
rejects('empty tagline', { ...artist, tagline: '   ' }, shows, /Tagline is empty/);
rejects('long bio', { ...artist, bio: 'x'.repeat(901) }, shows, /Bio is 901 characters; keep it to 900/);
rejects('locked email', { ...artist, email: 'someone@example.com' }, shows, /Email is locked/);
rejects('broken JSON', '{"tagline": ', shows, /artist.json is not valid JSON/);
rejects('missing date', artist, show({ date: '' }), /Show 1 \(Club Space, Miami\) needs a date/);
rejects('impossible date', artist, show({ date: '2027-02-30' }), /needs a date/);
rejects('far year', artist, show({ date: '2207-01-15' }), /has the year 2207/);
rejects('missing venue', artist, show({ title: '' }), /Show 1 venue is empty/);
rejects('script link', artist, show({ link: 'javascript:alert(1)' }), /must be a full web address starting with https:\/\//);
rejects('plain http link', artist, show({ link: 'http://tickets.example.com/' }), /starting with https:\/\//);
rejects('bare host', artist, show({ link: 'https://localhost/x' }), /starting with https:\/\//);
rejects('unknown label', artist, show({ linkLabel: 'Buy now' }), /link label must be one of/);
rejects('too many shows', artist, { shows: Array.from({ length: 61 }, () => show({}).shows[0]) }, /keep it to 60/);

// Rendering: escaping, Upcoming/Past split and order, and labels after a show passes.
const dir = mkdtempSync(join(tmpdir(), 'erosyn-render-'));
writeFileSync(join(dir, 'artist.json'), JSON.stringify(artist));
writeFileSync(join(dir, 'shows.json'), JSON.stringify({ shows: [
  { date: '2025-07-11', title: 'Old <b>gig</b>', note: '', link: 'https://tickets.example.com/old', linkLabel: 'Tickets' },
  { date: '2027-03-01', title: 'Later & louder', note: 'With "friends"', link: 'https://tickets.example.com/b?x=1&y=2', linkLabel: 'Tickets' },
  { date: '2026-12-01', title: 'Tonight', note: 'Doors 10pm', link: '', linkLabel: '' },
  { date: '2025-12-29', title: 'AfterJinx', note: 'Recorded.', link: 'https://soundcloud.com/erosynmusic/x', linkLabel: 'Listen' },
] }));
const rendered = spawnSync(python, ['-I', '-c', [
  'import importlib.util, sys, datetime as dt, pathlib',
  `spec = importlib.util.spec_from_file_location('apply', '${tool}')`,
  'apply = importlib.util.module_from_spec(spec); spec.loader.exec_module(apply)',
  'apply.CONTENT = pathlib.Path(sys.argv[1])',
  'up, past = apply.load_shows(dt.date(2026, 12, 1))',
  'print(apply.render_shows(up, past))',
].join('\n'), dir], { encoding: 'utf8' });
assert.equal(rendered.status, 0, rendered.stderr);
const out = rendered.stdout;
assert.ok(!out.includes('<b>gig</b>') && out.includes('Old &lt;b&gt;gig&lt;/b&gt;'), 'venue text is escaped');
assert.ok(out.includes('href="https://tickets.example.com/b?x=1&amp;y=2"'), 'link is attribute-escaped');
assert.ok(out.includes('With &quot;friends&quot;'), 'note is escaped');
const upcoming = out.slice(out.indexOf('id="upcoming-sets"'), out.indexOf('id="past-sets"'));
assert.ok(upcoming.indexOf('Tonight') > -1 && upcoming.indexOf('Tonight') < upcoming.indexOf('Later &amp; louder'), "today's show is upcoming and listed first");
assert.ok(!upcoming.includes('Tonight</p>\n                    <p class="show__venue">Doors 10pm</p>\n                  </div>\n                  <a'), 'a show without a link has no link');
const pastPart = out.slice(out.indexOf('id="past-sets"'));
assert.ok(pastPart.indexOf('AfterJinx') < pastPart.indexOf('Old &lt;b&gt;'), 'past shows are newest first');
assert.match(pastPart, /tickets\.example\.com\/old" target="_blank" rel="noopener">Details/, 'a passed ticket link reads Details');
assert.match(out, /<b>Past sets<\/b><span>Played<\/span>/, 'mixed past list is labelled Played');
assert.ok(!out.includes('id="shows-empty"'), 'no empty message when shows are upcoming');

const check = spawnSync(python, [tool, '--check'], { encoding: 'utf8' });
assert.equal(check.status, 0, `committed pages match content/: ${check.stderr}`);
console.log('PASS content editor: validation, escaping, upcoming/past split, committed pages current');
