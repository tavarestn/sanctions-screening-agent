from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402


def write_report(metrics: pd.DataFrame, scored: pd.DataFrame, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 3.2), dpi=150)
    ax.plot(metrics.threshold, metrics.precision * 100, marker="o", color="#163300", label="Precision")
    ax.plot(metrics.threshold, metrics.recall * 100, marker="o", color="#9FE870", label="Recall")
    ax.set_xlabel("Match threshold"); ax.set_ylabel("%"); ax.set_ylim(0, 105)
    ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Screening precision and recall by threshold", fontsize=10)
    fig.tight_layout(); fig.savefig(out / "threshold_curve.png"); plt.close(fig)

    pos = scored[scored.expected != ""]
    by_variant = (pos.assign(hit=pos.expected_score >= 85)
                  .groupby("variant").hit.mean().sort_values())
    lines = ["# Screening evaluation", "",
             f"{len(pos)} true-match variants and {len(scored) - len(pos)} unrelated names screened "
             "against the watchlist.", "", "![Threshold curve](threshold_curve.png)", "",
             "| Threshold | Alerts | Precision | Recall | False positive rate |", "|---|---|---|---|---|"]
    lines += [f"| {r.threshold} | {r.alerts} | {r.precision:.0%} | {r.recall:.0%} | {r.false_positive_rate:.1%} |" for r in metrics.itertuples()]
    lines += ["", "Recall at threshold 85 by type of variation:", "", "| Variation | Recall |", "|---|---|"]
    lines += [f"| {k} | {v:.0%} |" for k, v in by_variant.items()]
    (out / "EVALUATION.md").write_text("\n".join(lines) + "\n")
