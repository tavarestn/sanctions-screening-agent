# Evaluation on the real OFAC SDN list

Snapshot of 2026-12-22: **7,603 persons and 10,133 companies** (37,764 names and aliases), downloaded from the official OFAC Sanctions List Service. Vessels and aircraft are excluded. Reproduce with `python benchmarks/ofac_benchmark.py`.

## Method

- **2,277 true-match queries**: variants of 400 randomly sampled listed persons (typo, reordered names, `SURNAME, First`, dropped middle name, honorific, lowercase without accents). A query counts as found when the correct OFAC entity is among the hits.
- **2,276 negative queries**: half unrelated names, half **near misses** that reuse a real listed first name or surname with a different one. Any decoy that is itself a listed name is dropped.
- Same code and weights as the package (`screening.evaluate`), no tuning on this list.

![Threshold curve](ofac_threshold_curve.png)

| Threshold | Alerts | Precision | Recall | False positive rate |
|---|---|---|---|---|
| 75 | 2,705 | 82.1% | 97.6% | 21.2% |
| 80 | 2,342 | 93.1% | 95.8% | 7.1% |
| 85 | 2,095 | 98.2% | 90.3% | 1.7% |
| 90 | 1,863 | 100.0% | 81.8% | 0.0% |
| 95 | 1,165 | 100.0% | 51.2% | 0.0% |

Recall at threshold 85 by type of variation:

| Variation | Recall |
|---|---|
| middle dropped | 42% |
| typo | 91% |
| reordered | 97% |
| surname, first | 97% |
| honorific | 100% |
| lowercase no accents | 100% |

Companies: 99% recall at 85 on 150 listed company names with a changed legal suffix and casing.

Speed: 23.3 ms per query on a 2-core cloud machine, index built in 0.15 s.

## Reading the results

- On a real list with thousands of Arabic, Russian and Spanish names, near misses are the main source of false positives: common first names and surnames collide with many listed people.
- The weakest variation tells you which rule to add next, rather than which threshold to pick.
- This is a benchmark of name matching only. Production screening also uses identifiers, dates of birth, nationality and human review.
