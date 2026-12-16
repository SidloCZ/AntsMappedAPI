"""
Option 2A: static flat-file JSON API, served by GitHub Pages from docs/.

Writes the following tree (compact JSON, deterministic order) from data/ant_distribution.db:

  docs/api/v1/
    index.json                    all taxa and genera with rank and region counts
    bentities.json                names of all 546 GABI regions (bentity2)
    citations.json                same payload as GET /api/v1/citations
    species/Lasius_niger.json     species or subspecies distribution (same shape as GET /api/v1/distribution/...)
    genus/Formica.json            genus distribution aggregated over all its taxa

After pushing, files are available at:
  https://sidlocz.github.io/AntsMappedAPI/api/v1/species/Lasius_niger.json

Run from anywhere:  python option_2a_github_pages/export_static_api.py
"""

import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from services.antmaps.citations import CITATIONS, SOURCES  # noqa: E402
from services.antmaps.database import get_genus_distribution  # noqa: E402

DB_PATH = ROOT_DIR / "data" / "ant_distribution.db"
BENTITIES_PATH = ROOT_DIR / "data" / "bentities_geometry.json"
OUT_DIR = ROOT_DIR / "docs" / "api" / "v1"


def _write(path: Path, payload) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=False),
        encoding="utf-8",
    )


def export_api() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")

    # Start from an empty output folder so removed taxa do not linger.
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    (OUT_DIR / "species").mkdir(parents=True)
    (OUT_DIR / "genus").mkdir(parents=True)

    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT species, rank, bentity, status FROM species_distribution ORDER BY species, bentity"
        ).fetchall()

    taxa: dict[str, dict] = {}
    for name, rank, bentity, status in rows:
        entry = taxa.setdefault(name, {"rank": rank, "regions": {}})
        entry["regions"][bentity] = status

    # 1. Species and subspecies
    for name, entry in taxa.items():
        _write(
            OUT_DIR / "species" / f"{name.replace(' ', '_')}.json",
            {
                "species": name,
                "rank": entry["rank"],
                "total_regions": len(entry["regions"]),
                "regions": entry["regions"],
                "citation_required": True,
                "sources": SOURCES,
            },
        )

    # 2. Genera (same status priority as GET /map/genus/...)
    genera = sorted({name.split()[0] for name in taxa})
    genus_counts = {}
    for genus in genera:
        dist = get_genus_distribution(genus) or {}
        regions = dict(sorted(dist.items()))
        genus_counts[genus] = len(regions)
        _write(
            OUT_DIR / "genus" / f"{genus}.json",
            {
                "genus": genus,
                "rank": "genus",
                "total_regions": len(regions),
                "regions": regions,
                "citation_required": True,
                "sources": SOURCES,
            },
        )

    # 3. Index, regions and citations
    _write(
        OUT_DIR / "index.json",
        {
            "taxa": [{"name": n, "rank": e["rank"], "regions": len(e["regions"])} for n, e in taxa.items()],
            "genera": [{"name": g, "regions": genus_counts[g]} for g in genera],
        },
    )
    if BENTITIES_PATH.exists():
        bentities = sorted(json.loads(BENTITIES_PATH.read_text(encoding="utf-8")).keys())
        _write(OUT_DIR / "bentities.json", bentities)
    _write(OUT_DIR / "citations.json", CITATIONS)

    print(f"Exported {len(taxa)} taxa and {len(genera)} genera to {OUT_DIR}")


if __name__ == "__main__":
    export_api()
