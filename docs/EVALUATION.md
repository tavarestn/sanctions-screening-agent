# Screening evaluation

803 true-match variants and 803 unrelated names screened against the watchlist.

![Threshold curve](threshold_curve.png)

| Threshold | Alerts | Precision | Recall | False positive rate |
|---|---|---|---|---|
| 75 | 884 | 89% | 98% | 12.1% |
| 80 | 819 | 96% | 98% | 4.1% |
| 85 | 757 | 99% | 93% | 1.0% |
| 90 | 668 | 100% | 83% | 0.4% |
| 95 | 512 | 99% | 63% | 0.4% |

Recall at threshold 85 by type of variation:

| Variation | Recall |
|---|---|
| middle dropped | 72% |
| typo | 91% |
| surname, first | 91% |
| reordered | 92% |
| honorific | 100% |
| lowercase no accents | 100% |
