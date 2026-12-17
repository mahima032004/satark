"""Check Satark's accuracy on the hand-written test calls (rules + classifier, without the AI layer).

    python tests/evaluate.py

A and B were used while improving the engine. C was written last and first run once on 18 Dec 2026:
88% (22/25 scams caught, 22/25 genuine calls calm), against 80% (15/25, 25/25) for the old engine.
Two bugs it exposed were then fixed, so C's current score is no longer a clean measure."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.engine.detector import Detector  # noqa: E402
import eval_calls, eval_calls_b, eval_calls_c  # noqa: E402


def run(det, calls, show=True):
    tp = fp = tn = fn = 0
    for label, lines in calls:
        s = det.new_session()
        for i, ln in enumerate(lines):
            s.add(ln, "caller", float(i * 4))
        flagged = s.level != "safe"          # caution or danger counts as a warning
        if label and flagged: tp += 1
        elif label: fn += 1
        elif flagged: fp += 1
        else: tn += 1
        if show and (bool(label) != flagged):
            kind = "MISSED SCAM" if label else "FALSE ALARM"
            print(f"  {kind:11s} risk={s.risk:5.1f} rules={s.rules.score():5.1f} ml={s.ml:5.1f} | {' / '.join(lines)[:120]}")
    n = tp + fp + tn + fn
    print(f"scams caught {tp}/{tp+fn}   genuine calls kept calm {tn}/{tn+fp}   accuracy {(tp+tn)/n:.1%}")
    return (tp + tn) / n


if __name__ == "__main__":
    det = Detector.load()
    for name, mod in (("A", eval_calls), ("B", eval_calls_b), ("C", eval_calls_c)):
        print(f"== set {name}")
        run(det, mod.CALLS)
