"""Explainable fuzzy screening against a watchlist in OpenSanctions 'targets.simple' format."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process
from rapidfuzz.distance import JaroWinkler

from .normalize import normalize

PERSON_SCHEMAS = {"Person"}


@dataclass
class Hit:
    entity_id: str
    matched_name: str
    list_name: str
    schema: str
    score: float
    components: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    sanctions: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class Watchlist:
    """Index of names and aliases. One row per name variant, pointing to the entity."""

    def __init__(self, df: pd.DataFrame):
        need = {"id", "schema", "name"}
        missing = need - set(df.columns)
        if missing:
            raise ValueError(f"watchlist is missing columns: {missing}")
        self.entities = df.set_index("id", drop=False)
        rows = []
        for r in df.itertuples(index=False):
            entity = r.schema not in PERSON_SCHEMAS
            names = [r.name] + [a for a in str(getattr(r, "aliases", "") or "").split(";") if a.strip()]
            for n in dict.fromkeys(names):
                norm = normalize(n, entity=entity)
                if norm:
                    rows.append((r.id, n, norm))
        self.index = pd.DataFrame(rows, columns=["id", "raw", "norm"])
        self._choices = self.index["norm"].tolist()

    @classmethod
    def from_csv(cls, path: str | Path) -> "Watchlist":
        return cls(pd.read_csv(path, dtype=str).fillna(""))

    def __len__(self) -> int:
        return len(self.entities)


def score_pair(query_norm: str, cand_norm: str) -> dict:
    """Three complementary similarity measures, 0-100."""
    return {
        "token_sort": fuzz.token_sort_ratio(query_norm, cand_norm),
        "token_set": fuzz.token_set_ratio(query_norm, cand_norm),
        "jaro_winkler": JaroWinkler.normalized_similarity(query_norm, cand_norm) * 100,
    }


def combine(c: dict) -> float:
    # token_set alone over-rewards partial names ("Ivan" vs "Ivan Petrov"), so it is weighted lightly.
    return round(0.5 * c["token_sort"] + 0.2 * c["token_set"] + 0.3 * c["jaro_winkler"], 1)


def screen(query: str, wl: Watchlist, *, kind: str = "any", birth_year: str | None = None,
           country: str | None = None, threshold: float = 85.0, limit: int = 5) -> list[Hit]:
    """Screen one name. kind: 'person', 'entity' or 'any'. Returns hits above threshold, best first."""
    q = normalize(query, entity=(kind == "entity"))
    if not q:
        return []
    shortlist = process.extract(q, wl._choices, scorer=fuzz.token_set_ratio, limit=50, score_cutoff=60)
    best: dict[str, Hit] = {}
    for _, _, idx in shortlist:
        row = wl.index.iloc[idx]
        ent = wl.entities.loc[row.id]
        if kind == "person" and ent.schema not in PERSON_SCHEMAS:
            continue
        if kind == "entity" and ent.schema in PERSON_SCHEMAS:
            continue
        comps = score_pair(q, row.norm)
        score = combine(comps)
        reasons = [f"name '{query}' ~ '{row.raw}' ({score})"]
        bdate = str(ent.get("birth_date", "") or "")
        if birth_year and bdate:
            if bdate.startswith(str(birth_year)):
                score = min(100.0, score + 5); reasons.append(f"birth year {birth_year} matches")
            else:
                score -= 15; reasons.append(f"birth year {birth_year} differs from {bdate[:4]}")
        countries = str(ent.get("countries", "") or "").lower().split(";")
        if country and countries != [""]:
            if country.lower() in countries:
                score = min(100.0, score + 3); reasons.append(f"country {country.upper()} matches")
            else:
                score -= 5; reasons.append(f"country {country.upper()} not in {', '.join(countries).upper()}")
        if score >= threshold and (row.id not in best or score > best[row.id].score):
            best[row.id] = Hit(row.id, row.raw, ent["name"], ent.schema, round(score, 1), comps, reasons,
                               str(ent.get("sanctions", "") or "")[:200])
    return sorted(best.values(), key=lambda h: h.score, reverse=True)[:limit]
