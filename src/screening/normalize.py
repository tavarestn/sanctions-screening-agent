"""Name normalisation for screening.

Screening fails more often on normalisation than on matching: accents,
legal suffixes, honorifics, punctuation and word order all make the same
name look different. Every step here is deterministic and testable.
"""
from __future__ import annotations

import re
import unicodedata

LEGAL_SUFFIXES = {
    "ltd", "limited", "llc", "inc", "corp", "corporation", "co", "plc", "gmbh", "ag", "sa", "sas", "srl",
    "spa", "bv", "nv", "ltda", "me", "eireli", "jsc", "ojsc", "pjsc", "ooo", "llp", "lp", "company", "group",
}
HONORIFICS = {"mr", "mrs", "ms", "dr", "sr", "sra", "sheikh", "general", "gen", "col", "prof", "haji"}
# Common transliteration variants, collapsed to one canonical spelling.
TRANSLIT = {
    "mohammed": "muhammad", "mohamed": "muhammad", "mohammad": "muhammad", "muhammed": "muhammad",
    "ahmad": "ahmed", "abdul": "abd", "abdel": "abd", "yusuf": "yousef", "youssef": "yousef",
    "aleksandr": "alexander", "aleksander": "alexander", "alexandr": "alexander",
    "sergey": "sergei", "yuri": "yury", "iouri": "yury",
}


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def tokens(name: str, *, entity: bool = False) -> list[str]:
    s = strip_accents(name).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    out = []
    for t in s.split():
        if t in HONORIFICS:
            continue
        if entity and t in LEGAL_SUFFIXES:
            continue
        out.append(TRANSLIT.get(t, t))
    return out


def normalize(name: str, *, entity: bool = False) -> str:
    return " ".join(tokens(name, entity=entity))
