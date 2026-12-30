"""The radio stations that LAFVIN kits offer under "Find stations": copies the list from the LAFVIN repo to lafvin/stations.m3u.

  python3 tools/stations.py sync SITE_ROOT

Exit codes: 0 the list here is good (new or unchanged), 2 it could not be fetched, 3 it was REFUSED. In the last two cases
lafvin/stations.m3u stays as it was. The list must pass tools/station_list.py, the same file as in the LAFVIN repo's
tools/lafvin/ (change both together). No page shows it, and no station's address is opened here.
"""
import pathlib
import sys

import pages
from station_list import LIST_MAX, BadStations, read_stations
from store import LIST_URL, _fetch
from store_list import BadList

STATIONS_URL = LIST_URL.replace("apps.json", "stations.m3u")


def sync(root, fetch=_fetch):
    """Returns the exit code and what to say"""
    target = pathlib.Path(root) / "lafvin/stations.m3u"
    try:
        raw = fetch(STATIONS_URL, LIST_MAX)
        count = len(read_stations(raw))
    except pages.Missing as x:
        return 2, f"The station list could not be fetched, the old one stays. {x}"
    except (BadStations, BadList) as x:
        return 3, f"The station list was REFUSED, the old one stays: {x}"
    if target.exists() and target.read_bytes() == raw:
        return 0, f"The station list has not changed ({count} stations)."
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return 0, f"New station list with {count} stations."


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "sync":
        sys.exit(__doc__)
    code, message = sync(sys.argv[2])
    print({0: "", 2: "::warning::", 3: "::error::"}[code] + message)
    sys.exit(code)
