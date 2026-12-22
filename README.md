# Sanctions Screening Agent

[![PyPI](https://img.shields.io/pypi/v/sanctions-screening-agent)](https://pypi.org/project/sanctions-screening-agent/)
![tests](https://github.com/tavarestn/sanctions-screening-agent/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.12-blue)
![mcp](https://img.shields.io/badge/MCP-server-purple)
![data](https://img.shields.io/badge/data-OpenSanctions-lightgrey)
![license](https://img.shields.io/badge/license-MIT-green)
[![demo](https://img.shields.io/badge/live%20demo-try%20in%20browser-ff6b4a)](https://tavarestn.github.io/sanctions-screening-agent/)

**Explainable name screening against sanctions lists, measured like a model, and exposed as an MCP tool
so an AI assistant can screen names on request.**

| | |
|---|---|
| **Problem** | Name screening misses real targets on typos, transliterations and word order, or floods analysts with false positives. |
| **Solution** | Normalisation plus three similarity measures, secondary identifiers and a plain-language reason for every hit. |
| **Result** | On the real OFAC SDN list (17,736 entities): **98% precision and 90% recall at threshold 85**, 23 ms per query. |
| **Try it** | **[Live demo in your browser](https://tavarestn.github.io/sanctions-screening-agent/)** (no install) · `pip install sanctions-screening-agent` |

[![Live demo](docs/demo.gif)](https://tavarestn.github.io/sanctions-screening-agent/)

Screening is where compliance meets messy data: accents, transliterations (Mohammed, Muhammad, Mohamed),
legal suffixes, surname-first formats and typos. A threshold that is too strict misses real targets; one
that is too loose buries analysts in false positives. This project makes that trade-off visible.

> The bundled watchlist is **fictional** (generated names, clearly labelled `FIC-`). The real
> [OpenSanctions](https://www.opensanctions.org/) consolidated list can be downloaded with one command.
> Personal project, not affiliated with any employer.

## Features

- **Normalisation**: accents, punctuation, honorifics, legal suffixes and common transliterations
- **Fuzzy matching**: token-sort, token-set and Jaro-Winkler scores combined, with a shortlist step for speed
- **Secondary identifiers**: birth year and country raise or lower the score, and say so
- **Explainability**: every hit carries its score components and plain-language reasons
- **Evaluation**: precision, recall and false-positive rate across thresholds, by type of name variation
- **MCP server**: a `screen_name` tool any MCP client can call
- **Adverse media triage** (optional LLM): classifies articles you supply and discards any finding that
  is not backed by a verbatim quote

## Results on the real OFAC SDN list

The matcher was benchmarked, without tuning, on the official OFAC SDN list (7,603 persons and 10,133
companies, 37,764 names and aliases): 2,277 variants of listed persons against 2,276 decoys, half of them
near misses. Full method in [docs/EVALUATION_OFAC.md](docs/EVALUATION_OFAC.md).

![OFAC threshold curve](docs/ofac_threshold_curve.png)

| Threshold | Precision | Recall | False positive rate |
|---|---|---|---|
| 80 | 93% | 96% | 7.1% |
| **85** | **98%** | **90%** | **1.7%** |
| 90 | 100% | 82% | 0.0% |

The weak spot is the same as on the sample list, only sharper: a dropped middle name is found 42% of the
time at 85, against 91-100% for typos, reordering, `SURNAME, First`, honorifics and missing accents.
Arabic and Spanish names with several given names make this the next rule to build.

## Results on the sample list

Variants of listed names (typos, reordering, `SURNAME, First`, dropped middle names, honorifics,
lowercase) are mixed with unrelated names and **near misses** (a listed first name with a different
surname, and vice versa). Full table in [docs/EVALUATION.md](docs/EVALUATION.md).

![Threshold curve](docs/threshold_curve.png)

| Threshold | Precision | Recall | False positive rate |
|---|---|---|---|
| 75 | 89% | 98% | 12.1% |
| 80 | 96% | 98% | 4.1% |
| **85** | **99%** | **93%** | **1.0%** |
| 90 | 100% | 83% | 0.4% |
| 95 | 99% | 63% | 0.4% |

The weakest variation is a dropped middle name (72% recall at 85). That is the kind of finding that
should drive a rule change, for example a secondary pass on first-plus-last name only.

## Quick start

Install from [PyPI](https://pypi.org/project/sanctions-screening-agent/):

```bash
pip install "sanctions-screening-agent[mcp]"
screening screen "Mr Mohamed KARIMOV" --kind person
screening evaluate --out ./docs
screening download                      # optional: real OpenSanctions list (CC BY-NC 4.0)
screening --watchlist data/opensanctions/targets.simple.csv screen "Some Name"
```

The synthetic sample watchlist ships inside the package, so the commands work right after install.

Or work from a clone:

```bash
git clone https://github.com/tavarestn/sanctions-screening-agent.git
cd sanctions-screening-agent
pip install -e ".[mcp,dev]"
pytest -q
```

Example output:

```
100.0  Muhammad Karimov  [Person, FIC-P0032]
       - name 'Mr Mohamed KARIMOV' ~ 'Muhammad Karimov' (100.0)
 86.1  Muhammad Maximino Karimov  [Person, FIC-P0216]
       - name 'Mr Mohamed KARIMOV' ~ 'Muhammad Maximino Karimov' (86.1)
```

### Use it from an AI assistant (MCP)

After installing, add this to your MCP client (Claude Desktop, Claude Code and others):

```json
{
  "mcpServers": {
    "sanctions-screening": {
      "command": "screening-mcp"
    }
  }
}
```

Add `"args": ["--watchlist", "/path/to/your_list.csv"]` to screen against your own list.

The tool returns scored candidates with reasons. It never concludes that a customer is a true match:
that remains an analyst decision.

### Try it on Glama

The server is listed on [Glama](https://glama.ai/mcp/servers/tavarestn/sanctions-screening-agent), where you can
browse its tools, check its quality score and test it online with the [MCP Inspector](https://glama.ai/mcp/inspector)
before installing.

[![PyPI](https://img.shields.io/pypi/v/sanctions-screening-agent)](https://pypi.org/project/sanctions-screening-agent/) [![tavarestn/sanctions-screening-agent MCP server](https://glama.ai/mcp/servers/tavarestn/sanctions-screening-agent/badges/card.svg)](https://glama.ai/mcp/servers/tavarestn/sanctions-screening-agent)

## How it works

```mermaid
flowchart LR
    Q[Name + optional birth year, country] --> N[Normalise]
    W[(Watchlist<br/>names + aliases)] --> I[Normalised index]
    N --> S[Shortlist<br/>token-set top 50]
    I --> S
    S --> C[Score: token-sort, token-set,<br/>Jaro-Winkler + identifiers]
    C --> H[Hits with reasons]
    H --> M[CLI / MCP tool]
```

---
Built by **Antonio Tavares**: KYC, financial crime, data and AI automation.
