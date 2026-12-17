"""Load the shared lexicon and match scam signals in Hindi / Hinglish / English text.

The same lexicon file (web/data/lexicon.json) is used by the in-browser engine
(web/js/engine.js), so the on-device layer and the server layer agree.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEXICON_PATH = ROOT / "web" / "data" / "lexicon.json"

_PUNCT = re.compile(r"[\.,!?;:\"'\u201c\u201d\u2018\u2019()\[\]{}|\u0964\u0965\u2026\-\u2013\u2014/\\]+")
_SPACES = re.compile(r"\s+")
_REPEAT = re.compile(r"([a-z])\1+")
_DEVA = str.maketrans({"\u093c": None, "\u0901": None, "\u0902": None, "\u0940": "\u093f", "\u0942": "\u0941",
                       "\u0908": "\u0907", "\u090a": "\u0909", "\u0949": "\u094b", "\u0911": "\u0913"})


def normalize(text: str) -> str:
    """Lowercase, strip punctuation, unify Devanagari variants, collapse repeated Latin letters."""
    t = text.lower()
    t = t.translate(_DEVA)               # spellings speech-to-text mixes up: ी/ि ू/ु ई/इ ऊ/उ ॉ/ो, no nukta or ं/ँ
    t = t.replace("’", "'")
    t = t.replace("'", "")               # don't -> dont
    t = _PUNCT.sub(" ", t)
    t = _REPEAT.sub(r"\1", t)            # bataana -> batana, giraftaar -> giraftar
    return _SPACES.sub(" ", t).strip()


@dataclass
class Matcher:
    pattern: str            # normalised pattern
    original: str
    regex: re.Pattern | None = None

    def find(self, text: str) -> bool:
        if self.regex is not None:
            return self.regex.search(text) is not None
        return self.pattern in text


def _compile(p: str) -> Matcher:
    if p.startswith("re:"):   # a regular expression, written for normalised text
        return Matcher(p, p, re.compile(p[3:]))
    n = normalize(p)
    if n.isascii():
        rx = re.compile(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])")
        return Matcher(n, p, rx)
    return Matcher(n, p, None)


@dataclass
class Category:
    id: str
    weight: float
    en: str
    hi: str
    matchers: list[Matcher] = field(default_factory=list)
    why_hi: str = ""
    why_en: str = ""


class Lexicon:
    def __init__(self, data: dict):
        self.data = data
        self.thresholds = data["thresholds"]
        self.categories: dict[str, Category] = {}
        for cid, c in data["categories"].items():
            self.categories[cid] = Category(
                cid, float(c["weight"]), c["en"], c["hi"], [_compile(p) for p in c["patterns"]],
                c.get("why_hi", ""), c.get("why_en", ""),
            )
        safe = data["safe"]
        self.safe_matchers = [_compile(p) for p in safe["patterns"]]
        self.safe_penalty = float(safe["penalty"])
        self.safe_suppresses = set(safe["suppresses"])
        self.combos = data["combos"]
        self.scam_types = data["scam_types"]

    @classmethod
    def load(cls, path: Path = LEXICON_PATH) -> "Lexicon":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def scan(self, text: str) -> tuple[dict[str, list[str]], list[str]]:
        """Return ({category: [matched patterns]}, [matched safe patterns]) for one utterance."""
        norm = normalize(text)
        safe_hits = [m.original for m in self.safe_matchers if m.find(norm)]
        hits: dict[str, list[str]] = {}
        for cid, cat in self.categories.items():
            if safe_hits and cid in self.safe_suppresses:
                continue
            found = [m.original for m in cat.matchers if m.find(norm)]
            if found:
                hits[cid] = found
        return hits, safe_hits
