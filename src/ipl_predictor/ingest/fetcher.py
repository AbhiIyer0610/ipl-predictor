"""Polite web fetcher.

Respects robots.txt, sends conditional requests (so unchanged pages cost
nothing), and saves each changed page as a raw snapshot. Snapshots stay
local (data/ is gitignored); only extracted facts are ever published.
"""

import json
import httpx
import hashlib
import tomllib
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime, timezone
from urllib.robotparser import RobotFileParser

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SOURCES_FILE = PROJECT_ROOT / "config" / "sources.toml"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
USER_AGENT = "IPLPredictor/0.1 (+https://github.com/AbhiIyer0610/ipl-predictor)"

_robots_cache: dict[str, RobotFileParser] = {}


def load_sources() -> list[dict]:
    """Read the source registry."""
    with open(SOURCES_FILE, "rb") as f:
        return tomllib.load(f)["source"]


def allowed_by_robots(client: httpx.Client, url: str) -> bool:
    """Check the site's robots.txt for our user agent. Fail closed if unreadable."""

    parts = urlparse(url)
    root = f"{parts.scheme}://{parts.netloc}"
    if root not in _robots_cache:
        parser = RobotFileParser()
        try:
            resp = client.get(f"{root}/robots.txt")
            # No robots.txt (404) means no restrictions; other errors block us.
            if resp.status_code == 404:
                parser.parse([])
            elif resp.status_code == 200:
                parser.parse(resp.text.splitlines())
            else:
                parser.disallow_all = True
        except httpx.HTTPError:
            parser.disallow_all = True
        _robots_cache[root] = parser
    return _robots_cache[root].can_fetch(USER_AGENT, url)


def fetch_source(client: httpx.Client, src: dict) -> str:
    """Fetch one source. Returns: new | changed | unchanged | blocked | error."""

    folder = RAW_DIR / src["id"]
    folder.mkdir(parents=True, exist_ok=True)
    meta_file = folder / "latest.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}

    if not allowed_by_robots(client, src["url"]):
        return "blocked"

    # Conditional request: the server replies 304 if nothing changed.
    headers = {}
    if meta.get("etag"):
        headers["If-None-Match"] = meta["etag"]
    if meta.get("last_modified"):
        headers["If-Modified-Since"] = meta["last_modified"]
    try:
        resp = client.get(src["url"], headers=headers)
    except httpx.HTTPError:
        return "error"
    if resp.status_code == 304:
        return "unchanged"
    if resp.status_code != 200:
        return "error"

    digest = hashlib.sha256(resp.content).hexdigest()
    if digest == meta.get("sha256"):
        return "unchanged"

    # Save the snapshot with a UTC timestamp so we can replay history.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (folder / f"{stamp}.html").write_bytes(resp.content)
    status = "changed" if meta else "new"
    meta_file.write_text(json.dumps({
        "etag": resp.headers.get("etag"),
        "last_modified": resp.headers.get("last-modified"),
        "sha256": digest,
        "fetched_at": stamp,
    }))
    return status


if __name__ == "__main__":
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30,
                      follow_redirects=True) as client:
        for source in load_sources():
            print(f"{source['id']:<16} {fetch_source(client, source)}")