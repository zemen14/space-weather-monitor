"""Download real-time space weather data from NOAA SWPC.

Feeds used (public, no API key):

- RTSW solar wind plasma, 1-minute cadence:
  https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json
- RTSW solar wind magnetic field, 1-minute cadence:
  https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json
- NOAA planetary K-index, 3-hour cadence:
  https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json

The RTSW ("real-time solar wind") feeds carry measurements from several
spacecraft at the Sun-Earth L1 point (DSCOVR, ACE, IMAP, and the SOLAR1
composite). Each record has an ``active`` flag marking the spacecraft
SWPC currently designates as the primary real-time source; the analysis
uses only those rows so the time series is a single consistent stream.

Raw downloads are cached under ``data/raw/`` with a UTC timestamp in the
filename so a run can be reproduced later.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FEEDS = {
    "wind": "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json",
    "mag": "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json",
    "kp": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
}

USER_AGENT = "space-weather-monitor/1.0 (research data tool)"


def download(url: str, timeout: int = 60) -> list:
    """Download a JSON feed and return the parsed list of records."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_all(raw_dir: Path) -> dict[str, list]:
    """Download every feed, cache the raw JSON, and return the records.

    Raises the underlying urllib/JSON error if any feed fails; callers
    decide whether to fall back to the bundled sample data.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    data: dict[str, list] = {}
    for name, url in FEEDS.items():
        records = download(url)
        cache_file = raw_dir / f"{name}_{stamp}.json"
        cache_file.write_text(json.dumps(records))
        data[name] = records
    return data
