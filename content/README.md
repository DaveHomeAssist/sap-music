# Editor content

Connor edits these files in Pages CMS (`.pages.yml`). Do not edit the pages
they drive by hand; change the JSON here and run:

    python3 tools/apply-content.py

- `artist.json`: tagline, role, location, bio, booking note. Email and website are locked.
- `shows.json`: every show, upcoming or past, in any order.
- `publish-status.json`: written by `.github/workflows/publish.yml`; shown read-only in the editor.
