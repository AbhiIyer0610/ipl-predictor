"""Print a compact outline of each saved snapshot (tables, headings, sample text).
Used once, to decide how each page should be parsed.
"""

import json
from pathlib import Path
from selectolax.lexbor import LexborHTMLParser as HTMLParser

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def latest_snapshot(folder: Path) -> Path:
    """latest.json records the timestamp of the newest saved page."""
    meta = json.loads((folder / "latest.json").read_text())
    return folder / f"{meta['fetched_at']}.html"


def profile(path: Path) -> None:
    html = path.read_bytes().decode("utf-8", errors="replace")
    tree = HTMLParser(html)

    # Scripts and styles are noise, so drop them before reading text.
    for node in tree.css("script, style"):
        node.decompose()

    tables = tree.css("table")
    print(f"  size={path.stat().st_size} bytes, tables={len(tables)}")
    for table in tables[:2]:
        rows = table.css("tr")
        print(f"  table with {len(rows)} rows, first 4:")
        for row in rows[:4]:
            cells = [c.text(strip=True)[:25] for c in row.css("th,td")]
            print("    |", " | ".join(cells))

    headings = [h.text(strip=True)[:50] for h in tree.css("h1,h2,h3")]
    print("  headings:", headings[:10])

    # Show the text right after the first team-name mention.
    body_text = tree.body.text(separator="\n") if tree.body else ""
    lines = [ln.strip() for ln in body_text.splitlines() if ln.strip()]
    for i, line in enumerate(lines):
        if "Super Kings" in line:
            print("  sample text:")
            for sample in lines[i : i + 6]:
                print("    >", sample[:120])
            break


if __name__ == "__main__":
    for folder in sorted(RAW_DIR.iterdir()):
        if (folder / "latest.json").exists():
            print(folder.name)
            profile(latest_snapshot(folder))