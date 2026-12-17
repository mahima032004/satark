"""Layer 1: explainable rule engine.

Accumulates scam *tactics* across the whole call (impersonation, threat, secrecy,
OTP request, money transfer ...). Single signals score low; the dangerous part is
the combination, e.g. authority + threat + secrecy = Digital Arrest pattern.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .lexicon import Lexicon


@dataclass
class Flag:
    category: str
    en: str
    hi: str
    evidence: str          # the utterance where it was first seen
    patterns: list[str]
    line: int              # utterance index where first seen


@dataclass
class RuleState:
    lex: Lexicon
    flags: dict[str, Flag] = field(default_factory=dict)
    safe_hits: list[str] = field(default_factory=list)

    def add(self, text: str, line: int) -> list[str]:
        """Scan one utterance. Returns the list of *new* categories raised by it."""
        hits, safe = self.lex.scan(text)
        for s in safe:
            if s not in self.safe_hits:
                self.safe_hits.append(s)
        new = []
        for cid, pats in hits.items():
            if cid in self.flags:
                f = self.flags[cid]
                for p in pats:
                    if p not in f.patterns:
                        f.patterns.append(p)
            else:
                cat = self.lex.categories[cid]
                self.flags[cid] = Flag(cid, cat.en, cat.hi, text.strip(), list(pats), line)
                new.append(cid)
        return new

    def combos(self) -> list[dict]:
        present = set(self.flags)
        out = []
        for c in self.lex.combos:
            if all(x in present for x in c["all"]) and (not c["any"] or any(x in present for x in c["any"])):
                out.append(c)
        return sorted(out, key=lambda c: -c["bonus"])

    def score(self) -> float:
        s = 0.0
        for cid, f in self.flags.items():
            w = self.lex.categories[cid].weight
            extra = min(len(f.patterns) - 1, 2)
            s += w * (1 + 0.35 * extra)
        combos = self.combos()
        if combos:
            s += combos[0]["bonus"] + 0.3 * sum(c["bonus"] for c in combos[1:])
        s -= min(len(self.safe_hits), 2) * self.lex.safe_penalty
        return max(0.0, min(100.0, s))

    def scam_type(self) -> str | None:
        combos = self.combos()
        if combos:
            return combos[0]["id"]
        return None
