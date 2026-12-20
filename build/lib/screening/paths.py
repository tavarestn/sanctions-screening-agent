"""Where the bundled sample data lives, in a git checkout or in an installed package."""
from __future__ import annotations

from importlib import resources
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]


def sample_watchlist() -> Path:
    """The synthetic sample watchlist: the repo copy if present, else the one shipped in the package."""
    repo = _REPO / "data" / "sample_watchlist.csv"
    if repo.exists():
        return repo
    return Path(str(resources.files("screening") / "data" / "sample_watchlist.csv"))
