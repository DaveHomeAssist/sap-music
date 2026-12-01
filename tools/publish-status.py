#!/usr/bin/env python3
"""Write content/publish-status.json, the read-only "Publish status" page in Pages CMS.

  python3 tools/publish-status.py STATE MESSAGE
"""
import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    now = dt.datetime.now(ZoneInfo('America/New_York'))
    stamp = f"{now:%b} {now.day}, {now:%Y}, {now.hour % 12 or 12}:{now:%M} {'AM' if now.hour < 12 else 'PM'} ET"
    status = {'state': sys.argv[1], 'message': ' '.join(sys.argv[2].split()), 'updated': stamp}
    (ROOT / 'content/publish-status.json').write_text(json.dumps(status, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
