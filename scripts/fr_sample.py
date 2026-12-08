"""Build the public French sample report: Storm Ciarán in Brest, 2 November 2023, from real Météo-France data.

    .venv/bin/python scripts/fr_sample.py [--refresh]
      → wxreport/static/fr/exemple-releve.pdf      linked from /fr ("Voir un exemple") and listed in the sitemap

Replays the snapshot under data/snapshots once retrieved; --refresh retrieves the sources again. The address is a
public shopping street in the centre of Brest.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wxreport.fr.report import build_pdf, gather  # noqa: E402

ADDRESS, DAY = "10 Rue de Siam, 29200 Brest", "2023-11-02"
OUT = ROOT / "wxreport/static/fr/exemple-releve.pdf"


def main():
    ctx = gather(ADDRESS, DAY, refresh="--refresh" in sys.argv)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_pdf(ctx))
    print(ctx.report_id, OUT)


if __name__ == "__main__":
    main()
