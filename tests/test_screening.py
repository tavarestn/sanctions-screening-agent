from pathlib import Path

import pandas as pd
import pytest

from screening.adverse_media import validate
from screening.evaluate import build_cases, evaluate
from screening.matcher import Watchlist, screen
from screening.normalize import normalize

WL_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_watchlist.csv"


@pytest.fixture(scope="module")
def wl():
    return Watchlist.from_csv(WL_PATH)


@pytest.mark.parametrize("raw,expected", [
    ("Mr. José  Álvarez", "jose alvarez"),
    ("Mohammed Al-Hassan", "muhammad al hassan"),
    ("ACME Trading LLC", "acme trading"),
])
def test_normalize(raw, expected):
    assert normalize(raw, entity="LLC" in raw) == expected


def test_exact_and_variant_match(wl):
    ent = wl.entities[wl.entities.schema == "Person"].iloc[0]
    parts = ent["name"].split()
    for q in (ent["name"], f"{parts[-1].upper()}, {parts[0]}", ent["name"].lower(), f"Mr {ent['name']}"):
        assert any(h.entity_id == ent["id"] for h in screen(q, wl, kind="person")), q


def test_unrelated_name_has_no_hit(wl):
    assert screen("Zxqwv Plorkington", wl) == []


def test_birth_year_mismatch_lowers_score(wl):
    ent = wl.entities[(wl.entities.schema == "Person") & (wl.entities.birth_date != "")].iloc[0]
    good = screen(ent["name"], wl, birth_year=ent.birth_date[:4], threshold=0)[0].score
    bad = screen(ent["name"], wl, birth_year="1900", threshold=0)[0].score
    assert bad < good


def test_hits_explain_themselves(wl):
    name = wl.entities.iloc[0]["name"]
    assert all(h.reasons for h in screen(name, wl))


def test_kind_filter(wl):
    company = wl.entities[wl.entities.schema == "Company"].iloc[0]["name"]
    assert all(h.schema != "Company" for h in screen(company, wl, kind="person", threshold=0))


def test_evaluation_quality(wl):
    metrics, _ = evaluate(wl, build_cases(wl, n=60))
    m = metrics.set_index("threshold")
    assert m.loc[85, "recall"] >= 0.85 and m.loc[85, "precision"] >= 0.9


def test_adverse_media_validation_drops_unsupported_quotes():
    arts = [{"url": "u1", "text": "The company was fined for fraud in 2021."}]
    res = validate([
        {"url": "u1", "topic": "fraud", "quote": "The company was fined for fraud in 2021."},
        {"url": "u1", "topic": "money laundering", "quote": "It laundered millions."},
    ], arts)
    assert res[0]["topic"] == "fraud"
    assert res[1]["topic"] == "not adverse" and "discarded" in res[1]["note"]


def test_watchlist_requires_columns():
    with pytest.raises(ValueError):
        Watchlist(pd.DataFrame({"name": ["x"]}))
