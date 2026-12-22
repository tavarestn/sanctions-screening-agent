"""Benchmark the matcher against the real OFAC SDN list.

Downloads the official SDN and alias files (US government data, public domain) from the OFAC
Sanctions List Service, converts them to the OpenSanctions "targets.simple" layout the matcher reads,
then runs the same variant-based evaluation used on the fictional sample list.

    python benchmarks/ofac_benchmark.py            # writes docs/EVALUATION_OFAC.md and a chart

The raw files go to data/raw/ (git-ignored). Only aggregate metrics are committed.
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from screening.evaluate import build_cases, evaluate  # noqa: E402
from screening.matcher import Watchlist, screen  # noqa: E402
from screening.normalize import normalize  # noqa: E402

BASE = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/"
RAW = ROOT / "data" / "raw" / "ofac"
DOCS = ROOT / "docs"
THRESHOLDS = (75, 80, 85, 90, 95)


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name in ("SDN.CSV", "ALT.CSV"):
        dest = RAW / name.lower()
        if not dest.exists():
            req = urllib.request.Request(BASE + name, headers={"User-Agent": "sanctions-screening-agent benchmark"})
            with urllib.request.urlopen(req, timeout=120) as r:
                dest.write_bytes(r.read())


def _clean(v: str) -> str:
    v = (v or "").strip()
    return "" if v == "-0-" else v


def _person_name(raw: str) -> str:
    """OFAC writes individuals as 'SURNAME, Given Names'. Turn that into 'Given Names Surname'."""
    if "," in raw:
        last, first = raw.split(",", 1)
        return f"{first.strip()} {last.strip().title()}".strip()
    return raw.strip()


def to_targets() -> pd.DataFrame:
    sdn = list(csv.reader(open(RAW / "sdn.csv", encoding="latin-1")))
    alts: dict[str, list[str]] = {}
    for r in csv.reader(open(RAW / "alt.csv", encoding="latin-1")):
        if len(r) >= 4:
            alts.setdefault(r[0].strip(), []).append(_clean(r[3]))
    rows = []
    for r in sdn:
        if len(r) < 12:
            continue
        kind = _clean(r[2])
        if kind in ("vessel", "aircraft"):
            continue
        person = kind == "individual"
        conv = _person_name if person else (lambda s: s.strip())
        dob = re.search(r"DOB (?:\d{1,2} )?(?:[A-Z][a-z]{2} )?(\d{4})", r[11] or "")
        rows.append({
            "id": f"OFAC-{r[0].strip()}",
            "schema": "Person" if person else "Company",
            "name": conv(_clean(r[1])),
            "aliases": ";".join(conv(a) for a in alts.get(r[0].strip(), []) if a),
            "birth_date": dob.group(1) if dob else "",
            "countries": "",
            "sanctions": _clean(r[3]),
            "dataset": "us_ofac_sdn",
        })
    return pd.DataFrame(rows)


def main(n: int = 400) -> None:
    download()
    df = to_targets()
    t0 = time.perf_counter()
    wl = Watchlist(df)
    build_s = time.perf_counter() - t0
    cases = build_cases(wl, n=n, seed=11)
    # A decoy that is literally a listed name is not a negative: drop it.
    listed = set(wl.index["norm"])
    cases = cases[~((cases.expected_id == "") & cases["query"].map(lambda q: normalize(q) in listed))]
    t0 = time.perf_counter()
    metrics, scored = evaluate(wl, cases, thresholds=THRESHOLDS)
    per_query_ms = (time.perf_counter() - t0) / len(cases) * 1000

    # Entities: legal-suffix and casing variants of listed company names.
    ents = df[df.schema == "Company"].sample(150, random_state=11)
    rng = random.Random(11)
    swaps = [("LIMITED", "LTD"), ("LTD", "LIMITED"), ("LLC", "L.L.C."), ("COMPANY", "CO"), ("S.A.", "SA")]
    ent_found = ent_total = 0
    for r in ents.itertuples(index=False):
        q = r.name
        for a, b in swaps:
            if a in q.upper():
                q = re.sub(re.escape(a), b, q, flags=re.I)
                break
        q = q.lower() if rng.random() < 0.5 else q.title()
        hits = screen(q, wl, kind="entity", threshold=85, limit=10)
        ent_total += 1
        ent_found += any(h.entity_id == r.id for h in hits)

    pos = scored[scored.expected != ""]
    by_variant = pos.assign(hit=pos.expected_score >= 85).groupby("variant").hit.mean().sort_values()
    out = {
        "list_date": date.today().isoformat(),
        "entities": int(len(wl)), "name_variants": int(len(wl.index)),
        "persons": int((df.schema == "Person").sum()), "companies": int((df.schema == "Company").sum()),
        "positive_queries": int(len(pos)), "negative_queries": int(len(scored) - len(pos)),
        "index_build_seconds": round(build_s, 2), "ms_per_query": round(per_query_ms, 1),
        "metrics": metrics.round(4).to_dict("records"),
        "recall_at_85_by_variant": by_variant.round(4).to_dict(),
        "persons_sampled": n,
        "entity_suffix_recall_at_85": round(ent_found / ent_total, 4), "entity_queries": ent_total,
    }
    (ROOT / "benchmarks" / "results_ofac.json").write_text(json.dumps(out, indent=2))
    write_doc(out)
    print(json.dumps(out, indent=2))


def write_doc(o: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    m = pd.DataFrame(o["metrics"])
    fig, ax = plt.subplots(figsize=(6.5, 3.2), dpi=150)
    ax.plot(m.threshold, m.precision * 100, marker="o", color="#163300", label="Precision")
    ax.plot(m.threshold, m.recall * 100, marker="o", color="#9FE870", label="Recall")
    ax.plot(m.threshold, m.false_positive_rate * 100, marker="o", color="#E0A030", label="False positive rate")
    ax.set_xlabel("Match threshold"); ax.set_ylabel("%"); ax.set_ylim(0, 105)
    ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    ax.set_xticks(list(m.threshold))
    ax.set_title(f"Real OFAC SDN list ({o['entities']:,} entities, {o['list_date']})", fontsize=10)
    fig.tight_layout(); fig.savefig(DOCS / "ofac_threshold_curve.png"); plt.close(fig)

    L = ["# Evaluation on the real OFAC SDN list", "",
         f"Snapshot of {o['list_date']}: **{o['persons']:,} persons and {o['companies']:,} companies** "
         f"({o['name_variants']:,} names and aliases), downloaded from the official OFAC Sanctions List Service. "
         "Vessels and aircraft are excluded. Reproduce with `python benchmarks/ofac_benchmark.py`.", "",
         "## Method", "",
         f"- **{o['positive_queries']:,} true-match queries**: variants of {o['persons_sampled']} randomly "
         "sampled listed persons (typo, reordered names, `SURNAME, First`, dropped middle name, honorific, "
         "lowercase without accents). A query counts as found when the correct OFAC entity is among the hits.",
         f"- **{o['negative_queries']:,} negative queries**: half unrelated names, half **near misses** that reuse "
         "a real listed first name or surname with a different one. Any decoy that is itself a listed name is dropped.",
         "- Same code and weights as the package (`screening.evaluate`), no tuning on this list.", "",
         "![Threshold curve](ofac_threshold_curve.png)", "",
         "| Threshold | Alerts | Precision | Recall | False positive rate |", "|---|---|---|---|---|"]
    L += [f"| {r['threshold']} | {r['alerts']:,} | {r['precision']:.1%} | {r['recall']:.1%} | {r['false_positive_rate']:.1%} |"
          for r in o["metrics"]]
    L += ["", "Recall at threshold 85 by type of variation:", "", "| Variation | Recall |", "|---|---|"]
    L += [f"| {k} | {v:.0%} |" for k, v in o["recall_at_85_by_variant"].items()]
    L += ["", f"Companies: {o['entity_suffix_recall_at_85']:.0%} recall at 85 on {o['entity_queries']} listed company "
          "names with a changed legal suffix and casing.", "",
          f"Speed: {o['ms_per_query']} ms per query on a 2-core cloud machine, index built in {o['index_build_seconds']} s.", "",
          "## Reading the results", "",
          "- On a real list with thousands of Arabic, Russian and Spanish names, near misses are the main source of "
          "false positives: common first names and surnames collide with many listed people.",
          "- The weakest variation tells you which rule to add next, rather than which threshold to pick.",
          "- This is a benchmark of name matching only. Production screening also uses identifiers, dates of birth, "
          "nationality and human review.", ""]
    (DOCS / "EVALUATION_OFAC.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
