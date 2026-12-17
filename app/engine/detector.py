"""Fusion of the detection layers + per-call state (risk, level, alerts, summary)."""
from __future__ import annotations

import difflib
import time
from dataclasses import dataclass

from .lexicon import Lexicon
from .ml import TextModel
from .rules import RuleState

ML_WINDOW = 4          # utterances the ML layer looks at
FALL_PER_UPDATE = 10   # risk can rise instantly but only falls slowly (no flicker on stage)


@dataclass
class Utterance:
    idx: int
    who: str
    text: str
    t: float


class Detector:
    def __init__(self, lex: Lexicon, model: TextModel | None):
        self.lex = lex
        self.model = model

    @classmethod
    def load(cls, use_ml: bool = True) -> "Detector":
        lex = Lexicon.load()
        model = TextModel.load() if use_ml else None
        return cls(lex, model)

    def new_session(self) -> "CallSession":
        return CallSession(self)


class CallSession:
    def __init__(self, det: Detector):
        self.lex = det.lex
        self.model = det.model
        self.rules = RuleState(self.lex)
        self.utts: list[Utterance] = []
        self.t0 = time.time()
        self.ml = 0.0
        self.ml_lines: list[float] = []   # classifier score after each line, to point at the line that sounded like a scam
        self.llm: dict | None = None
        self.risk = 0.0
        self.level = "safe"
        self.alert_pending = False
        self.detected_at: dict | None = None
        self.timeline: list[tuple[float, float]] = []

    # ------------------------------------------------------------------ input
    def add(self, text: str, who: str = "caller", t: float | None = None) -> list[str]:
        text = (text or "").strip()
        if not text:
            return []
        if t is None:
            t = time.time() - self.t0
        u = Utterance(len(self.utts), who, text, float(t))
        self.utts.append(u)
        new = self.rules.add(text, u.idx)
        if self.model is not None:
            window = " । ".join(x.text for x in self.utts[-ML_WINDOW:])
            p = self.model.proba(window)
            if p is not None:
                self.ml = p * 100.0
        self.ml_lines.append(self.ml)
        self._update()
        return new

    def set_llm(self, result: dict | None):
        if result:
            self.llm = result
            self._update()

    @property
    def elapsed(self) -> float:
        return self.utts[-1].t if self.utts else 0.0

    # ------------------------------------------------------------------ scoring
    def raw_score(self) -> float:
        r = self.rules.score()
        base = max(r, 0.5 * r + 0.5 * self.ml) if self.model is not None else r
        if self.llm is None:
            return max(0.0, min(100.0, base))
        L = float(self.llm.get("risk", 0))
        s = 0.4 * base + 0.6 * L
        if L >= 80:
            s = max(s, 0.9 * L)
        if r >= 75:
            s = max(s, 0.95 * r)
        if L <= 20 and r < 50:
            s = min(s, 35.0)  # the AI reads it as a normal call: don't alarm on the classifier's hunch alone
        return max(0.0, min(100.0, s))

    def _update(self):
        s = self.raw_score()
        self.risk = s if s >= self.risk else max(s, self.risk - FALL_PER_UPDATE)
        th = self.lex.thresholds
        prev = self.level
        if self.level == "danger" and self.risk >= th["danger_exit"]:
            pass  # hysteresis: stay in danger until risk clearly drops
        elif self.risk >= th["danger"]:
            self.level = "danger"
        elif self.risk >= th["caution"]:
            self.level = "caution"
        else:
            self.level = "safe"
        if self.level == "danger" and prev != "danger":
            self.alert_pending = True
            if self.detected_at is None:
                self.detected_at = {"line": len(self.utts) - 1, "t": round(self.elapsed, 1)}
        self.timeline.append((round(self.elapsed, 1), round(self.risk, 1)))

    def scam_type_id(self) -> str | None:
        rid = self.rules.scam_type()
        if rid:
            return rid
        if self.llm and float(self.llm.get("risk", 0)) >= 50:
            lid = self.llm.get("scam_type")
            if lid in self.lex.scam_types:
                return lid
        return "suspicious" if self.level != "safe" else None

    # ------------------------------------------------------------------ output
    def _scam_type(self) -> dict | None:
        sid = self.scam_type_id()
        if not sid:
            return None
        st = self.lex.scam_types[sid]
        return {"id": sid, "en": st["en"], "hi": st["hi"]}

    def _line_of(self, quote: str) -> int:
        """The transcript line an AI quote came from (speech-to-text lines don't always match exactly)."""
        q = quote.strip().lower()
        best, best_i = 0.0, len(self.utts) - 1
        for u in self.utts:
            t = u.text.lower()
            if q and q in t:
                return u.idx
            r = difflib.SequenceMatcher(None, q, t).ratio()
            if r > best:
                best, best_i = r, u.idx
        return max(best_i, 0)

    def flags(self) -> list[dict]:
        out = []
        for f in sorted(self.rules.flags.values(), key=lambda f: f.line):
            cat = self.lex.categories[f.category]
            out.append({
                "id": f.category, "en": f.en, "hi": f.hi, "why_hi": cat.why_hi, "why_en": cat.why_en,
                "evidence": f.evidence, "matched": f.patterns[:4],
                "line": f.line, "t": round(self.utts[f.line].t, 1) if f.line < len(self.utts) else 0,
            })
        # lines the AI found dangerous that the rules did not already explain
        if self.llm and float(self.llm.get("risk", 0)) >= 40:
            covered = {f["line"] for f in out}
            for x in self.llm.get("dangerous_lines") or []:
                i = self._line_of(x["quote"])
                if i in covered or not (x.get("why_hi") or x.get("why_en")):
                    continue
                covered.add(i)
                out.append({"id": "ai", "en": x.get("tactic_en") or "Dangerous line", "hi": x.get("tactic_hi") or "खतरनाक बात",
                            "why_hi": x.get("why_hi") or x.get("why_en"), "why_en": x.get("why_en") or x.get("why_hi"),
                            "evidence": self.utts[i].text, "matched": [], "line": i, "t": round(self.utts[i].t, 1)})
        # the classifier is sure but nothing above names a reason: point at the line that sounded most like a scam
        if not out and self.level != "safe" and self.ml_lines:
            i = max(range(len(self.ml_lines)), key=lambda k: self.ml_lines[k])
            out.append({"id": "pattern", "en": "Sounds like known scam calls", "hi": "बातचीत ठगी वाली कॉल जैसी है",
                        "why_hi": "सतर्क ने हजारों ठगी वाली कॉल से सीखा है। इस कॉल की बातें उनसे बहुत मिलती हैं, भले कोई एक खास शब्द न हो। सावधान रहें और कोई पैसा या कोड न दें।",
                        "why_en": "Satark has learned from thousands of scam calls. This call closely matches them even without one specific keyword. Be careful and don't share money or codes.",
                        "evidence": self.utts[i].text, "matched": [], "line": i, "t": round(self.utts[i].t, 1)})
        return sorted(out, key=lambda f: f["line"])

    def analysis(self) -> dict:
        llm = self.llm or {}
        return {
            "type": "analysis",
            "risk": round(self.risk),
            "level": self.level,
            "scam_type": self._scam_type(),
            "flags": self.flags(),
            "safe_signals": self.rules.safe_hits,
            "engines": {
                "rules": round(self.rules.score()),
                "ml": round(self.ml) if self.model is not None else None,
                "llm": round(float(llm["risk"])) if "risk" in llm else None,
            },
            "llm_reason_hi": llm.get("reason_hi"),
            "llm_reason_en": llm.get("reason_en"),
            "llm_flags": llm.get("red_flags"),
            "lines": len(self.utts),
            "t": round(self.elapsed, 1),
        }

    def warning(self) -> dict:
        sid = self.scam_type_id() or "suspicious"
        st = self.lex.scam_types.get(sid, self.lex.scam_types["suspicious"])
        hi = st["warning_hi"]
        if self.llm and self.llm.get("warning_hi") and not self.rules.scam_type():
            hi = self.llm["warning_hi"]  # novel scam the rules did not name: use the AI's wording
        return {"type": "alert", "scam_type": self._scam_type(), "warning_hi": hi, "warning_en": st["warning_en"],
                "advice_hi": st["advice_hi"], "risk": round(self.risk), "t": round(self.elapsed, 1)}

    def pop_alert(self) -> dict | None:
        if not self.alert_pending:
            return None
        self.alert_pending = False
        return self.warning()

    def summary(self) -> dict:
        a = self.analysis()
        verdict = {"danger": "scam", "caution": "suspicious", "safe": "safe"}[self.level]
        quotes = [f["evidence"] for f in a["flags"]][:5]
        st = a["scam_type"]
        complaint = (
            f"Suspected fraud call. Type: {st['en'] if st else 'Suspicious call'}. "
            f"Satark risk score: {a['risk']}%. Detected at {self.detected_at['t'] if self.detected_at else '-'} s into the call. "
            f"Key statements by caller: " + " | ".join(quotes)
        )
        return {"type": "summary", "verdict": verdict, "analysis": a, "detected_at": self.detected_at,
                "timeline": self.timeline, "transcript": [u.__dict__ for u in self.utts], "complaint_text": complaint,
                "advice_hi": self.warning()["advice_hi"] if verdict != "safe" else []}
