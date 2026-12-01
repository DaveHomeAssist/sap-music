/* Connor's editor (DaveHomeAssist/erosyn-editor) publishes only the fields explicitly approved for visitors. */
(() => {
  const endpoint = 'https://davehomeassist.github.io/erosyn-editor/site.json';
  const svg = 'http://www.w3.org/2000/svg';
  const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  const text = (value) => (typeof value === 'string' ? value.trim() : '');

  function safeUrl(value, host) {
    try {
      const url = new URL(text(value));
      if (url.protocol === 'https:' && !url.username && !url.password && (!host || url.hostname === host)) return url.href;
    } catch { /* Keep the static link. */ }
    return '';
  }

  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content) node.textContent = content;
    return node;
  }

  function externalIcon() {
    const icon = document.createElementNS(svg, 'svg');
    icon.setAttribute('class', 'icon');
    icon.setAttribute('aria-hidden', 'true');
    icon.setAttribute('focusable', 'false');
    const use = document.createElementNS(svg, 'use');
    use.setAttribute('href', '#i-external');
    icon.append(use);
    return icon;
  }

  function showRow(show, upcoming) {
    const [year, month, day] = show.date.split('-').map(Number);
    const when = new Date(year, month - 1, day);
    const row = element('li', 'show');
    const date = element('div', 'show__date');
    const time = element('time');
    time.dateTime = show.date;
    time.append(element('span', 'show__weekday', WEEKDAYS[when.getDay()]), ' ',
      element('span', 'show__day', String(day)), ' ',
      element('span', 'show__month', MONTHS[month - 1]), ' ',
      element('span', 'show__year', String(year)));
    date.append(time);
    const where = element('div', 'show__where');
    where.append(element('p', 'show__city', text(show.title)));
    if (text(show.note)) where.append(element('p', 'show__venue', text(show.note)));
    row.append(date, where);
    const href = safeUrl(show.url);
    if (href) {
      const listen = /soundcloud\.com|youtube\.com|mixcloud\.com/.test(new URL(href).hostname);
      const link = element('a', 'ext-link', upcoming ? (listen ? 'Listen' : 'Tickets') : (listen ? 'Listen' : 'Details'));
      link.href = href;
      link.target = '_blank';
      link.rel = 'noopener';
      link.append(externalIcon(), element('span', 'visually-hidden', ` — ${text(show.title)} (opens in a new tab)`));
      row.append(link);
    }
    return row;
  }

  function section(title, label, id, rows, upcoming) {
    const bar = element('div', 'panel__bar');
    bar.append(element('b', '', title), element('span', '', label));
    const list = element('ol', 'show-list');
    list.id = id;
    rows.forEach((show) => list.append(showRow(show, upcoming)));
    return [bar, list];
  }

  function updateShows(shows) {
    const panel = document.querySelector('[data-erosyn="shows"]');
    if (!panel || !Array.isArray(shows)) return;
    const valid = shows.filter((show) => /^\d{4}-\d{2}-\d{2}$/.test(text(show?.date)) && text(show?.title));
    const now = new Date();
    const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const upcoming = valid.filter((show) => show.date >= today).sort((a, b) => a.date.localeCompare(b.date));
    const past = valid.filter((show) => show.date < today).sort((a, b) => b.date.localeCompare(a.date));
    const parts = [];
    if (upcoming.length) parts.push(...section('Upcoming', 'Live', 'upcoming-sets', upcoming, true));
    if (past.length) {
      const recorded = past.every((show) => /soundcloud\.com/.test(safeUrl(show.url)));
      parts.push(...section('Past sets', recorded ? 'Recorded' : 'Played', 'past-sets', past, false));
    }
    if (!upcoming.length) {
      const empty = element('div', 'shows-empty');
      empty.id = 'shows-empty';
      const note = element('p', '', 'No upcoming dates yet.');
      note.id = 'shows-empty-text';
      empty.append(note);
      parts.push(empty);
    }
    panel.replaceChildren(...parts);
    const desc = document.querySelector('[data-erosyn="shows-desc"]');
    if (desc) {
      desc.textContent = upcoming.length
        ? "Here's where to catch me next, then where I've been."
        : "New dates go up here as soon as they're locked in. Until then, here's where I've been.";
    }
  }

  function updateDetails(data) {
    if (data?.schema !== 1) return;
    const artist = data.artist || {};
    for (const key of ['tagline', 'location', 'bio']) {
      if (!text(artist[key])) continue;
      document.querySelectorAll(`[data-erosyn="${key}"]`).forEach((node) => { node.textContent = text(artist[key]); });
    }
    const release = data.release || {};
    for (const [key, host] of [['spotify', 'open.spotify.com'], ['appleMusic', 'music.apple.com'], ['soundcloud', 'soundcloud.com']]) {
      const href = safeUrl(release[key], host);
      if (href) document.querySelectorAll(`[data-erosyn-link="${key}"]`).forEach((link) => { link.href = href; });
    }
    updateShows(data.shows);
  }

  async function loadPublishedDetails() {
    try {
      const response = await fetch(endpoint, { credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-cache' });
      if (response.ok) updateDetails(await response.json());
    } catch {
      // The page's own text and show list remain readable.
    }
  }

  loadPublishedDetails();
})();
