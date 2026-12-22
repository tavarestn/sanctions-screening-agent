"""The browser demo swaps rapidfuzz for a pure-Python port. Check it scores exactly like the real library."""
import importlib.util
import random
import sys
from pathlib import Path

import pytest
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

SHIM = Path(__file__).resolve().parents[1] / "docs" / "demo" / "rapidfuzz_shim"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shim_fuzz = _load("shim_fuzz", SHIM / "fuzz.py")
shim_jw = _load("shim_jw", SHIM / "distance" / "JaroWinkler.py")


def _pairs(n=2000):
    from screening.normalize import normalize
    from screening.paths import sample_watchlist
    import pandas as pd

    names = [normalize(x) for x in pd.read_csv(sample_watchlist(), dtype=str)["name"]]
    rng = random.Random(1)
    for _ in range(n):
        a = rng.choice(names)
        b = rng.choice([rng.choice(names), a[:-1], " ".join(reversed(a.split())), a.split()[0] + " silva",
                        a.replace("a", "e", 1)])
        yield a, b


@pytest.mark.parametrize("real,port", [(fuzz.ratio, shim_fuzz.ratio),
                                       (fuzz.token_sort_ratio, shim_fuzz.token_sort_ratio),
                                       (fuzz.token_set_ratio, shim_fuzz.token_set_ratio)])
def test_fuzz_functions_match(real, port):
    for a, b in _pairs():
        assert port(a, b) == pytest.approx(real(a, b), abs=1e-9), (a, b)


def test_jaro_winkler_matches():
    for a, b in _pairs():
        assert shim_jw.normalized_similarity(a, b) == pytest.approx(JaroWinkler.normalized_similarity(a, b), abs=1e-12)
