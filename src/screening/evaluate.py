"""Measure screening quality on generated name variants.

For each listed name we create realistic variants (typos, reordering,
transliteration, missing middle names, accents, honorifics) that SHOULD
match, plus unrelated names that should NOT. Precision and recall are then
computed across thresholds, which is how a screening threshold is tuned.
"""
from __future__ import annotations

import random

import pandas as pd

from .matcher import PERSON_SCHEMAS, Watchlist, screen

DECOY_FIRST = ["Lucas", "Mariana", "Pedro", "Ana", "Tom", "Emily", "Hans", "Sofia", "Rafael", "Chen", "Priya", "Omar"]
DECOY_LAST = ["Silva", "Okafor", "Brown", "Novak", "Tanaka", "Moreau", "Kowalski", "Haddad", "Lindqvist", "Costa"]


def _typo(rng: random.Random, s: str) -> str:
    if len(s) < 4:
        return s
    i = rng.randrange(1, len(s) - 1)
    op = rng.choice(["swap", "drop", "dup", "sub"])
    if op == "swap":
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if op == "drop":
        return s[:i] + s[i + 1:]
    if op == "dup":
        return s[:i] + s[i] + s[i:]
    return s[:i] + rng.choice("aeiou") + s[i + 1:]


def variants(name: str, rng: random.Random) -> list[tuple[str, str]]:
    parts = name.split()
    out = [("typo", _typo(rng, name))]
    if len(parts) >= 2:
        out.append(("reordered", " ".join(parts[1:] + parts[:1])))
        out.append(("surname, first", f"{parts[-1].upper()}, {' '.join(parts[:-1])}"))
    if len(parts) >= 3:
        out.append(("middle dropped", f"{parts[0]} {parts[-1]}"))
    out.append(("honorific", f"Mr {name}"))
    out.append(("lowercase no accents", name.lower()))
    return out


def build_cases(wl: Watchlist, n: int = 150, seed: int = 3) -> pd.DataFrame:
    rng = random.Random(seed)
    people = wl.entities[wl.entities.schema.isin(PERSON_SCHEMAS)]
    sample = people.sample(min(n, len(people)), random_state=seed)
    rows = []
    for r in sample.itertuples(index=False):
        for kind, v in variants(r.name, rng):
            rows.append({"query": v, "expected_id": r.id, "variant": kind})
    listed = [n.split() for n in people.name]
    for i in range(len(rows)):
        # Half the negatives are "near misses": a real first name or surname from the list combined
        # with a different one. These are what produces false positives in production.
        if i % 2:
            parts = rng.choice(listed)
            q = (f"{parts[0]} {rng.choice(DECOY_LAST)}" if rng.random() < 0.5
                 else f"{rng.choice(DECOY_FIRST)} {parts[-1]}")
            kind = "near miss"
        else:
            q, kind = f"{rng.choice(DECOY_FIRST)} {rng.choice(DECOY_LAST)}", "unrelated"
        rows.append({"query": q, "expected_id": "", "variant": kind})
    return pd.DataFrame(rows)


def evaluate(wl: Watchlist, cases: pd.DataFrame, thresholds=(75, 80, 85, 90, 95)):
    """A true match counts as found when the expected entity is among the returned hits at or above
    the threshold (screening returns every homonym for review, not only the best one)."""
    scored = []
    for c in cases.itertuples(index=False):
        hits = screen(c.query, wl, kind="person", threshold=0, limit=10)
        exp_score = next((h.score for h in hits if h.entity_id == c.expected_id), 0.0)
        top = hits[0].score if hits else 0.0
        scored.append((c.expected_id, c.variant, exp_score, top))
    s = pd.DataFrame(scored, columns=["expected", "variant", "expected_score", "top_score"])
    pos = s.expected != ""
    rows = []
    for t in thresholds:
        tp = (pos & (s.expected_score >= t)).sum()
        fp = (~pos & (s.top_score >= t)).sum()
        rows.append({"threshold": t, "alerts": int(tp + fp), "precision": tp / max(tp + fp, 1),
                     "recall": tp / pos.sum(), "false_positive_rate": fp / (~pos).sum()})
    return pd.DataFrame(rows), s
