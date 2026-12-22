"""Build the static in-browser demo into ./site (served by GitHub Pages).

The page loads Pyodide and runs the package's own normaliser and matcher. Pyodide has no rapidfuzz
build, so a pure-Python port of the four functions used (tests/test_rapidfuzz_shim.py checks it
against the real library) is bundled in its place.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    bundle: dict[str, str] = {}
    for name in ("__init__.py", "normalize.py", "matcher.py"):
        bundle[f"screening/{name}"] = (ROOT / "src" / "screening" / name).read_text(encoding="utf-8")
    shim = ROOT / "docs" / "demo" / "rapidfuzz_shim"
    for f in sorted(shim.rglob("*.py")):
        bundle["rapidfuzz/" + f.relative_to(shim).as_posix()] = f.read_text(encoding="utf-8")
    bundle["sample_watchlist.csv"] = (ROOT / "data" / "sample_watchlist.csv").read_text(encoding="utf-8")
    (OUT / "bundle.json").write_text(json.dumps(bundle), encoding="utf-8")
    shutil.copy(ROOT / "docs" / "demo" / "index.html", OUT / "index.html")
    (OUT / ".nojekyll").write_text("")
    print(f"demo written to {OUT} ({len(bundle)} files bundled)")


if __name__ == "__main__":
    main()
