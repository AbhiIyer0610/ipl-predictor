"""Look inside one Cricsheet match file to understand its structure.

This is a throwaway learning script. We read it once, then build the real parser
from what we learn.
"""

import json
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ZIP_PATH = PROJECT_ROOT / "data" / "raw" / "ipl_json.zip"

# A zip file is read like a folder. Each match is one .json file named by its match id.
with zipfile.ZipFile(ZIP_PATH) as archive:
    names = sorted(nm for nm in archive.namelist() if nm.endswith(".json"))
    print(f"{len(names)} match files. First three: {names[:3]}")

    # Open the match in the list and parse its JSON text into Python dicts and lists.
    with archive.open(names[0]) as fh:
        match = json.load(fh)

# A match has two top-level parts: "meta" (about the file), "info" (who/where/when/result)
# and "innings" (the ball-by-ball data).
print("\nTop-level keys:", list(match.keys()))

# "info" holds match details such as teams, venue, toss, outcome and season.
print("\n--- Info ---")
print(json.dumps(match["info"], indent=2)[:1800])

# "innings" is a list. Each innings has overs, and each over has a list of deliveries.
innings = match["innings"][0]
print("\n--- First Innings ---")
print("Batting Team:", innings["team"], "| Overs Recorded:", len(innings["overs"]))

# One delivery (one ball): who batted, who bowled, runs, and any extras or wickets.
first_over = innings["overs"][0]
print("\nFirst Over Number:", first_over["over"])
print("First Ball:", first_over["deliveries"][0])