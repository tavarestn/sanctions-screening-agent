"""Adverse media triage with an LLM, grounded in the articles you provide.

The model receives the subject's details and a list of articles (title, url, text).
It must decide, per article, whether it is about the same person or company, classify
the risk topic, and quote the sentence it relied on. Anything it cannot support with a
quote is discarded, which keeps the output auditable. Requires `anthropic` and ANTHROPIC_API_KEY.
"""
from __future__ import annotations

import json
import os

TOPICS = ["sanctions", "fraud", "money laundering", "corruption", "terrorism financing",
          "tax crime", "organised crime", "other", "not adverse"]

PROMPT = """You are helping a KYC analyst review adverse media. Subject:
{subject}

For EACH article below return a JSON object with:
- "url"
- "same_subject": "yes" | "no" | "unclear" (compare names, dates, places, roles)
- "topic": one of {topics}
- "quote": the exact sentence from the article that supports your answer, or "" if none
- "summary": one neutral sentence

Rules: use only the article text, never outside knowledge. If no sentence supports a negative
finding, set topic to "not adverse". Do not recommend any customer decision.
Return a JSON list only.

Articles:
{articles}"""


def triage(subject: dict, articles: list[dict], model: str = "claude-sonnet-4-5") -> list[dict]:
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set ANTHROPIC_API_KEY to run adverse media triage.")
    import anthropic

    body = "\n\n".join(f"[{i}] {a['title']} ({a['url']})\n{a['text'][:4000]}" for i, a in enumerate(articles))
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=2000,
        messages=[{"role": "user", "content": PROMPT.format(
            subject=json.dumps(subject, ensure_ascii=False), topics=TOPICS, articles=body)}],
    )
    results = json.loads(msg.content[0].text)
    return validate(results, articles)


def validate(results: list[dict], articles: list[dict]) -> list[dict]:
    """Drop any adverse finding whose quote does not appear verbatim in the article."""
    by_url = {a["url"]: a["text"] for a in articles}
    clean = []
    for r in results:
        text = by_url.get(r.get("url"), "")
        quote = (r.get("quote") or "").strip()
        if r.get("topic") != "not adverse" and (not quote or quote not in text):
            r = {**r, "topic": "not adverse", "note": "discarded: quote not found in article"}
        clean.append(r)
    return clean
