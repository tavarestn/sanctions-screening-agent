"""Command line screening and evaluation.

    python -m screening.cli screen "Ivan Petrov" --kind person --birth-year 1971
    python -m screening.cli evaluate --out ../docs
    python -m screening.cli download            # fetch the real OpenSanctions sanctions list
"""
from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

from .paths import sample_watchlist

OPENSANCTIONS_URL = "https://data.opensanctions.org/datasets/latest/sanctions/targets.simple.csv"
_REPO = Path(__file__).resolve().parents[2]
# In a git checkout, write next to the repo; once installed with pip, write to the current folder.
ROOT = _REPO if (_REPO / "pyproject.toml").exists() else Path.cwd()


def main(argv=None):
    from .matcher import Watchlist, screen

    p = argparse.ArgumentParser(prog="screening")
    p.add_argument("--watchlist", default=str(sample_watchlist()))
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("screen"); s.add_argument("name"); s.add_argument("--kind", default="any")
    s.add_argument("--birth-year"); s.add_argument("--country"); s.add_argument("--threshold", type=float, default=85)
    e = sub.add_parser("evaluate"); e.add_argument("--out", default=str(ROOT / "docs"))
    sub.add_parser("download")
    a = p.parse_args(argv)

    if a.cmd == "download":
        dest = ROOT / "data" / "opensanctions" / "targets.simple.csv"
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {OPENSANCTIONS_URL} ...")
        urllib.request.urlretrieve(OPENSANCTIONS_URL, dest)
        print(f"Saved to {dest}. OpenSanctions data is licensed CC BY-NC 4.0 for non-commercial use.")
        return

    wl = Watchlist.from_csv(a.watchlist)
    if a.cmd == "screen":
        hits = screen(a.name, wl, kind=a.kind, birth_year=a.birth_year, country=a.country, threshold=a.threshold)
        if not hits:
            print("No potential match above threshold.")
        for h in hits:
            print(f"{h.score:5.1f}  {h.list_name}  [{h.schema}, {h.entity_id}]")
            for r in h.reasons:
                print(f"       - {r}")
        return

    from .evaluate import build_cases, evaluate
    from .report import write_report
    metrics, scored = evaluate(wl, build_cases(wl))
    write_report(metrics, scored, Path(a.out))
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
