"""Download ball-by-ball IPL data from Cricsheet.

Cricsheet publishes every match as a JSON file, bundled in one zip per competition.
Data licence: Open Data Commons Attribution (ODC-BY). We must credit Cricsheet
(https://cricsheet.org/licensing/), so we save an ATTRIBUTION.txt next to the download.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

DOWNLOAD_URL = "https://cricsheet.org/downloads/{competition}_json.zip"

# Be polite: tell the server who is calling, so the site owner can see what uses it.
USER_AGENT = "IPLPredictor/0.1 (open-source research project)"

# The credit line the data licence requires us to keep with the data.
ATTRIBUTION = (
    "Data from Cricsheet (https://cricsheet.org), "
    "used under the Open Data Commons Attribution License."
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT_DIR = PROJECT_ROOT / "data" / "raw"

def download_competition(
    competition: str = "ipl",
    out_dir: Path = DEFAULT_OUT_DIR,
    force: bool = False,
) -> Path:
    """Download one competition's zip file and return its path.
    If the file already exists we reuse it (a simple cache), so reruns are fast and
    do not hit the website again. Pass force=True to fetch a fresh copy.
    """

    out_dir.mkdir(parents=True, exist_ok=True)  # create data/raw if it is missing
    target = out_dir / f"{competition}_json.zip"

    if target.exists() and not force:
        print(f"Using cached file: {target}")
        return target

    url = DOWNLOAD_URL.format(competition=competition)
    print(f"Downloading {url} ...")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        target.write_bytes(response.read())  # save the zip's bytes to disk

    # Licence requirement: keep the credit together with the data.
    (out_dir / "ATTRIBUTION.txt").write_text(ATTRIBUTION + "\n", encoding="utf-8")
    print(f"Saved {target} ({target.stat().st_size / 1_000_000:.1f} MB)")
    return target


if __name__ == "__main__":
    download_competition()