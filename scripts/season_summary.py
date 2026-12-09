"""Count IPL matches per season to see how far the data goes."""

import json
import zipfile
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ZIP_PATH = PROJECT_ROOT / "data" / "raw" / "ipl_json.zip"

matches_per_season = Counter()  # season label -> number of matches
latest_date = ""  # dates are "YYYY-MM-DD" text, so max() orders them correctly

with zipfile.ZipFile(ZIP_PATH) as archive:
    for name in archive.namelist():
        if not name.endswith(".json"):
            continue  # skip the README and any other non-match files
        with archive.open(name) as fh:
            info = json.load(fh)["info"]  # we only need the "info" section here
        matches_per_season[str(info["season"])] += 1
        latest_date = max(latest_date, info["dates"][0])

print("Matches per season:")
for season, count in sorted(matches_per_season.items()):
    print(f"  {season}: {count}")
print("Total matches:", sum(matches_per_season.values()))
print("Latest match date in the data:", latest_date)